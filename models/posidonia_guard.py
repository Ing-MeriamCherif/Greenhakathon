"""PosidoniaGuard: coast map + litter outlines -> one action per grid cell, a GeoJSON map and a GPS/position pick list.

Actions:  PROTECT (living meadow, or a clean dead pile = erosion shield)   HUMAN (litter on rock/water/near Posidonia,
          or plastic trapped in a pile)   MACHINE (litter on open sand)   RECOVER (dead pile in a flagged obstruction zone)
          CLEAN (nothing to do)

Usage:
  python posidonia_guard.py <out_dir> <img1.jpg> [img2.jpg ...]
      [--yolo litter_best.pt]          litter from the Kaggle YOLO model (else: the dataset's own polygons, for the demo)
      [--labels <yolo_labels_dir>]     where the dataset polygons live (demo mode)
      [--gsd 0.0016]                   metres per pixel (DJI-class camera at ~5 m: ~1.6 mm/px -> a 640 px patch is ~1 m)
      [--cell 0.25]                    cell size in metres
      [--origin lon,lat]               georeference of the image's top-left corner (else local metres)
      [--obstruction x0,y0,x1,y1]      pixel box of a harbour/ramp/entrance where dead piles must be RECOVERed (repeatable)
"""
import argparse, csv, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
COAST = ['sand', 'rock', 'water', 'posidonia_dead', 'posidonia_live', 'other']
LITTER = ['Cardboard', 'Fabrics', 'Glass', 'Metal', 'Other', 'Plastic', 'Wood']
COAST_COL = np.array([(235, 215, 150), (120, 120, 120), (40, 90, 200), (140, 90, 40), (20, 160, 60), (190, 170, 210)], np.uint8)
ACT_COL = {'MACHINE': (30, 110, 255), 'HUMAN': (255, 140, 0), 'PROTECT': (0, 200, 80), 'RECOVER': (170, 60, 220), 'CLEAN': None}
LIVE_MIN, DEAD_MIN, DENSITY_T, RING_M = 0.05, 0.15, 10.0, 0.10   # fractions, items per m², metres

def decide(c):
    """c: dict with frac{class}, n_litter, density, obstruction, near_posidonia. Returns (action, reason)."""
    f = c['frac']
    if f['posidonia_live'] >= LIVE_MIN:
        return 'PROTECT', 'living meadow: never touched'
    if f['posidonia_dead'] >= DEAD_MIN:
        if c['obstruction']:
            return 'RECOVER', 'dead pile blocking a harbour/ramp/entrance: clean, then reuse'
        if c['density'] > DENSITY_T:
            return 'HUMAN', 'plastic trapped in a dead pile: hand-pick plastic, leave the leaves'
        return 'PROTECT', 'clean dead pile: leave it as the erosion shield'
    if c['n_litter'] > 0:
        major = max(f, key=f.get)
        if major != 'sand' or c['near_posidonia']:
            return 'HUMAN', f'litter on {major}' + (' next to Posidonia' if c['near_posidonia'] else '') + ': machines cannot go there'
        return 'MACHINE', 'litter on open sand: beach-cleaning machine'
    return 'CLEAN', 'nothing to collect'

def analyze(lab, lit, gsd=0.0016, cell=0.25, obstruction=()):
    """Coast class map + litter list -> list of cells {box, action, reason, c (features), items}."""
    H, W = lab.shape
    lmask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(lmask)
    for _, _, poly in lit: d.polygon(poly, fill=1)
    lmask = np.asarray(lmask, bool)
    valid = ~lmask   # coast fractions measured where there is no litter on top
    pos = np.isin(lab, (3, 4)) & valid
    near = binary_dilation(pos, iterations=max(1, int(RING_M / gsd)))
    cpx = max(8, int(round(cell / gsd)))
    cent = [(c, s, poly, np.mean([p[0] for p in poly]), np.mean([p[1] for p in poly])) for c, s, poly in lit]
    obst = [tuple(map(int, b.split(','))) if isinstance(b, str) else tuple(b) for b in obstruction]
    out = []
    for y0 in range(0, H, cpx):
        for x0 in range(0, W, cpx):
            y1, x1 = min(H, y0 + cpx), min(W, x0 + cpx)
            L, V = lab[y0:y1, x0:x1], valid[y0:y1, x0:x1]
            tot = max(1, V.sum())
            frac = {k: float(((L == i) & V).sum() / tot) for i, k in enumerate(COAST)}
            items = [t for t in cent if x0 <= t[3] < x1 and y0 <= t[4] < y1]
            ob = any(bx0 < x1 and x0 < bx1 and by0 < y1 and y0 < by1 for bx0, by0, bx1, by1 in obst)
            nearp = bool((near[y0:y1, x0:x1] & lmask[y0:y1, x0:x1]).any())
            c = dict(frac=frac, n_litter=len(items), density=len(items) / ((y1 - y0) * (x1 - x0) * gsd ** 2),
                     obstruction=ob, near_posidonia=nearp)
            a, why = decide(c)
            out.append(dict(box=(x0, y0, x1, y1), action=a, reason=why, c=c, items=items))
    return out

