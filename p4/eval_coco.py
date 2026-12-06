"""P4 check: score a predictions file the way the jury does (COCO mask mAP), plus the semantic mIoU.

  mask mAP50-95, mAP50, mAP75 and per class (pycocotools COCOeval, iouType 'segm'), box mAP for reference
  mIoU: every pixel gets the class of the most confident predicted mask above --conf (background otherwise),
        IoU per litter class over the whole split, mean over the 7 classes (background excluded)
  --conf-sweep 0.1,0.2,...: mIoU for several thresholds (pick it on VAL, then apply it on test)

Usage: python p4/eval_coco.py <gt_coco.json> <predictions.json> [--conf 0.25] [--conf-sweep 0.15,0.25,0.35] [--out report.json]
"""
import argparse, contextlib, io, json

import numpy as np
from pycocotools import mask as mask_utils
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def coco_map(gt, dt, iou_type):
    ev = COCOeval(gt, dt, iou_type)
    with contextlib.redirect_stdout(io.StringIO()):
        ev.evaluate(); ev.accumulate(); ev.summarize()
    per = {}
    for k, cid in enumerate(ev.params.catIds):
        pr = ev.eval["precision"][:, :, k, 0, -1]                      # IoU x recall, area all, maxDets 100
        per[gt.cats[cid]["name"]] = round(float(pr[pr > -1].mean()), 4) if (pr > -1).any() else None
    return {"mAP50_95": round(float(ev.stats[0]), 4), "mAP50": round(float(ev.stats[1]), 4),
            "mAP75": round(float(ev.stats[2]), 4), "per_class_mAP50_95": per}


def miou(gt, preds, conf, cat_ids):
    by_img = {}
    for d in preds:
        if d["score"] >= conf: by_img.setdefault(d["image_id"], []).append(d)
    idx = {c: i + 1 for i, c in enumerate(cat_ids)}
    inter = np.zeros(len(cat_ids)); union = np.zeros(len(cat_ids))
    for img_id, im in gt.imgs.items():
        h, w = im["height"], im["width"]
        g = np.zeros((h, w), np.uint8); p = np.zeros((h, w), np.uint8)
        for a in gt.imgToAnns.get(img_id, []):
            if a["category_id"] in idx: g[gt.annToMask(a) > 0] = idx[a["category_id"]]
        for d in sorted(by_img.get(img_id, []), key=lambda d: d["score"]):  # most confident painted last
            p[mask_utils.decode(d["segmentation"]) > 0] = idx[d["category_id"]]
        for c in range(1, len(cat_ids) + 1):
            gi, pi = g == c, p == c
            inter[c - 1] += (gi & pi).sum(); union[c - 1] += (gi | pi).sum()
    iou = np.where(union > 0, inter / np.maximum(union, 1), np.nan)
    return round(float(np.nanmean(iou)), 4), {gt.cats[c]["name"]: round(float(iou[i]), 4) for i, c in enumerate(cat_ids)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gt"); ap.add_argument("preds")
    ap.add_argument("--conf", type=float, default=0.25); ap.add_argument("--conf-sweep", default="")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    with contextlib.redirect_stdout(io.StringIO()):
        gt = COCO(a.gt)
    preds = json.load(open(a.preds))
    with contextlib.redirect_stdout(io.StringIO()):
        dt = gt.loadRes(preds)
    cat_ids = sorted(c for c in gt.getCatIds() if gt.getAnnIds(catIds=[c]))  # classes with objects (skips id 0)
    out = {"predictions": a.preds, "objects": len(preds), "images": len(gt.imgs),
           "mask": coco_map(gt, dt, "segm"), "box": coco_map(gt, dt, "bbox")}
    for c in ([float(x) for x in a.conf_sweep.split(",")] if a.conf_sweep else [a.conf]):
        m, per = miou(gt, preds, c, cat_ids)
        out.setdefault("mIoU", {})[str(c)] = {"mIoU": m, "per_class": per}
    print(json.dumps(out, indent=1))
    if a.out: json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
