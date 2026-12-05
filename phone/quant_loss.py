#!/usr/bin/env python3
"""P5 'précision conservée après quantification': mask mAP of the .pt vs each .tflite on the clean test split.

  .venv/bin/python quant_loss.py best.pt models/final_fp32.tflite models/final_int8.tflite models/final_w8a32.tflite

Writes results/quant_loss.json and prints a table (mAP lost in points vs the .pt).
"""
import json, sys
from pathlib import Path
import yaml
from ultralytics import YOLO

HERE = Path(__file__).resolve().parent
# the dataset: the repo's data/litter_p1 (team layout), else the copy unzipped from the colleague's zip
DATA = next((p for p in [Path(__file__).resolve().parent.parent / "data" / "litter_p1",
                         Path.home() / "hackathon" / "data" / "colleague" / "litter_p1"] if (p / "data.yaml").exists()), None)
if DATA is None: sys.exit("litter_p1 not found: unzip litter_p1_clean_balanced.zip into data/ (data/litter_p1/data.yaml)")
cfg = HERE / "test.yaml"
names = yaml.safe_load(open(DATA / "data.yaml"))["names"]
yaml.safe_dump({"path": str(DATA), "train": "train/images", "val": "test/images", "test": "test/images", "names": names}, open(cfg, "w"))

rows = []
for m in sys.argv[1:]:
    r = YOLO(m, task="segment").val(data=str(cfg), split="test", imgsz=640, batch=1, device="cpu", plots=False, verbose=False)
    rows.append({"model": Path(m).name, "size_mb": round(Path(m).stat().st_size / 2**20, 2),
                 "mask_mAP50": round(r.seg.map50, 4), "mask_mAP50_95": round(r.seg.map, 4),
                 "box_mAP50_95": round(r.box.map, 4)})
ref = rows[0]
for r in rows:
    r["mask_mAP50_95_lost_pts"] = round((ref["mask_mAP50_95"] - r["mask_mAP50_95"]) * 100, 2)
(HERE / "results").mkdir(exist_ok=True)
json.dump(rows, open(HERE / "results" / "quant_loss.json", "w"), indent=1)
print("\n| model | MB | mask mAP50 | mask mAP50-95 | lost (pts) |\n|---|---|---|---|---|")
for r in rows:
    print(f"| {r['model']} | {r['size_mb']} | {r['mask_mAP50']} | {r['mask_mAP50_95']} | {r['mask_mAP50_95_lost_pts']} |")
