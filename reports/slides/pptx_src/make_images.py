"""Deck images in the CoastEye UI palette (no purple/magenta, no glow).
bg.png (slide background), hero.png (title image with baked fade), pred_tile.png (final model on an unseen clean-test tile),
sam2_sheet.png (annotator vs SAM 2 outlines)."""
import sys, random
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/home/jesser/Bureau/workspace storage/greenathon-prep")
OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
FONTS = Path(__file__).parent / "fonts"
sys.path.insert(0, str(ROOT / "p5"))
from litter_infer import LitterSeg, NAMES

hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
ABYSS, TRENCH, LAGOON = hexrgb("021015"), hexrgb("0A3440"), hexrgb("127A7A")
CLS = {"Plastic": "4FD1C5", "Glass": "3FD08A", "Metal": "4C86FF", "Cardboard": "E9D6A6",
       "Wood": "A8743F", "Fabrics": "FF8A1E", "Other": "9FB8B6"}
rng = np.random.default_rng(0)


def grain(h, w, amp):
    return rng.normal(0, amp, (h, w, 1))


# ---------- 1. background: abyss + two soft radial glows (as in the UI) + light grain
W, H = 1920, 1080
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
img = np.zeros((H, W, 3), np.float32) + ABYSS
def radial(cx, cy, rx, ry, color, a):
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    k = np.clip(1 - d, 0, 1) ** 1.6 * a
    return k[..., None], np.array(color, np.float32)
for cx, cy, rx, ry, c, a in [(0.85 * W, 0, 1.15 * W * .55, 0.9 * H * .55 * 1.6, LAGOON, .22), (0, H, .9 * W * .6, .7 * H * .6 * 1.6, TRENCH, .55)]:
    k, col = radial(cx, cy, rx, ry, c, a)
    img = img * (1 - k) + col * k
img = np.clip(img + grain(H, W, 2.2), 0, 255).astype(np.uint8)
Image.fromarray(img).save(OUT / "bg.png", optimize=True)

# ---------- 2. final model on unseen clean-test tiles: pick a varied, confident tile
model = LitterSeg(str(ROOT / "data/deploy/p3final_seed0/model.onnx"), conf=0.4, threads=2)
test = sorted((ROOT / "data/litter_p1/test/images").glob("*.jpg"))
random.Random(3).shuffle(test)
best = None
for p in test[:220]:
    im = cv2.imread(str(p)); d = model(im)
    n = len(d["scores"]); k = len(set(d["classes"].tolist()))
    if 3 <= n <= 7 and k >= 3:
        c = d["boxes"].reshape(-1, 2, 2).mean(1).mean(0)
        edge = np.mean([(b[0] < 4) | (b[1] < 30) | (b[2] > 636) | (b[3] > 636) for b in d["boxes"]])
        s = k * 2 + float(np.mean(d["scores"])) * 3 + min(n, 6) * .3 - np.linalg.norm(c - 320) / 80 - edge * 3
        if best is None or s > best[0]: best = (s, p, im, d)
_, p_best, im, det = best
print("pred tile:", p_best.name, len(det["scores"]), [NAMES[c] for c in det["classes"]])

mono = ImageFont.truetype(str(FONTS / "geist-mono.ttf"), 15)
def draw_pred(im, det, scale=1.0):
    base = cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32)
    for m, c in zip(det["masks"], det["classes"]):
        col = np.array(hexrgb(CLS[NAMES[c]]), np.float32)
        base[m] = base[m] * .72 + col * .28
    out = base.astype(np.uint8)
    for m, c in zip(det["masks"], det["classes"]):
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(out, cs, -1, hexrgb(CLS[NAMES[c]]), 2, cv2.LINE_AA)
    pil = Image.fromarray(out); dr = ImageDraw.Draw(pil)
    for b, c, s in zip(det["boxes"], det["classes"], det["scores"]):
        t = f"{NAMES[c].upper()} {s:.2f}"; tw = dr.textlength(t, font=mono)
        x, y = int(min(max(b[0], 4), 636 - tw - 24)), int(max(4, b[1] - 27))
        dr.rounded_rectangle([x, y, x + tw + 24, y + 22], 11, fill=(2, 16, 21), outline=(40, 70, 78))
        dr.ellipse([x + 7, y + 8, x + 13, y + 14], fill=hexrgb(CLS[NAMES[c]]))
        dr.text((x + 17, y + 3), t[: len(NAMES[c])], font=mono, fill=(233, 242, 238))
        dr.text((x + 17 + dr.textlength(NAMES[c].upper() + " ", font=mono), y + 3), f"{s:.2f}", font=mono, fill=(159, 184, 182))
    return pil
pred = draw_pred(im, det)
pred.save(OUT / "pred_tile.png", optimize=True)
(OUT / "pred_tile.txt").write_text(f"{p_best.name}\n{len(det['scores'])} objects: {[NAMES[c] for c in det['classes']]}\n")

