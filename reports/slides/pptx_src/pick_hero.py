import sys, random
from pathlib import Path
import cv2, numpy as np
from PIL import Image
ROOT = Path("/home/jesser/Bureau/workspace storage/greenathon-prep")
sys.path.insert(0, str(ROOT / "p5")); sys.path.insert(0, ".")
from litter_infer import LitterSeg, NAMES
m = LitterSeg(str(ROOT / "data/deploy/p3final_seed0/model.onnx"), conf=0.5, threads=2)
test = sorted((ROOT / "data/litter_p1/test/images").glob("*.jpg")); random.Random(1).shuffle(test)
c = []
for p in test[:500]:
    im = cv2.imread(str(p))
    if (im.sum(2) == 0).mean() > 0.01: continue          # skip rotated tiles with black corners
    d = m(im); n = len(d["scores"])
    if not 2 <= n <= 5: continue
    area = np.any(d["masks"], 0).mean() if n else 0
    v = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[..., 2].mean()
    if not .04 <= area <= .3: continue
    s = d["scores"].mean() * 3 + v / 255 + len(set(d["classes"].tolist())) * .4
    c.append((s, p.name))
c.sort(reverse=True)
top = c[:12]; print(*[f"{s:.2f} {n}" for s, n in top], sep="\n")
sh = Image.new("RGB", (4 * 320, 3 * 320))
for i, (_, n) in enumerate(top):
    sh.paste(Image.open(ROOT / "data/litter_p1/test/images" / n).resize((320, 320)), ((i % 4) * 320, (i // 4) * 320))
sh.save("hero_candidates.jpg", quality=85)
