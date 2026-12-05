"""Sheet of images with a 4x4 grid (cells a1..d4: letter=row, digit=col) for cell-level seed labelling."""
import sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; names = sys.argv[3:]
S = 400; C = 3; R = (len(names) + C - 1) // C
sheet = Image.new('RGB', (C * S, R * S), 'white')
for i, n in enumerate(names):
    im = Image.open(f"{src}/{n}.jpg").convert('RGB').resize((S - 8, S - 8)); d = ImageDraw.Draw(im); g = (S - 8) / 4
    for k in range(1, 4):
        d.line([(k * g, 0), (k * g, S)], fill='yellow', width=1); d.line([(0, k * g), (S, k * g)], fill='yellow', width=1)
    for r in range(4):
        for c in range(4):
            d.text((c * g + 3, r * g + 3), f"{'abcd'[r]}{c+1}", fill='yellow', stroke_width=2, stroke_fill='black')
    d.text((S / 2 - 30, S - 30), n[:3], fill='red', stroke_width=3, stroke_fill='white')
    sheet.paste(im, ((i % C) * S + 4, (i // C) * S + 4))
sheet.save(out, quality=82)