# ---------- 3. title image: tile on the right, faded into the abyss on the left and bottom, faint scanlines
HW, HH = 1140, 1080
t = pred.resize((HH, HH), Image.LANCZOS)
canvas = np.zeros((HH, HW, 3), np.float32) + ABYSS
canvas[:, HW - HH:] = np.asarray(t, np.float32)
x = np.linspace(0, 1, HW)[None, :, None]
fx = np.interp(x, [0, .14, .36, .7, 1], [1, .92, .55, .08, .2])
y = np.linspace(0, 1, HH)[:, None, None]
fy = np.clip(np.interp(y, [0, .18, .74, 1], [.7, 0, 0, .95]), 0, 1)
f = 1 - (1 - fx) * (1 - fy)
canvas = canvas * (1 - f) + np.array(ABYSS, np.float32) * f
canvas = np.clip(canvas + grain(HH, HW, 2.0), 0, 255).astype(np.uint8)
Image.fromarray(canvas).save(OUT / "hero.png", optimize=True)

# ---------- 4. SAM 2 vs annotator outlines (train set), annotator = sand, SAM 2 = leaf
def polys(path):
    out = []
    if not path.exists(): return out
    for line in path.read_text().splitlines():
        v = line.split()
        if len(v) < 7: continue
        out.append((int(v[0]), (np.array(v[1:], np.float32).reshape(-1, 2) * 640).astype(np.int32)))
    return out
def mask(poly):
    m = np.zeros((640, 640), np.uint8); cv2.fillPoly(m, [poly], 1); return m
cands = []
labs = sorted((ROOT / "data/litter_p1/train/labels").glob("*.txt"))
random.Random(7).shuffle(labs)
for lp in labs:
    if lp.name.startswith("cp_"): continue
    a, b = polys(lp), polys(ROOT / "data/litter_p3_sam_labels/train/labels" / lp.name)
    if len(a) != len(b): continue
    for (ca, pa), (cb, pb) in zip(a, b):
        ma, mb = mask(pa), mask(pb)
        area = ma.sum()
        if area < 2500 or area > 40000: continue
        if min(pa.min(), pb.min()) < 12 or max(pa.max(), pb.max()) > 628: continue
        iou = (ma & mb).sum() / max((ma | mb).sum(), 1)
        if .78 <= iou <= .87: cands.append((NAMES[ca], iou, lp, pa, pb))
    if len(cands) > 1500: break
pick, seen = [], {}
for c in sorted(cands, key=lambda z: abs(z[1] - .83)):
    if seen.get(c[0], 0) < (2 if c[0] == "Plastic" else 1) and len(pick) < 6: pick.append(c); seen[c[0]] = seen.get(c[0], 0) + 1
T, G = 300, 14
sheet = Image.new("RGB", (3 * T + 2 * G, 2 * T + G), ABYSS)
lab = ImageFont.truetype(str(FONTS / "geist-mono.ttf"), 14)
for i, (name, iou, lp, pa, pb) in enumerate(pick):
    im = cv2.cvtColor(cv2.imread(str(ROOT / "data/litter_p1/train/images" / (lp.stem + ".jpg"))), cv2.COLOR_BGR2RGB)
    x0, y0 = np.minimum(pa.min(0), pb.min(0)); x1, y1 = np.maximum(pa.max(0), pb.max(0))
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) * 1.35 + 20
    X0, Y0 = int(np.clip(cx - s / 2, 0, 640 - s)), int(np.clip(cy - s / 2, 0, 640 - s)); S = int(min(s, 640))
    k = T / S
    crop = cv2.resize(im[Y0:Y0 + S, X0:X0 + S], (T, T), interpolation=cv2.INTER_CUBIC)
    for poly, col in [(pa, "E9D6A6"), (pb, "3FD08A")]:
        q = ((poly - [X0, Y0]) * k).astype(np.int32)
        cv2.polylines(crop, [q], True, hexrgb(col), 2, cv2.LINE_AA)
    tile = Image.fromarray(crop); dr = ImageDraw.Draw(tile)
    t = f"{name.upper()}  IoU {iou:.2f}"; tw = dr.textlength(t, font=lab)
    dr.rounded_rectangle([8, 8, 8 + tw + 18, 32], 12, fill=(2, 16, 21)); dr.text((17, 12), t, font=lab, fill=(233, 242, 238))
    m = Image.new("L", (T, T), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, T - 1, T - 1], 14, fill=255)
    sheet.paste(tile, ((i % 3) * (T + G), (i // 3) * (T + G)), m)
sheet.save(OUT / "sam2_sheet.png", optimize=True)
print("sam2 picks:", [(p[0], round(float(p[1]), 2)) for p in pick])
