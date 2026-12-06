import sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path("/home/jesser/Bureau/workspace storage/greenathon-prep")
sys.path.insert(0, str(ROOT / "p5"))
from litter_infer import LitterSeg, NAMES
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
CLS = {"Plastic": "4FD1C5", "Glass": "3FD08A", "Metal": "4C86FF", "Cardboard": "E9D6A6", "Wood": "A8743F", "Fabrics": "FF8A1E", "Other": "9FB8B6"}
S = 2  # draw at 1280 px for crisp text and lines
mono = ImageFont.truetype("fonts/geist-mono.ttf", 21 * S)
m = LitterSeg(str(ROOT / "data/deploy/p3final_seed0/model.onnx"), conf=0.5, threads=2)

def render(name, out, radius=0, conf=0.5):
    m.conf = conf
    im = cv2.imread(str(ROOT / "data/litter_p1/test/images" / name)); d = m(im)
    big = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), (640 * S, 640 * S), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    masks = [cv2.resize(k.astype(np.uint8), (640 * S, 640 * S), interpolation=cv2.INTER_NEAREST).astype(bool) for k in d["masks"]]
    for k, c in zip(masks, d["classes"]):
        big[k] = big[k] * .8 + np.array(hexrgb(CLS[NAMES[c]]), np.float32) * .2
    big = big.astype(np.uint8)
    for k, c in zip(masks, d["classes"]):
        cs, _ = cv2.findContours(k.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(big, cs, -1, hexrgb(CLS[NAMES[c]]), 2 * S, cv2.LINE_AA)
    pil = Image.fromarray(big); dr = ImageDraw.Draw(pil); placed = []
    for b, c, s in zip(d["boxes"] * S, d["classes"], d["scores"]):
        t1, t2 = NAMES[c].upper(), f" {s:.2f}"
        tw = dr.textlength(t1 + t2, font=mono); W, H = tw + 40 * S, 34 * S
        x = int(min(max(b[0], 6 * S), 640 * S - W - 6 * S)); y = int(b[1] - H - 6 * S)
        if y < 6 * S: y = int(b[3] + 6 * S)
        for _ in range(6):
            if not any(x < q[2] and x + W > q[0] and y < q[3] and y + H > q[1] for q in placed): break
            y -= H + 4 * S
        placed.append((x, y, x + W, y + H))
        dr.rounded_rectangle([x, y, x + W, y + H], H // 2, fill=(2, 16, 21))
        dr.ellipse([x + 12 * S, y + 13 * S, x + 20 * S, y + 21 * S], fill=hexrgb(CLS[NAMES[c]]))
        dr.text((x + 27 * S, y + 5 * S), t1, font=mono, fill=(233, 242, 238))
        dr.text((x + 27 * S + dr.textlength(t1, font=mono), y + 5 * S), t2, font=mono, fill=(159, 184, 182))
    if radius:
        a = Image.new("L", pil.size, 0); ImageDraw.Draw(a).rounded_rectangle([0, 0, pil.size[0] - 1, pil.size[1] - 1], radius * S, fill=255)
        pil = pil.convert("RGBA"); pil.putalpha(a); pil.save(out.replace(".jpg", ".png"))
    else:
        pil.convert("RGB").save(out, quality=92)
    print(out, len(d["scores"]), [f"{NAMES[c]} {s:.2f}" for c, s in zip(d["classes"], d["scores"])])

render("frame_4134_patch_960_960_jpg.rf.d86877018664add1f92a05938ed7a629.jpg", "img/hero_tile.png", radius=18, conf=0.7)
render("renamed_DJI_0477_tile_3_4_jpg.rf.c8a42d9dc481799bca1de1a462ec6d7c.jpg", "img/demo_tile.jpg", radius=18)
