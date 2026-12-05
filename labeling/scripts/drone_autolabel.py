"""Drone scene labelling: DINOv2 patch features + classifier trained on hand-labelled 4x4 cells,
refined by SAM2 segments, with the dataset's litter polygons kept as their own class.

Output per image (labeling/drone/masks/<name>.png, 640x640, uint8):
  0 sand, 1 rock, 2 water, 3 posidonia_dead, 4 posidonia_live, 5 other, 6 litter, 255 unknown
Usage: python drone_autolabel.py <labeling_dir>
"""
import json, os, sys, glob
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw
from sklearn.linear_model import LogisticRegression

D = sys.argv[1]
IMG, SEG, OUT = f"{D}/drone/images", f"{D}/drone/segments", f"{D}/drone/masks"
LBL = f"{D}/../samples/_download/Data/train/labels"
os.makedirs(OUT, exist_ok=True)
CODE = {'S': 0, 'R': 1, 'W': 2, 'P': 3, 'L': 4, 'O': 5}
NAMES = ['sand', 'rock', 'water', 'posidonia_dead', 'posidonia_live', 'other', 'litter']
sel = {r['file'][:-4]: r['source'] for r in json.load(open(f"{IMG}/selection.json"))}

dev = 'cuda' if torch.cuda.is_available() else 'cpu'
model = torch.hub.load('facebookresearch/dinov2', 'dinov2_vits14').to(dev).eval().half()
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1); STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
G = 46  # 644/14 patches per side

def feats(name):
    im = Image.open(f"{IMG}/{name}.jpg").convert('RGB').resize((644, 644), Image.BICUBIC)
    x = ((torch.from_numpy(np.asarray(im)).permute(2, 0, 1).float() / 255 - MEAN) / STD)[None].to(dev).half()
    with torch.no_grad():
        f = model.forward_features(x)['x_norm_patchtokens'][0].float()  # (G*G, 384)
    f = F.normalize(f, dim=1).cpu().numpy()
    # add simple colour stats per patch (helps sand vs rock vs dark posidonia)
    a = np.asarray(im, np.float32).reshape(G, 14, G, 14, 3).mean((1, 3)).reshape(-1, 3) / 255
    return np.hstack([f, a * 0.5])

def litter_mask(name, size=640):
    m = Image.new('L', (size, size), 0); d = ImageDraw.Draw(m)
    p = f"{LBL}/{os.path.splitext(sel[name])[0]}.txt"
    if os.path.exists(p):
        for line in open(p):
            v = [float(t) for t in line.split()[1:]]
            pts = [(v[k] * size, v[k + 1] * size) for k in range(0, len(v) - 1, 2)]
            if len(pts) > 2: d.polygon(pts, fill=1)
    return np.asarray(m, bool)

names = sorted(sel)
cache = {}
def get(n):
    if n not in cache: cache[n] = feats(n)
    return cache[n]

# ---- training data from cell labels (patch -> cell), skipping litter patches
seed = {}
for fn in ("seed_cells.txt", "corrections.txt"):
    if not os.path.exists(f"{D}/drone/{fn}"): continue
    for line in open(f"{D}/drone/{fn}"):
        if line[:1].isdigit():
            k, v = line.split(); seed[k] = v.split('/')
X, y = [], []
for n in names:
    if n[:3] not in seed: continue
    f = get(n); lit = np.asarray(Image.fromarray(litter_mask(n)).resize((G, G), Image.BILINEAR if False else Image.NEAREST))
    rows = seed[n[:3]]
    for i in range(G):
        for j in range(G):
            c = rows[min(i * 4 // G, 3)][min(j * 4 // G, 3)]
            if c in CODE and not lit[i, j]:
                # drop patches on cell borders (cells are coarse)
                if (i * 4) % G < 2 or (j * 4) % G < 2: continue
                X.append(f[i * G + j]); y.append(CODE[c])
X, y = np.array(X), np.array(y)
print('train patches', len(y), {NAMES[k]: int((y == k).sum()) for k in np.unique(y)}, flush=True)
clf = LogisticRegression(max_iter=3000, C=0.5, class_weight='balanced').fit(X, y)

# ---- predict every image, refine with SAM segments, paint litter
stats = {}
for n in names:
    f = get(n)
    prob = clf.predict_proba(f)  # (G*G, k)
    P = np.zeros((G * G, 6), np.float32); P[:, clf.classes_] = prob
    P = torch.from_numpy(P.reshape(G, G, 6)).permute(2, 0, 1)[None]
    P = F.interpolate(P, size=(640, 640), mode='bilinear', align_corners=False)[0].numpy()
    lab = P.argmax(0).astype(np.uint8); conf = P.max(0)
    seg_p = f"{SEG}/{n}.npy"
    if os.path.exists(seg_p):
        seg = np.load(seg_p)
        for k in np.unique(seg)[1:]:
            m = seg == k
            if m.sum() < 30: continue
            votes = P[:, m].mean(1)
            lab[m] = votes.argmax()
            conf[m] = votes.max()
    lab[conf < 0.45] = 255
    rgbf = np.asarray(Image.open(f"{IMG}/{n}.jpg").convert('RGB'), np.float32) / 255
    if os.path.exists(seg_p):
        v = rgbf.max(-1); med = np.median(v)
        for k in np.unique(seg)[1:]:
            m = seg == k; a = int(m.sum())
            if not (150 <= a <= 15000): continue
            ys, xs = np.nonzero(m); h, w = np.ptp(ys) + 1, np.ptp(xs) + 1
            fill = a / (h * w); aspect = min(h, w) / max(h, w)
            r, g, b = rgbf[m].mean(0)
            brown = r > g > b and (r - b) > 0.08 and v[m].mean() < med - 0.05
            if fill > 0.6 and aspect > 0.6 and brown:
                lab[m] = 3   # Neptune ball -> posidonia_dead
    if n[:3] in seed:   # hand labels win over the model
        rows = seed[n[:3]]
        for i in range(4):
            for j in range(4):
                c = rows[i][j]
                if c in CODE:
                    lab[i * 160:(i + 1) * 160, j * 160:(j + 1) * 160] = CODE[c]
    lit = litter_mask(n); lab[lit] = 6
    Image.fromarray(lab).save(f"{OUT}/{n}.png")
    stats[n] = {NAMES[k] if k < 7 else 'unknown': round(float((lab == k).mean()), 3) for k in list(range(7)) + [255] if (lab == k).any()}
json.dump(stats, open(f"{OUT}/class_fractions.json", 'w'), indent=1)
print('done', len(stats))
