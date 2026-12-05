# ===== CELL 2: data -> train YOLO26s-seg -> test -> save results =====
# Before running: Add Input = the TUN-MED-MAR-UAV-LITTER dataset, Accelerator = GPU T4 (x1 is enough), Internet = ON.
import os, re, json, random, shutil, glob, time
os.environ["YOLO_AUTOINSTALL"] = "False"          # Ultralytics must not pip-install anything mid-run
from pathlib import Path
import torch, yaml
from ultralytics import YOLO

EPOCHS   = int(os.environ.get("EPOCHS", 100))     # ~2-3 h on one T4
FRACTION = float(os.environ.get("FRACTION", 1.0)) # share of train images used (1.0 = all)
BATCH    = int(os.environ.get("BATCH", 16))
MODEL    = os.environ.get("MODEL", "yolo26s-seg.pt")  # try "yolo11s-seg.pt" too and keep the better one
IMGSZ    = 640                                     # dataset images are 640 px patches
ROOT     = Path(os.environ.get("DATA_ROOT", "/kaggle/input"))
WORK     = Path(os.environ.get("WORK", "/kaggle/working")); WORK.mkdir(parents=True, exist_ok=True)
TIME_H   = float(os.environ.get("TIME_H", 9))      # hard stop for training (Kaggle kills sessions at 12 h)
VAL_SHARE = 0.12

# --- 0. refuse to train on CPU: without a GPU this run takes days, not hours
if not torch.cuda.is_available() and os.environ.get("ALLOW_CPU") != "1":
    raise SystemExit("NO GPU. In the right panel: Session options -> Accelerator -> GPU T4 x2, then run again.")
print("Device:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU (ALLOW_CPU=1 test mode)")
EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# --- 1. find the split folders (<split>/images + <split>/labels) wherever the dataset is mounted
splits = {}
for img_dir in sorted(ROOT.rglob("images")):
    if img_dir.is_dir() and (img_dir.parent / "labels").is_dir():
        s = {"valid": "val", "validation": "val"}.get(img_dir.parent.name.lower(), img_dir.parent.name.lower())
        if s in ("train", "val", "test") and s not in splits:
            splits[s] = sorted(str(p) for p in img_dir.iterdir() if p.suffix.lower() in EXT)
assert "train" in splits, f"No train/images + train/labels found under {ROOT}"
ymls = list(ROOT.rglob("data.yaml"))
names = yaml.safe_load(open(ymls[0]))["names"] if ymls else ["Cardboard", "Fabrics", "Glass", "Metal", "Other", "Plastic", "Wood"]
names = ["Cardboard" if n == "Cardboar" else n for n in names]

# --- 2. no val folder in this dataset -> make one, grouped by source drone photo (tiles of one photo stay together)
def group(p):
    stem = re.sub(r"_(jpg|jpeg|png)\.rf\..*$", "", Path(p).stem)
    return re.sub(r"[_-](tile|patch)[_-]?\d+.*$", "", stem)
if "val" not in splits:
    groups = sorted({group(p) for p in splits["train"]}); random.Random(0).shuffle(groups)
    val_g = set(groups[: max(1, int(len(groups) * VAL_SHARE))])
    splits["val"] = [p for p in splits["train"] if group(p) in val_g]
    splits["train"] = [p for p in splits["train"] if group(p) not in val_g]
lists = WORK / "lists"; lists.mkdir(exist_ok=True)
for s, files in splits.items():
    (lists / f"{s}.txt").write_text("\n".join(files) + "\n")
data = {"path": str(WORK), "train": str(lists / "train.txt"), "val": str(lists / "val.txt"),
        "names": {i: n for i, n in enumerate(names)}}
if "test" in splits: data["test"] = str(lists / "test.txt")
yaml.safe_dump(data, open(WORK / "data.yaml", "w"), sort_keys=False)
print({s: len(f) for s, f in splits.items()}, names)

# --- 3. train
dev = 0 if torch.cuda.is_available() else "cpu"
model = YOLO(MODEL)
t0 = time.time()
def budget(tr):  # stop cleanly after TIME_H hours; best.pt so far is kept and still tested
    h = (time.time() - t0) / 3600
    print(f"[epoch {tr.epoch + 1}/{tr.epochs}] {h:.2f} h elapsed, ~{h / (tr.epoch + 1) * 60:.1f} min/epoch")
    if h > TIME_H:
        print(f"Time budget {TIME_H} h reached -> stopping"); tr.stop = True
model.add_callback("on_fit_epoch_end", budget)
model.train(data=str(WORK / "data.yaml"), epochs=EPOCHS, imgsz=IMGSZ, batch=BATCH, device=dev, fraction=FRACTION,
            project=str(WORK / "runs"), name="litter", exist_ok=True, patience=30, cos_lr=True, close_mosaic=10,
            copy_paste=0.3, seed=0, workers=4, cache=os.environ.get("CACHE", "ram") or False, plots=True)
run = WORK / "runs" / "litter"

# --- 4. evaluate the best weights on the untouched test split
best = YOLO(str(run / "weights" / "best.pt"))
split = "test" if "test" in splits else "val"
m = best.val(data=str(WORK / "data.yaml"), split=split, imgsz=IMGSZ, batch=BATCH, device=dev,
             project=str(WORK / "runs"), name=f"eval_{split}", exist_ok=True, plots=True)
res = {"model": MODEL, "epochs": EPOCHS, "split": split, "images": {s: len(f) for s, f in splits.items()},
       "box_mAP50": m.box.map50, "box_mAP50_95": m.box.map, "mask_mAP50": m.seg.map50, "mask_mAP50_95": m.seg.map,
       "mask_mAP50_95_per_class": {names[c]: float(m.seg.maps[c]) for c in range(len(names))}}
json.dump(res, open(run / "test_metrics.json", "w"), indent=1)
print(json.dumps(res, indent=1))

# --- 5. package: best.pt + all plots/metrics in one zip (download it from the Output tab)
shutil.copy(run / "weights" / "best.pt", WORK / f"litter_{Path(MODEL).stem}_best.pt")
shutil.copytree(WORK / "runs" / f"eval_{split}", run / f"eval_{split}", dirs_exist_ok=True)
shutil.make_archive(str(WORK / "litter_results"), "zip", run)
print("DONE ->", WORK / f"litter_{Path(MODEL).stem}_best.pt", "and", WORK / "litter_results.zip")