def litter_from_labels(img_path, labels_dir, size):
    """Dataset polygons (YOLO-seg txt) -> list of (class, conf, polygon[(x,y)...])."""
    stem = os.path.splitext(os.path.basename(img_path))[0]
    sel = os.path.join(os.path.dirname(img_path), 'selection.json')
    if os.path.exists(sel):   # labelling copies are renamed: map back to the dataset file
        m = {r['file'][:-4]: os.path.splitext(r['source'])[0] for r in json.load(open(sel))}
        stem = m.get(stem, stem)
    p, out = os.path.join(labels_dir, stem + '.txt'), []
    if os.path.exists(p):
        for line in open(p):
            v = line.split()
            if len(v) < 7: continue
            xy = [float(t) for t in v[1:]]
            out.append((int(v[0]), 1.0, [(xy[k] * size[0], xy[k + 1] * size[1]) for k in range(0, len(xy) - 1, 2)]))
    return out

def litter_from_yolo(model, img_path):
    r = model.predict(img_path, imgsz=640, conf=0.25, verbose=False)[0]
    if r.masks is None: return []
    return [(int(c), float(s), [tuple(p) for p in poly]) for c, s, poly in zip(r.boxes.cls, r.boxes.conf, r.masks.xy) if len(poly) > 2]

def run(args):
    from coast_seg import CoastSeg
    os.makedirs(args.out, exist_ok=True)
    seg = CoastSeg(args.weights)
    yolo = None
    if args.yolo:
        from ultralytics import YOLO; yolo = YOLO(args.yolo)
    features, picks, totals = [], [], {'images': 0, 'items': 0, 'plastic': 0, 'm2': {}, 'posidonia_protected_m2': 0.0}
    for ip in args.images:
        name = os.path.splitext(os.path.basename(ip))[0]
        rgb = np.asarray(Image.open(ip).convert('RGB')); H, W = rgb.shape[:2]
        lab, conf = seg.predict(rgb)
        lit = litter_from_yolo(yolo, ip) if yolo else litter_from_labels(ip, args.labels, (W, H))
        cells = analyze(lab, lit, args.gsd, args.cell, args.obstruction)
        acts = []
        for cl_ in cells:
            (x0, y0, x1, y1), a, why, c = cl_['box'], cl_['action'], cl_['reason'], cl_['c']
            acts.append((x0, y0, x1, y1, a))
            area = (y1 - y0) * (x1 - x0) * args.gsd ** 2
            totals['m2'][a] = totals['m2'].get(a, 0) + area
            if a == 'PROTECT': totals['posidonia_protected_m2'] += area * (c['frac']['posidonia_dead'] + c['frac']['posidonia_live'])
            features.append(feature(args, name, (x0, y0, x1, y1), a, why, c, H))
            for cl, s, poly, cx, cy in cl_['items']:
                X, Y = to_world(args, cx, cy, H)
                picks.append(dict(image=name, item=len(picks) + 1, litter=LITTER[cl], conf=round(s, 2), action=a,
                                  x=round(X, 6), y=round(Y, 6), reason=why))
        totals['images'] += 1; totals['items'] += len(lit); totals['plastic'] += sum(1 for t in lit if LITTER[t[0]] == 'Plastic')
        draw(rgb, lab, lit, acts, f"{args.out}/{name}_guard.jpg")
    crs = 'EPSG:4326' if args.origin else 'local metres (x right, y up from the image bottom-left); pass --origin for GPS'
    json.dump({'type': 'FeatureCollection', 'crs_note': crs, 'features': features}, open(f"{args.out}/zones.geojson", 'w'))
    with open(f"{args.out}/pick_list.csv", 'w', newline='') as fh:
        w = csv.DictWriter(fh, ['image', 'item', 'litter', 'conf', 'action', 'x', 'y', 'reason']); w.writeheader()
        w.writerows(p for p in picks if p['action'] in ('HUMAN', 'MACHINE'))
    totals['m2'] = {k: round(v, 3) for k, v in totals['m2'].items()}
    totals['posidonia_protected_m2'] = round(totals['posidonia_protected_m2'], 3)
    totals['plastic_share'] = round(totals['plastic'] / max(1, totals['items']), 3)
    totals['actions_per_item'] = {a: sum(1 for p in picks if p['action'] == a) for a in ACT_COL}
    totals['litter_source'] = 'YOLO model' if yolo else 'dataset polygons (demo: no trained YOLO yet)'
    json.dump(totals, open(f"{args.out}/summary.json", 'w'), indent=1); print(json.dumps(totals, indent=1))

