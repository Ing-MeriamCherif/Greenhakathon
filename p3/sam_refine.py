"""P3 contribution 1: agreement-gated SAM 2 refinement of the training masks (foundation model as teacher).

For every training object, SAM 2.1 is prompted with the box of the annotator's polygon. Its mask replaces the polygon
only when both agree and SAM's answer is clean:
  - IoU(SAM mask, annotator polygon) >= IOU_MIN (0.75): same object, only the outline changes;
  - the largest connected piece holds >= 90% of SAM's mask (no fragmented answer, a known SAM failure on fabric);
otherwise the annotator's polygon is kept. Measured on 150 train images: median IoU 0.90, 27% of objects between 0.6
and 0.85 (SAM tighter around caps and bottles, the annotators' outlines slightly generous).
Why gated: the val/test labels keep the annotators' style, so blind replacement could move the model away from it.

Only train labels change (copy-paste images included). Images, val and test are untouched.
Usage: python p3/sam_refine.py <dataset_dir (litter_p1)> <out_dir> [--iou-min 0.75] [--sam labeling/weights/sam2.1_t.pt]
Output: <out>/train/labels/*.txt, refine_stats.json, refine_examples.jpg
"""
import argparse, json, sys, time
from pathlib import Path

import cv2
import numpy as np
from ultralytics import SAM

NAMES = ["Cardboard", "Fabrics", "Glass", "Metal", "Other", "Plastic", "Wood"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("out")
    ap.add_argument("--iou-min", type=float, default=0.75); ap.add_argument("--piece-min", type=float, default=0.90)
    ap.add_argument("--sam", default="labeling/weights/sam2.1_t.pt"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    D, OUT = Path(a.data), Path(a.out); (OUT / "train" / "labels").mkdir(parents=True, exist_ok=True)
    sam = SAM(a.sam)
    imgs = sorted((D / "train" / "images").iterdir())
    if a.limit: imgs = imgs[:a.limit]
    st = {"objects": 0, "replaced": 0, "kept_low_iou": 0, "kept_fragmented": 0, "kept_small": 0,
          "per_class": {n: {"objects": 0, "replaced": 0} for n in NAMES}, "iou_hist": [0] * 10}
    examples, t0 = [], time.time()
    for k, p in enumerate(imgs):
        lab_in = D / "train" / "labels" / (p.stem + ".txt")
        lines = [l for l in lab_in.read_text().split("\n") if l.strip()] if lab_in.exists() else []
        objs = []
        for l in lines:
            v = l.split(); c = int(v[0]); q = np.round(np.array(v[1:], float).reshape(-1, 2) * 640).astype(np.int32)
            objs.append((c, q, l))
        out_lines = []
        if objs:
            boxes = []
            for c, q, _ in objs:
                x, y, w, h = cv2.boundingRect(q); boxes.append([x, y, x + max(w, 1), y + max(h, 1)])
            masks = sam(str(p), bboxes=boxes, verbose=False)[0].masks.data.cpu().numpy() > 0.5
            for (c, q, line), s in zip(objs, masks):
                st["objects"] += 1; st["per_class"][NAMES[c]]["objects"] += 1
                g = np.zeros((640, 640), np.uint8); cv2.fillPoly(g, [q], 1); g = g.astype(bool)
                iou = (g & s).sum() / max((g | s).sum(), 1); st["iou_hist"][min(int(iou * 10), 9)] += 1
                if iou < a.iou_min: st["kept_low_iou"] += 1; out_lines.append(line); continue
                n, cc, stats, _ = cv2.connectedComponentsWithStats(s.astype(np.uint8), connectivity=8)
                big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])) if n > 1 else 0
                if n <= 1 or stats[big, cv2.CC_STAT_AREA] < a.piece_min * s.sum():
                    st["kept_fragmented"] += 1; out_lines.append(line); continue
                piece = (cc == big).astype(np.uint8)
                cs, _ = cv2.findContours(piece, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                poly = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 1.0, True).reshape(-1, 2)
                if len(poly) < 3 or cv2.contourArea(poly) < 16:
                    st["kept_small"] += 1; out_lines.append(line); continue
                out_lines.append(f"{c} " + " ".join(f"{x / 640:.5f} {y / 640:.5f}" for x, y in poly))
                st["replaced"] += 1; st["per_class"][NAMES[c]]["replaced"] += 1
                if len(examples) < 12 and 0.75 <= iou < 0.88 and k % 7 == 0:
                    examples.append((p, q, poly, NAMES[c], iou))
        (OUT / "train" / "labels" / (p.stem + ".txt")).write_text("\n".join(out_lines) + ("\n" if out_lines else ""))
        if k % 500 == 0:
            el = time.time() - t0
            print(f"{k}/{len(imgs)} images, {el / 60:.1f} min, ~{el / max(k, 1) * (len(imgs) - k) / 60:.0f} min left, "
                  f"replaced {st['replaced']}/{st['objects']}", flush=True)
    st["replaced_share"] = round(st["replaced"] / max(st["objects"], 1), 4)
    st["settings"] = {"iou_min": a.iou_min, "piece_min": a.piece_min, "sam": a.sam, "prompt": "box of the annotator polygon"}
    st["minutes"] = round((time.time() - t0) / 60, 1)
    json.dump(st, open(OUT / "refine_stats.json", "w"), indent=1); print(json.dumps(st, indent=1))
    tiles = []
    for p, q, poly, name, iou in examples:
        im = cv2.imread(str(p)); cv2.polylines(im, [q], True, (0, 255, 0), 2); cv2.polylines(im, [poly], True, (255, 0, 255), 2)
        x, y, w, h = cv2.boundingRect(q); m = 30
        crop = cv2.resize(im[max(0, y - m):min(640, y + h + m), max(0, x - m):min(640, x + w + m)], (260, 260))
        cv2.putText(crop, f"{name} IoU {iou:.2f}", (4, 18), 0, 0.5, (255, 255, 255), 2); tiles.append(crop)
    if tiles:
        while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
        grid = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])
        head = np.zeros((30, grid.shape[1], 3), np.uint8)
        cv2.putText(head, "green = annotator   magenta = SAM 2 (accepted: IoU >= 0.75, one clean piece)", (6, 21), 0, 0.55, (255, 255, 255), 1)
        cv2.imwrite(str(OUT / "refine_examples.jpg"), np.vstack([head, grid]))


if __name__ == "__main__":
    main()
