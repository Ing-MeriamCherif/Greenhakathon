"""Review sheet: image | coloured mask overlay. Colours: sand=yellow rock=grey water=blue posidonia_dead=brown posidonia_live=green other=purple litter=red unknown=black"""
import sys
import numpy as np
from PIL import Image, ImageDraw
img, msk, out = sys.argv[1], sys.argv[2], sys.argv[3]; names = sys.argv[4:]
PAL = np.zeros((256, 3), np.uint8)
PAL[:7] = [(240, 220, 60), (150, 150, 150), (40, 90, 230), (140, 80, 20), (30, 170, 60), (170, 60, 200), (230, 20, 20)]
S = 260; C = 4
R = (len(names) + C - 1) // C
sheet = Image.new('RGB', (C * 2 * S, R * S), 'white')
for i, n in enumerate(names):
    im = Image.open(f"{img}/{n}.jpg").convert('RGB').resize((S, S))
    m = np.asarray(Image.open(f"{msk}/{n}.png").resize((S, S), Image.NEAREST))
    ov = Image.blend(im, Image.fromarray(PAL[m]), 0.5)
    ImageDraw.Draw(im).text((3, 3), n[:3], fill='red', stroke_width=2, stroke_fill='white')
    x, y = (i % C) * 2 * S, (i // C) * S
    sheet.paste(im, (x, y)); sheet.paste(ov, (x + S, y))
sheet.save(out, quality=78)
