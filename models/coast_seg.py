"""Coast segmentation (Coastal-FoundationSeg): frozen DINOv2-S/14 features + small trained conv head.
Classes: 0 sand, 1 rock, 2 water, 3 posidonia_dead, 4 posidonia_live, 5 other  (litter 6 / unknown 255 -> ignored)
  train : python coast_seg.py train <labeling_dir>        -> weights/coast_head.pt + weights/coast_metrics.json
  infer : from coast_seg import CoastSeg; CoastSeg('weights/coast_head.pt').predict(rgb_uint8) -> (H,W) class map, (H,W) confidence
"""
import json, os, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image

NAMES = ['sand', 'rock', 'water', 'posidonia_dead', 'posidonia_live', 'other']
NC, S, G, C = 6, 644, 46, 384
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1); STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
dev = 'cuda' if torch.cuda.is_available() else 'cpu'

def backbone(device=None):
    device = device or dev
    bb = torch.hub.load('facebookresearch/dinov2', 'dinov2_vits14').to(device).eval()
    return bb.half() if str(device).startswith('cuda') else bb   # fp16 only on GPU; ARM/x86 CPUs run fp32

class Head(nn.Module):
    """DINOv2 patch tokens (384ch, 1/14) + a light RGB stem (for sharp edges) -> 6 classes."""
    def __init__(self):
        super().__init__()
        self.feat = nn.Sequential(nn.Conv2d(C, 192, 1), nn.BatchNorm2d(192), nn.ReLU(), nn.Dropout2d(0.1),
                                  nn.Conv2d(192, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU())
        self.rgb = nn.Sequential(nn.Conv2d(3, 32, 3, 2, 1), nn.BatchNorm2d(32), nn.ReLU(),
                                 nn.Conv2d(32, 32, 3, 2, 1), nn.BatchNorm2d(32), nn.ReLU())   # 1/4 res
        self.out = nn.Sequential(nn.Conv2d(160, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.Conv2d(64, NC, 1))
    def forward(self, f, rgb):
        r = self.rgb(rgb)                                        # (B,32,H/4,W/4)
        f = F.interpolate(self.feat(f), size=r.shape[-2:], mode='bilinear', align_corners=False)
        return self.out(torch.cat([f, r], 1))                    # logits at 1/4 res

def tokens(bb, x):  # x: (B,3,S,S) float normalised; S a multiple of 14 (644 for training, smaller = faster)
    p = next(bb.parameters())
    with torch.no_grad():
        t = bb.forward_features(x.to(p.device, p.dtype))['x_norm_patchtokens'].float()
    g = x.shape[-1] // 14
    return t.transpose(1, 2).reshape(x.shape[0], C, g, g)

R = 320  # RGB branch / label resolution
def prep(rgb, size=S):  # uint8 HxWx3 -> (1,3,size,size) normalised for DINOv2
    x = torch.from_numpy(np.array(Image.fromarray(rgb).resize((size, size), Image.BICUBIC))).permute(2, 0, 1)[None].float() / 255
    return (x - MEAN) / STD
def small(rgb):  # uint8 HxWx3 -> (1,3,R,R) uint8 for the RGB branch
    return torch.from_numpy(np.array(Image.fromarray(rgb).resize((R, R), Image.BILINEAR))).permute(2, 0, 1)[None]
def rgbn(u8, device=None):  # uint8 batch -> normalised float on device
    device = device or dev
    return (u8.to(device).float() / 255 - MEAN.to(device)) / STD.to(device)

class CoastSeg:
    """size: DINOv2 input (multiple of 14). 644 = as trained; 448/336 trade some accuracy for 2-4x speed on CPU."""
    def __init__(self, weights, device=None, size=S):
        self.dev = device or dev; self.size = size - size % 14
        self.bb = backbone(self.dev); self.head = Head().to(self.dev).eval()
        ck = torch.load(weights, map_location=self.dev); self.head.load_state_dict(ck['head'])
        self.absent = [k for k in range(NC) if k not in ck.get('present', range(NC))]  # classes never seen in training
    @torch.no_grad()
    def predict(self, rgb):
        h, w = rgb.shape[:2]; x = prep(rgb, self.size)
        lg = self.head(tokens(self.bb, x), rgbn(small(rgb), self.dev))
        lg[:, self.absent] = -1e4
        p = lg.softmax(1)
        p = F.interpolate(p, size=(h, w), mode='bilinear', align_corners=False)[0]
        conf, lab = p.max(0)
        return lab.cpu().numpy().astype(np.uint8), conf.cpu().numpy()

def miou(cm):
    iou = np.diag(cm) / (cm.sum(0) + cm.sum(1) - np.diag(cm) + 1e-9)
    present = cm.sum(1) > 0
    return iou, float(iou[present].mean())

def train(D, epochs=60):
    torch.manual_seed(0); np.random.seed(0)
    sp = json.load(open(f"{D}/drone/split.json")); bb = backbone()
    def load(names, augs):
        n = len(names) * augs
        T = torch.empty(n, C, G, G, dtype=torch.float16); X = torch.empty(n, 3, R, R, dtype=torch.uint8); Y = torch.empty(n, R, R, dtype=torch.uint8)
        i = 0
        for nm in names:
            rgb = np.asarray(Image.open(f"{D}/drone/images/{nm}.jpg").convert('RGB'))
            m = np.array(Image.open(f"{D}/drone/masks/{nm}.png").resize((R, R), Image.NEAREST)); m[m >= NC] = 255
            x, xs, mt = prep(rgb), small(rgb), torch.from_numpy(m)
            for k in range(augs):   # dihedral augs through the frozen backbone: id, hflip, vflip, rot180
                f = [lambda a: a, lambda a: a.flip(-1), lambda a: a.flip(-2), lambda a: a.flip(-1).flip(-2)][k]
                T[i] = tokens(bb, f(x))[0].half().cpu(); X[i] = f(xs)[0]; Y[i] = f(mt); i += 1
        return T, X, Y
    t0 = time.time()
    names = lambda k: [os.path.splitext(n)[0] for n in sp[k]]
    sp = {k: names(k) for k in ('train', 'val')}
    Tt, Xt, Yt = load(sp['train'], 4); Tv, Xv, Yv = load(sp['val'], 1)
    print('features', Tt.shape, Tv.shape, f'{time.time()-t0:.0f}s', flush=True)
    del bb; torch.cuda.empty_cache()
    cnt = torch.bincount(Yt[Yt < NC].flatten().long(), minlength=NC).float()
    wts = torch.where(cnt > 0, (cnt.sum() / (cnt + 1)).sqrt(), torch.zeros_like(cnt)); wts = (wts / wts[cnt > 0].mean()).to(dev)
    head = Head().to(dev); opt = torch.optim.AdamW(head.parameters(), 1e-3, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=epochs * ((len(Tt) + 15) // 16))
    best, B = -1, 16
    for ep in range(epochs):
        head.train(); perm = torch.randperm(len(Tt)); tl = 0
        for i in range(0, len(perm), B):
            j = perm[i:i + B]
            # light colour jitter on the RGB branch only
            x = rgbn(Xt[j]) * (1 + 0.1 * torch.randn(len(j), 1, 1, 1, device=dev))
            out = head(Tt[j].to(dev).float(), x)
            out = F.interpolate(out, size=Yt.shape[-2:], mode='bilinear', align_corners=False)
            loss = F.cross_entropy(out, Yt[j].to(dev).long(), weight=wts, ignore_index=255)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tl += loss.item() * len(j)
        cm = evaluate(head, Tv, Xv, Yv); iou, mi = miou(cm)
        if mi > best: best = mi; torch.save({'head': head.state_dict(), 'names': NAMES, 'present': [k for k in range(NC) if cnt[k] > 0]}, 'weights/coast_head.pt'); bcm = cm
        if ep % 5 == 4 or ep == epochs - 1: print(f'ep {ep+1} loss {tl/len(Tt):.3f} val mIoU {mi:.3f} (best {best:.3f})', flush=True)
    iou, mi = miou(bcm)
    res = {'val_mIoU_present_classes': round(mi, 4), 'val_pixel_acc': round(float(np.diag(bcm).sum() / bcm.sum()), 4),
           'IoU': {NAMES[k]: (round(float(iou[k]), 4) if bcm[k].sum() > 0 else None) for k in range(NC)},
           'train_images': len(sp['train']), 'val_images': len(sp['val']), 'epochs': epochs,
           'note': 'val masks are machine-made labels (SAM2 + DINOv2 + hand cells), not expert ground truth'}
    json.dump(res, open('weights/coast_metrics.json', 'w'), indent=1); print(json.dumps(res, indent=1))

@torch.no_grad()
def evaluate(head, T, X, Y):
    head.eval(); cm = np.zeros((NC, NC), np.int64)
    for i in range(0, len(T), 8):
        out = F.interpolate(head(T[i:i+8].to(dev).float(), rgbn(X[i:i+8])), size=Y.shape[-2:], mode='bilinear', align_corners=False)
        p = out.argmax(1).cpu().flatten(); y = Y[i:i+8].flatten().long(); k = y < NC
        cm += np.bincount((y[k] * NC + p[k]).numpy(), minlength=NC * NC).reshape(NC, NC)
    return cm

if __name__ == '__main__' and sys.argv[1] == 'train':
    train(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60)
