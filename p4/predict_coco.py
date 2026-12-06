"""P4: predictions on the test images in COCO results format, masks included -> <Team>_predictions.json.

One entry per detected object: image_id, category_id, segmentation (COCO RLE at the image's full resolution),
bbox [x, y, w, h], score. Masks are computed at native resolution (Ultralytics retina_masks), not at the model's
160 x 160 prototype size: the jury scores at full resolution and small litter needs the detail.

Ids:
  --gt <coco.json>   use the jury's (or our) ground-truth file: image ids matched by file name, category ids
                     matched by class name (robust to the jury's numbering)
  no --gt            image id = 1..N in file-name order, category id = class index + 1 (Roboflow COCO convention);
                     a sidecar <out>.images.json lists id -> file name

Usage: python p4/predict_coco.py <best.pt> <images_dir> --out <Team>_predictions.json [--gt test_coco.json]
Settings are the standard ones for mAP: conf 0.001, NMS IoU 0.7, at most 100 objects per image (COCO maxDets).
"""
import argparse, json, re, time
from pathlib import Path

import numpy as np
from pycocotools import mask as mask_utils
from ultralytics import YOLO

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
norm = lambda s: re.sub(r"[^a-z]", "", s.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("weights"); ap.add_argument("images"); ap.add_argument("--out", required=True)
    ap.add_argument("--gt", default=None); ap.add_argument("--conf", type=float, default=0.001)
    ap.add_argument("--iou", type=float, default=0.7); ap.add_argument("--max-det", type=int, default=100)
    ap.add_argument("--imgsz", type=int, default=640); ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None)
    a = ap.parse_args()

    model = YOLO(a.weights); names = model.names                          # {0: 'Cardboard', ...}
    imgs = sorted(p for p in Path(a.images).iterdir() if p.suffix.lower() in IMG_EXT)
    if a.gt:
        gt = json.load(open(a.gt))
        by_name = {Path(im["file_name"]).name: im["id"] for im in gt["images"]}
        missing = [p.name for p in imgs if p.name not in by_name]
        assert not missing, f"{len(missing)} images not in the GT file, e.g. {missing[:3]}"
        gcat = {norm(c["name"]): c["id"] for c in gt["categories"]}
        # names may differ slightly (official yaml says 'Cardboar'): match on the first 6 letters as a fallback
        cat_of = {}
        for k, n in names.items():
            hit = gcat.get(norm(n)) or next((v for g, v in gcat.items() if g[:6] == norm(n)[:6]), None)
            assert hit is not None, f"class {n} not found in the GT categories {list(gcat)}"
            cat_of[k] = hit
        img_id = {p.name: by_name[p.name] for p in imgs}
    else:
        cat_of = {k: k + 1 for k in names}
        img_id = {p.name: i for i, p in enumerate(imgs, 1)}
        json.dump([{"id": img_id[p.name], "file_name": p.name} for p in imgs],
                  open(Path(a.out).with_suffix(".images.json"), "w"), indent=0)
    print("category ids:", {names[k]: v for k, v in cat_of.items()})

    res, t0 = [], time.time()
    for i in range(0, len(imgs), a.batch):
        chunk = imgs[i:i + a.batch]
        for p, r in zip(chunk, model.predict([str(q) for q in chunk], imgsz=a.imgsz, conf=a.conf, iou=a.iou,
                                             max_det=a.max_det, retina_masks=True, verbose=False, device=a.device)):
            if r.masks is None: continue
            m = r.masks.data.cpu().numpy() > 0.5                          # (n, H, W) at the image's resolution
            xyxy = r.boxes.xyxy.cpu().numpy(); sc = r.boxes.conf.cpu().numpy(); cl = r.boxes.cls.cpu().numpy().astype(int)
            rles = mask_utils.encode(np.asfortranarray(m.transpose(1, 2, 0).astype(np.uint8)))
            for k in range(len(sc)):
                rle = rles[k]; rle["counts"] = rle["counts"].decode("ascii")
                x0, y0, x1, y1 = xyxy[k]
                res.append({"image_id": img_id[p.name], "category_id": int(cat_of[cl[k]]), "segmentation": rle,
                            "bbox": [round(float(x0), 2), round(float(y0), 2), round(float(x1 - x0), 2), round(float(y1 - y0), 2)],
                            "score": round(float(sc[k]), 5)})
        print(f"\r{min(i + a.batch, len(imgs))}/{len(imgs)} images, {len(res)} objects", end="", flush=True)
    json.dump(res, open(a.out, "w"))
    mb = Path(a.out).stat().st_size / 2**20
    print(f"\nsaved {a.out}: {len(res)} objects on {len(imgs)} images, {mb:.1f} MB, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
