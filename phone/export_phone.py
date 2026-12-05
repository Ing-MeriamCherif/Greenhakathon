#!/usr/bin/env python3
"""Export a YOLO-seg model to LiteRT (.tflite) for the Android phone, at 640x640: FP32, INT8, w8a32 (LiteRT has no FP16 export here; the phone GPU runs FP32 models in FP16 itself).

  .venv/bin/python export_phone.py yolo26n-seg.pt             # public weights (speed tests now)
  .venv/bin/python export_phone.py best.pt --tag final         # the team's trained model later

INT8 is calibrated on images from litter_p1/val (the colleague's clean split), never on test images.
Outputs go to models/<tag>_<fp32|int8|w8a32>.tflite. Run with the CPU-only venv phone/.venv
(the LiteRT converter needs torch 2.14.1; it must not touch the project's GPU venv).
"""
import argparse, shutil, sys
from pathlib import Path
import yaml
from ultralytics import YOLO

HERE = Path(__file__).resolve().parent
# the dataset: the repo's data/litter_p1 (team layout), else the copy unzipped from the colleague's zip
DATA = next((p for p in [Path(__file__).resolve().parent.parent / "data" / "litter_p1",
                         Path.home() / "hackathon" / "data" / "colleague" / "litter_p1"] if (p / "data.yaml").exists()), None)
if DATA is None: sys.exit("litter_p1 not found: unzip litter_p1_clean_balanced.zip into data/ (data/litter_p1/data.yaml)")

ap = argparse.ArgumentParser()
ap.add_argument("weights")
ap.add_argument("--tag", default=None, help="name prefix of the output files (default: weights stem)")
ap.add_argument("--only", nargs="+", default=["fp32", "int8", "w8a32"], choices=["fp32", "int8", "w8a16", "w8a32"])
ap.add_argument("--fraction", type=float, default=0.25, help="share of val images used for INT8 calibration")
a = ap.parse_args()

w = Path(a.weights).resolve()
tag = a.tag or w.stem
out = HERE / "models"; out.mkdir(exist_ok=True)

calib = HERE / "calib.yaml"   # val images only; train/test entries are required by the loader but unused
names = yaml.safe_load(open(DATA / "data.yaml"))["names"]
yaml.safe_dump({"path": str(DATA), "train": "val/images", "val": "val/images", "names": names}, open(calib, "w"))

QUANT = {"fp32": None, "int8": 8, "w8a16": "w8a16", "w8a32": "w8a32"}
for prec in a.only:
    work = HERE / "export_work" / f"{tag}_{prec}"; shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    src = work / w.name; shutil.copy(w, src)                      # each export in its own folder: no overwrite
    kw = {"format": "litert", "imgsz": 640, "batch": 1}
    if QUANT[prec] is not None: kw["quantize"] = QUANT[prec]
    if prec in ("int8", "w8a16"): kw.update(data=str(calib), fraction=a.fraction)
    print(f"\n=== {prec}: {kw}")
    f = Path(YOLO(str(src)).export(**kw))
    tfl = f if f.suffix == ".tflite" else next(f.rglob("*.tflite"))
    dst = out / f"{tag}_{prec}.tflite"; shutil.copy(tfl, dst)
    print(f"-> {dst}  ({dst.stat().st_size / 2**20:.2f} MB)")
print("\nDone:", *sorted(p.name for p in out.glob(f"{tag}_*.tflite")))
