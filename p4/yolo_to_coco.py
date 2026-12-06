"""P4 helper: build a COCO ground-truth file (instance masks as polygons) from a YOLO-seg split.

Used to check our predictions file with the official COCO tools before sending it: the jury scores with COCO
mask mAP, so we score ourselves the same way on our clean test (and on the official test).

Category ids follow the Roboflow COCO export: 0 = the dataset itself (super-category, never used by an object),
1..7 = the 7 litter classes in data.yaml order. Image ids = 1..N in file-name order.

Usage: python p4/yolo_to_coco.py <split_dir with images/ and labels/> <out.json> [--data data/litter_p1/data.yaml]
"""
import argparse, json
from pathlib import Path

import cv2
import numpy as np
import yaml
from pycocotools import mask as mask_utils

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def class_names(data_yaml):
    n = yaml.safe_load(open(data_yaml))["names"]
    return list(n.values()) if isinstance(n, dict) else list(n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("split"); ap.add_argument("out")
    ap.add_argument("--data", default="data/litter_p1/data.yaml")
    a = ap.parse_args()
    names = class_names(a.data); split = Path(a.split)
    cats = [{"id": 0, "name": "litter", "supercategory": "none"}] + \
           [{"id": i + 1, "name": n, "supercategory": "litter"} for i, n in enumerate(names)]
    images, anns = [], []
    for img_id, p in enumerate(sorted(q for q in (split / "images").iterdir() if q.suffix.lower() in IMG_EXT), 1):
        h, w = cv2.imread(str(p)).shape[:2]
        images.append({"id": img_id, "file_name": p.name, "height": h, "width": w})
        lab = split / "labels" / (p.stem + ".txt")
        if not lab.exists(): continue
        for line in lab.read_text().splitlines():
            v = line.split()
            if len(v) < 7: continue                     # a polygon needs at least 3 points
            xy = (np.array(v[1:], float).reshape(-1, 2) * [w, h])
            poly = xy.flatten().round(2).tolist()
            rle = mask_utils.frPyObjects([poly], h, w)
            x0, y0 = xy.min(0); x1, y1 = xy.max(0)
            anns.append({"id": len(anns) + 1, "image_id": img_id, "category_id": int(v[0]) + 1, "segmentation": [poly],
                         "area": float(mask_utils.area(mask_utils.merge(rle))), "iscrowd": 0,
                         "bbox": [round(float(x0), 2), round(float(y0), 2), round(float(x1 - x0), 2), round(float(y1 - y0), 2)]})
    json.dump({"images": images, "annotations": anns, "categories": cats}, open(a.out, "w"))
    print(f"{a.out}: {len(images)} images, {len(anns)} objects, categories 1..{len(names)} = {names}")


if __name__ == "__main__":
    main()
