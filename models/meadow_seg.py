"""Satellite meadow mapping: small U-Net on Sentinel-2 chips (B02,B03,B04,B08 @10 m).
Classes: 0 meadow (living Posidonia / dense seagrass), 1 bare seabed, 2 deep/turbid water, 3 land, 255 ignore
  train : python meadow_seg.py train <labeling_dir> [epochs]   -> weights/meadow_unet.pt + weights/meadow_metrics.json
  infer : MeadowSeg('weights/meadow_unet.pt').predict(bands_4xHxW_uint16) -> (H,W) class map
"""
import json, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image

NAMES = ['meadow', 'bare_seabed', 'deep_or_turbid', 'land']; NC = 4
dev = 'cuda' if torch.cuda.is_available() else 'cpu'

def norm(b):  # 4xHxW uint16 reflectance*10000 -> log-scaled float, robust to scene brightness
    x = np.log1p(b.astype(np.float32) / 10000 * 50) / np.log1p(50)
    return torch.from_numpy(x.astype(np.float32))

def block(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(),
                                      nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU())
class UNet(nn.Module):
    def __init__(self, c=(32, 64, 128, 192)):
        super().__init__()
        self.d = nn.ModuleList([block(4, c[0])] + [block(c[i], c[i + 1]) for i in range(3)])
        self.u = nn.ModuleList([block(c[i + 1] + c[i], c[i]) for i in range(3)])
        self.drop = nn.Dropout2d(0.2); self.out = nn.Conv2d(c[0], NC, 1)
    def forward(self, x):
        skips = []
        for i, d in enumerate(self.d):
            x = d(x if i == 0 else F.max_pool2d(x, 2)); skips.append(x)
        x = self.drop(x)
        for i in (2, 1, 0):
            x = self.u[i](torch.cat([F.interpolate(x, scale_factor=2, mode='bilinear', align_corners=False), skips[i]], 1))
        return self.out(x)

class MeadowSeg:
    def __init__(self, w):
        self.m = UNet().to(dev).eval(); self.m.load_state_dict(torch.load(w, map_location=dev)['model'])
    @torch.no_grad()
    def predict(self, bands):
        x = norm(bands[:4])[None].to(dev); h, w = x.shape[-2:]
        ph, pw = (-h) % 8, (-w) % 8; x = F.pad(x, (0, pw, 0, ph), mode='reflect')
        return self.m(x)[0, :, :h, :w].argmax(0).cpu().numpy().astype(np.uint8)

def miou(cm):
    iou = np.diag(cm) / (cm.sum(0) + cm.sum(1) - np.diag(cm) + 1e-9); p = cm.sum(1) > 0
    return iou, float(iou[p].mean())

def train(D, epochs=150):
    torch.manual_seed(0); np.random.seed(0)
    C = f"{D}/sentinel2/chips"; sp = json.load(open(f"{C}/split.json"))
    load = lambda ns: (torch.stack([norm(np.load(f"{C}/images/{n}.npy")) for n in ns]),
                       torch.stack([torch.from_numpy(np.asarray(Image.open(f"{C}/masks/{n}.png")).astype(np.int64)) for n in ns]))
    Xt, Yt = load(sp['train']); Xv, Yv = load(sp['val'])
    print('train', Xt.shape, 'val', Xv.shape, flush=True)
    cnt = torch.bincount(Yt[Yt < NC].flatten(), minlength=NC).float()
    wts = ((cnt.sum() / cnt).sqrt()); wts = (wts / wts.mean()).to(dev)
    m = UNet().to(dev); opt = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=1e-3)
    B = 8; steps = epochs * ((len(Xt) + B - 1) // B)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=steps)
    best = -1
    for ep in range(epochs):
        m.train(); perm = torch.randperm(len(Xt)); tl = 0
        for i in range(0, len(perm), B):
            j = perm[i:i + B]; x, y = Xt[j].to(dev), Yt[j].to(dev)
            k = np.random.randint(4)                                   # rotations + flips
            x, y = torch.rot90(x, k, (2, 3)), torch.rot90(y, k, (1, 2))
            if np.random.rand() < .5: x, y = x.flip(3), y.flip(2)
            x = x * (1 + 0.08 * torch.randn(len(j), 4, 1, 1, device=dev)) + 0.02 * torch.randn(len(j), 4, 1, 1, device=dev)  # per-band gain/offset jitter (atmosphere, season)
            loss = F.cross_entropy(m(x), y, weight=wts, ignore_index=255)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tl += loss.item() * len(j)
        m.eval(); cm = np.zeros((NC, NC), np.int64)
        with torch.no_grad():
            for i in range(0, len(Xv), 8):
                p = m(Xv[i:i+8].to(dev)).argmax(1).cpu().flatten(); y = Yv[i:i+8].flatten(); k = y < NC
                cm += np.bincount((y[k] * NC + p[k]).numpy(), minlength=NC * NC).reshape(NC, NC)
        iou, mi = miou(cm)
        if mi > best: best = mi; bcm = cm; torch.save({'model': m.state_dict(), 'names': NAMES}, 'weights/meadow_unet.pt')
        if ep % 10 == 9: print(f'ep {ep+1} loss {tl/len(Xt):.3f} val mIoU {mi:.3f} meadow IoU {iou[0]:.3f} (best {best:.3f})', flush=True)
    iou, mi = miou(bcm)
    res = {'val_mIoU': round(mi, 4), 'val_pixel_acc': round(float(np.diag(bcm).sum() / bcm.sum()), 4),
           'IoU': {NAMES[k]: round(float(iou[k]), 4) for k in range(NC)},
           'train_chips': len(Xt), 'val_chips': len(Xv), 'val_scenes_unseen': True, 'epochs': epochs,
           'note': 'labels are cluster-based, assigned by eye; meadow = dark vegetated seabed (0-15 m), not expert-validated'}
    json.dump(res, open('weights/meadow_metrics.json', 'w'), indent=1); print(json.dumps(res, indent=1))

if __name__ == '__main__' and sys.argv[1] == 'train':
    train(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 150)
