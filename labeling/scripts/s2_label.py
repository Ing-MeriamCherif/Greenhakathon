"""Sentinel-2 labelling in two steps.

  cluster <raw_dir> <work_dir>          : per scene, land via NDWI/SCL, sea pixels split into K colour clusters
                                          -> work_dir/<scene>_clusters.npy + <scene>_review.jpg (RGB | clusters with ids)
  chips   <raw_dir> <work_dir> <map.json> <out_dir> [n_per_scene]
                                        : apply cluster->class mapping, cut 256x256 chips, save image + mask

Classes: 0 meadow (living Posidonia), 1 bare_seabed (sand/rock), 2 deep_or_turbid_water, 3 land, 255 unknown/cloud
map.json: {"<scene>": {"<cluster id>": "M" | "B" | "D" | "U"}, ...}   (M meadow, B bare seabed, D deep/turbid, U unknown)
"""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from sklearn.cluster import KMeans

K = 7
PAL = np.array([(30, 170, 60), (240, 220, 120), (20, 40, 140), (150, 110, 70)] + [(0, 0, 0)] * 251 + [(255, 0, 255)], np.uint8)
CPAL = np.array([(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240), (240, 50, 230), (210, 245, 60)], np.uint8)

def load(p):
    z = np.load(p, allow_pickle=True); b = z['bands'].astype(np.float32)
    return b, z

def masks(b):
    blue, green, red, nir, scl = b
    ndwi = (green - nir) / (green + nir + 1e-6)
    cloud = np.isin(scl, [3, 8, 9, 10])
    land = (ndwi < 0.0) & ~cloud
    sea = ~land & ~cloud & (blue > 0)
    return sea, land, cloud

def feats(b, sea=None):
    from scipy.ndimage import uniform_filter
    blue, green, red, nir = b[0], b[1], b[2], b[3]
    # sun-glint removal (Hedley-style, slope ~1): NIR over water is ~only surface glint
    n0 = np.percentile(nir[sea], 2) if sea is not None and sea.any() else nir.min()
    g = np.clip(nir - n0, 0, None)
    bl, gr, rd = [uniform_filter(np.clip(x - g, 1, None), 5) for x in (blue, green, red)]
    lb, lg, lr = np.log(bl), np.log(gr), np.log(rd)
    return np.stack([lb, lg, lr, lg - lb, lr - lg], -1)

def cluster(raw, work):
    os.makedirs(work, exist_ok=True)
    for p in sorted(glob.glob(f"{raw}/*.npz")):
        s = os.path.basename(p)[:-4]
        b, _ = load(p); sea, land, cloud = masks(b)
        f = feats(b, sea)[sea]
        km = KMeans(K, n_init=4, random_state=0).fit(f[np.random.default_rng(0).choice(len(f), min(40000, len(f)), replace=False)])
        cl = np.full(sea.shape, 255, np.uint8); cl[sea] = km.predict(f).astype(np.uint8)
        # order clusters by brightness so ids are comparable-ish across scenes (0 = darkest)
        order = np.argsort(km.cluster_centers_[:, 1]); remap = np.zeros(K, np.uint8); remap[order] = np.arange(K)
        cl[sea] = remap[cl[sea]]
        np.save(f"{work}/{s}_clusters.npy", cl)
        rgb = np.asarray(Image.open(f"{raw}/{s}_rgb.png").convert('RGB'))
        col = rgb.copy(); col[sea] = CPAL[cl[sea]]
        h, w = cl.shape; sc = 700 / max(h, w)
        A = Image.fromarray(rgb).resize((int(w * sc), int(h * sc))); B = Image.fromarray(col).resize((int(w * sc), int(h * sc)), Image.NEAREST)
        sheet = Image.new('RGB', (A.width * 2 + 10, A.height + 30), 'white'); sheet.paste(A, (0, 30)); sheet.paste(B, (A.width + 10, 30))
        d = ImageDraw.Draw(sheet); d.text((5, 5), s, fill='black')
        for k in range(K):
            d.rectangle([A.width + 10 + k * 60, 4, A.width + 10 + k * 60 + 18, 22], fill=tuple(int(v) for v in CPAL[k]))
            d.text((A.width + 32 + k * 60, 8), f"{k}:{(cl == k).mean()*100:.0f}%", fill='black')
        sheet.save(f"{work}/{s}_review.jpg", quality=80)
        print(s, cl.shape, flush=True)

def chips(raw, work, mp, out, n_per=7, size=256):
    mapping = json.load(open(mp)); CODE = {'M': 0, 'B': 1, 'D': 2, 'U': 255}
    os.makedirs(f"{out}/images", exist_ok=True); os.makedirs(f"{out}/masks", exist_ok=True); os.makedirs(f"{out}/preview", exist_ok=True)
    rng = np.random.default_rng(0); index = []
    for s, m in mapping.items():
        b, z = load(f"{raw}/{s}.npz"); sea, land, cloud = masks(b)
        cl = np.load(f"{work}/{s}_clusters.npy")
        lab = np.full(cl.shape, 255, np.uint8); lab[land] = 3
        for k, c in m.items(): lab[(cl == int(k)) & sea] = CODE[c]
        h, w = lab.shape; cands = []
        for y in range(0, h - size + 1, size // 2):
            for x in range(0, w - size + 1, size // 2):
                t = lab[y:y + size, x:x + size]
                fr = [(t == c).mean() for c in (0, 1, 2, 3)]; unk = (t == 255).mean()
                if unk > 0.35 or fr[3] > 0.6 or (fr[0] + fr[1]) < 0.1: continue
                score = min(fr[0], 0.4) + min(fr[1], 0.3) + 0.2 * min(fr[3], 0.2) + rng.random() * 0.05
                cands.append((score, y, x))
        cands.sort(reverse=True); taken = []
        for score, y, x in cands:
            if any(abs(y - ty) < size * 0.75 and abs(x - tx) < size * 0.75 for ty, tx in taken): continue
            taken.append((y, x))
            if len(taken) >= n_per: break
        for i, (y, x) in enumerate(taken):
            nm = f"{s}_{i:02d}"
            np.save(f"{out}/images/{nm}.npy", b[:4, y:y + size, x:x + size].astype(np.uint16))
            Image.fromarray(lab[y:y + size, x:x + size]).save(f"{out}/masks/{nm}.png")
            rgb = np.clip(np.stack([b[2], b[1], b[0]], -1)[y:y + size, x:x + size] / 1500 * 255, 0, 255).astype(np.uint8)
            Image.fromarray(rgb).save(f"{out}/images/{nm}_rgb.png")
            ov = Image.blend(Image.fromarray(rgb), Image.fromarray(PAL[lab[y:y + size, x:x + size]]), 0.45)
            sh = Image.new('RGB', (size * 2, size)); sh.paste(Image.fromarray(rgb), (0, 0)); sh.paste(ov, (size, 0)); sh.save(f"{out}/preview/{nm}.jpg", quality=80)
            t = lab[y:y + size, x:x + size]
            index.append(dict(chip=nm, scene=s, y=y, x=x, meadow=round(float((t == 0).mean()), 3), bare=round(float((t == 1).mean()), 3), deep=round(float((t == 2).mean()), 3), land=round(float((t == 3).mean()), 3)))
        print(s, len(taken), 'chips', flush=True)
    json.dump(index, open(f"{out}/index.json", 'w'), indent=1); print('total', len(index))

if __name__ == '__main__':
    if sys.argv[1] == 'cluster': cluster(sys.argv[2], sys.argv[3])
    else: chips(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6]) if len(sys.argv) > 6 else 7)
