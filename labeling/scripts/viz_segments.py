"""Contact sheet: image | SAM segments with ids, for review."""
import sys, os, numpy as np
from PIL import Image, ImageDraw
src, segd, out = sys.argv[1], sys.argv[2], sys.argv[3]; names = sys.argv[4:]
S = 320; rng = np.random.default_rng(0); pal = rng.integers(40, 255, (2000, 3)).astype(np.uint8); pal[0] = 0
sheet = Image.new('RGB', (2 * S, S * len(names)), 'white')
for i, n in enumerate(names):
    im = Image.open(f"{src}/{n}.jpg").convert('RGB').resize((S, S))
    seg = np.load(f"{segd}/{n}.npy")
    col = Image.fromarray(pal[seg]).resize((S, S), Image.NEAREST)
    ov = Image.blend(im, col, 0.55); d = ImageDraw.Draw(ov)
    sc = S / seg.shape[0]
    for k in np.unique(seg)[1:]:
        ys, xs = np.nonzero(seg == k)
        if len(ys) < 400: continue
        d.text((xs.mean() * sc, ys.mean() * sc), str(k), fill='white', stroke_width=2, stroke_fill='black')
    ImageDraw.Draw(im).text((4, 4), n, fill='red', stroke_width=2, stroke_fill='white')
    sheet.paste(im, (0, i * S)); sheet.paste(ov, (S, i * S))
sheet.save(out, quality=80)
