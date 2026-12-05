"""Export real model outputs as web assets for the CoastEye site.
python export_web.py <out_dir> [--drone-only]   (out_dir = web/public/data; --drone-only keeps the previous satellite export)
Drone frames come from the YOLO test split, so neither model saw them in training; litter = YOLO predictions, gt = dataset outlines.
"""
import json, os, sys, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from meadow_seg import MeadowSeg, NAMES as MNAMES
from posidonia_guard import litter_from_labels, COAST
from pipeline import Pipeline, to_web, coast_png

OUT = sys.argv[1]; LAB = f"{HERE}/../labeling"; DRONE_ONLY = '--drone-only' in sys.argv
TEST = f"{HERE}/../samples/_download/Data/test"   # YOLO test split: never seen by YOLO, nor by the coast model
os.makedirs(f"{OUT}/drone", exist_ok=True); os.makedirs(f"{OUT}/sat", exist_ok=True)

# ---------- drone: 30 frames from the 179 test tiles, picked for variety from the model's own predictions
pipe = Pipeline()
cand = []
for ip in sorted(glob.glob(f"{TEST}/images/*.jpg")):
    rgb = np.asarray(Image.open(ip).convert('RGB')); r = pipe.run(rgb); f = to_web(r)
    c = f['coast']; dead = c['posidonia_dead'] + c['posidonia_live']
    kind = ('posidonia' if dead >= 0.15 else 'rock' if c['rock'] >= 0.25 else 'water' if c['water'] >= 0.2
            else 'random_sand' if c['sand'] >= 0.6 else 'random_extra')
    cand.append(dict(ip=ip, rgb=rgb, r=r, f=f, kind=kind, n=len(f['litter']), acts=len({x['action'] for x in f['cells']} - {'CLEAN'})))
quota = {'posidonia': 9, 'rock': 6, 'water': 5, 'random_sand': 5, 'random_extra': 5}
pick = []
for k, q in quota.items():
    pool = sorted([c for c in cand if c['kind'] == k], key=lambda c: (c['n'] > 0, c['acts'], c['n']), reverse=True)
    pick += pool[:q]
got = {id(c) for c in pick}
rest = sorted([c for c in cand if id(c) not in got], key=lambda c: (c['acts'], c['n']), reverse=True)
pick += rest[:30 - len(pick)]
order = list(quota)
pick.sort(key=lambda c: (order.index(c['kind']), -c['acts'], -c['n']))
for g in glob.glob(f"{OUT}/drone/*"): os.remove(g)
drone = []
for i, c in enumerate(pick):
    n = f"{i:03d}_{c['kind']}"; W, H = c['f']['w'], c['f']['h']
    Image.fromarray(c['rgb']).save(f"{OUT}/drone/{n}.jpg", quality=84)
    open(f"{OUT}/drone/{n}_coast.png", 'wb').write(coast_png(c['r']['lab']))
    gt = litter_from_labels(c['ip'], f"{TEST}/labels", (W, H))
    f = c['f']; f.pop('ms', None)
    drone.append(dict(id=n, kind=c['kind'], src=os.path.basename(c['ip']), **f,
                      gt=[dict(cls=pipe.names[k], poly=[[round(x / W, 4), round(y / H, 4)] for x, y in poly]) for k, _, poly in gt]))
    print('drone', n, len(f['litter']), 'pred /', len(gt), 'true', flush=True)
featured = max(drone, key=lambda d: (len({x['action'] for x in d['cells']} - {'CLEAN'}), len(d['litter'])))['id']
del pipe, cand, pick
import torch; torch.cuda.empty_cache()

# ---------- satellite: one scene per site, full-scene prediction (tiled)
prev = json.load(open(f"{OUT}/coasteye.json")) if os.path.exists(f"{OUT}/coasteye.json") else {}
ms = None if DRONE_ONLY and prev.get('sat') else MeadowSeg(f"{HERE}/weights/meadow_unet.pt")
MCOL = np.array([(60, 230, 140, 165), (250, 220, 150, 110), (20, 60, 140, 0), (0, 0, 0, 0)], np.uint8)
sat, seen = [], set()
for p in ([] if ms is None else sorted(glob.glob(f"{LAB}/sentinel2/raw/*.npz"))):
    s = os.path.basename(p)[:-4]; site = s.rsplit('_', 1)[0]
    if site in seen: continue
    seen.add(site)
    z = np.load(p, allow_pickle=True); b = z['bands']
    H, W = b.shape[1:]; pred = np.zeros((H, W), np.uint8); T = 512
    for y in range(0, H, T - 64):
        for x in range(0, W, T - 64):
            y1, x1 = min(H, y + T), min(W, x + T); y0, x0 = max(0, y1 - T), max(0, x1 - T)
            pr = ms.predict(b[:4, y0:y1, x0:x1])
            oy, ox = (32 if y0 > 0 else 0), (32 if x0 > 0 else 0)
            pred[y0 + oy:y1, x0 + ox:x1] = pr[oy:, ox:]
    scl = b[4]; pred[np.isin(scl, [3, 8, 9, 10])] = 3
    rgb = np.clip(np.stack([b[2], b[1], b[0]], -1).astype(np.float32) / 2200 * 255, 0, 255)
    Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).save(f"{OUT}/sat/{site}.jpg", quality=84)
    Image.fromarray(MCOL[pred]).save(f"{OUT}/sat/{site}_meadow.png", optimize=True)
    km2 = {k: round(float((pred == i).sum()) * 100 / 1e6, 2) for i, k in enumerate(MNAMES)}
    sat.append(dict(id=site, date=s.rsplit('_', 1)[1], w=W, h=H, bbox=[float(v) for v in z['bbox']], km2=km2))
    print('sat', site, km2, flush=True)

if ms is None: sat = prev['sat']
metrics = {k: json.load(open(f"{HERE}/weights/{k}_metrics.json")) for k in ('coast', 'meadow', 'litter')}
# guard summary computed from exactly the cells shipped to the site
CELL_M2 = (160 * 0.0016) ** 2
acts = {a: 0 for a in ('MACHINE', 'HUMAN', 'PROTECT', 'RECOVER', 'CLEAN')}
m2 = {a: 0.0 for a in acts}; prot = 0.0; items = plastic = 0
for d in drone:
    for c in d['cells']:
        m2[c['action']] += CELL_M2
        if c['action'] == 'PROTECT': prot += CELL_M2 * (c['frac']['posidonia_dead'] + c['frac']['posidonia_live'])
    for l in d['litter']:
        items += 1; plastic += l['cls'] == 'Plastic'
        cx = sum(p[0] for p in l['poly']) / len(l['poly']); cy = sum(p[1] for p in l['poly']) / len(l['poly'])
        c = next((c for c in d['cells'] if c['box'][0] <= cx < c['box'][2] and c['box'][1] <= cy < c['box'][3]), None)
        if c: acts[c['action']] += 1
summary = dict(images=len(drone), items=items, gt_items=sum(len(d['gt']) for d in drone), source='YOLO test split (unseen by both models)', plastic=plastic, plastic_share=round(plastic / max(1, items), 3),
               m2={k: round(v, 3) for k, v in m2.items()}, posidonia_protected_m2=round(prot, 3), actions_per_item=acts)
json.dump(dict(drone=drone, featured=featured, sat=sat, metrics=metrics, guard=summary), open(f"{OUT}/coasteye.json", 'w'), separators=(',', ':'))
print('done', len(drone), len(sat))