def to_world(args, px, py, H):
    if args.origin:   # top-left lon,lat; north-up image assumed
        lon0, lat0 = map(float, args.origin.split(','))
        return lon0 + px * args.gsd / (111320 * math.cos(math.radians(lat0))), lat0 - py * args.gsd / 110540
    return px * args.gsd, (H - py) * args.gsd

def feature(args, name, box, a, why, c, H):
    x0, y0, x1, y1 = box
    ring = [to_world(args, x, y, H) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))]
    return {'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [[list(map(lambda v: round(v, 7), p)) for p in ring]]},
            'properties': {'image': name, 'action': a, 'reason': why, 'litter_items': c['n_litter'],
                           **{k: round(v, 3) for k, v in c['frac'].items()}}}

def draw(rgb, lab, lit, acts, path):
    H, W = lab.shape
    base = Image.fromarray(rgb); seg = Image.blend(base, Image.fromarray(COAST_COL[np.minimum(lab, 5)]), 0.55)
    dec = base.convert('RGBA'); ov = Image.new('RGBA', dec.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for x0, y0, x1, y1, a in acts:
        if ACT_COL[a]: d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=ACT_COL[a] + (90,), outline=ACT_COL[a] + (255,), width=2)
    for cl, s, poly, *_ in lit:
        d.polygon(poly, outline=(255, 0, 0, 255), width=3)
    dec = Image.alpha_composite(dec, ov).convert('RGB')
    sheet = Image.new('RGB', (W * 3 + 20, H + 60), 'white'); [sheet.paste(im, (i * (W + 10), 60)) for i, im in enumerate((base, seg, dec))]
    d = ImageDraw.Draw(sheet); d.text((5, 5), 'image', fill='black'); d.text((W + 15, 5), 'coast map', fill='black')
    d.text((2 * W + 25, 5), 'decision (red = litter)', fill='black')
    for i, (k, col) in enumerate(zip(COAST, COAST_COL)):
        d.rectangle([W + 15 + (i % 3) * 110, 22 + (i // 3) * 18, W + 27 + (i % 3) * 110, 34 + (i // 3) * 18], fill=tuple(int(v) for v in col)); d.text((W + 31 + (i % 3) * 110, 22 + (i // 3) * 18), k, fill='black')
    for i, (k, col) in enumerate([(k, c) for k, c in ACT_COL.items() if c]):
        d.rectangle([2 * W + 25 + (i % 2) * 110, 22 + (i // 2) * 18, 2 * W + 37 + (i % 2) * 110, 34 + (i // 2) * 18], fill=col); d.text((2 * W + 41 + (i % 2) * 110, 22 + (i // 2) * 18), k, fill='black')
    sheet.save(path, quality=85)

if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('images', nargs='+')
    ap.add_argument('--weights', default=f'{here}/weights/coast_head.pt'); ap.add_argument('--yolo')
    ap.add_argument('--labels', default=f'{here}/../samples/_download/Data/train/labels')
    ap.add_argument('--gsd', type=float, default=0.0016); ap.add_argument('--cell', type=float, default=0.25)
    ap.add_argument('--origin'); ap.add_argument('--obstruction', action='append', default=[])
    run(ap.parse_args())
