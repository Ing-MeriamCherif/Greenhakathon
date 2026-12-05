"""Pick a diverse set of train images to label (one patch per frame), using cheap colour stats."""
import glob, os, re, sys, json, random
import numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
rows = []
for p in sorted(glob.glob(f"{src}/*.jpg")):
    a = np.asarray(Image.open(p).convert('RGB').resize((160, 160)), dtype=float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    v = a.max(-1); s = (a.max(-1) - a.min(-1)) / (a.max(-1) + 1e-6)
    gray = np.abs(r - g) + np.abs(g - b)
    dark = (v < 0.35).mean()                                     # dark wrack / shadows
    brown = ((r > g) & (g > b) & (v < 0.55) & (s > 0.2)).mean()  # dead posidonia tones
    blue = ((b > r + 0.05) & (b >= g)).mean()                    # water
    greygrain = ((gray < 0.08) & (v > 0.35) & (v < 0.75)).mean()
    tex = np.abs(np.diff(v, axis=0)).mean() + np.abs(np.diff(v, axis=1)).mean()
    m = re.match(r'(frame_\d+|\d+)_', os.path.basename(p))
    rows.append(dict(path=p, frame=m.group(1) if m else p, dark=dark, brown=brown, blue=blue, grey=greygrain, tex=tex))
random.seed(0)
def take(key, n, used, cond=lambda r: True):
    cand = sorted([r for r in rows if cond(r) and r['frame'] not in used], key=lambda r: -r[key])
    pick = []
    for r in cand:
        if r['frame'] in used: continue
        pick.append(r); used.add(r['frame'])
        if len(pick) >= n: break
    return pick
used = set(); sel = []
sel += [dict(r, why='posidonia') for r in take('brown', 55, used)]
sel += [dict(r, why='dark_wrack') for r in take('dark', 25, used)]
sel += [dict(r, why='water') for r in take('blue', 30, used)]
sel += [dict(r, why='rock') for r in take('tex', 35, used, lambda r: r['grey'] > 0.3)]
rest = [r for r in rows if r['frame'] not in used]; random.shuffle(rest)
for r in rest:
    if len(sel) >= 190: break
    if r['frame'] in used: continue
    used.add(r['frame']); sel.append(dict(r, why='random_sand'))
os.makedirs(out, exist_ok=True)
for i, r in enumerate(sel):
    dst = f"{out}/{i:03d}_{r['why']}.jpg"
    Image.open(r['path']).save(dst, quality=95); r['file'] = os.path.basename(dst); r['source'] = os.path.basename(r['path'])
json.dump([{k: r[k] for k in ('file', 'source', 'why')} for r in sel], open(f"{out}/selection.json", 'w'), indent=1)
from collections import Counter; print(len(sel), Counter(r['why'] for r in sel), len(rows), 'frames', len({r['frame'] for r in rows}))
