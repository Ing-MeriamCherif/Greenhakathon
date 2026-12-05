# ===== CELL 2 (P2 baseline): train YOLO26-seg (defaults, 3 seeds), then evaluate, mean +- std, zip =====
# Before running: Add Input = your Kaggle dataset made from litter_p1_clean_balanced.zip,
#                 Accelerator = GPU T4 x2 (two seeds train at the same time, one per GPU), Internet = ON.
# Baseline rule (cahier des charges, P2): a network from the 8 families, trained WITHOUT any foundation model and
# "sans modification" -> Ultralytics defaults; we only set epochs, image size, batch and seed.
import os, sys, json, time, glob, shutil, subprocess, platform
from pathlib import Path
import torch

MODEL   = os.environ.get("MODEL", "yolo26n-seg.pt")        # n = the model for the Raspberry Pi; s = comparison
SEEDS   = [int(s) for s in os.environ.get("SEEDS", "0,1,2").split(",")]   # 3 seeds -> mean +- std
EPOCHS  = int(os.environ.get("EPOCHS", 40))
IMGSZ   = 640                                                # tiles are 640 px; the jury measures at 640x640
BATCH   = int(os.environ.get("BATCH", 32))
PATIENCE = int(os.environ.get("PATIENCE", 20))
FRACTION = float(os.environ.get("FRACTION", 1.0))           # <1 only for a quick smoke test
WORK    = Path(os.environ.get("WORK", "/kaggle/working")); WORK.mkdir(parents=True, exist_ok=True)
ROOT    = Path(os.environ.get("DATA_ROOT", "/kaggle/input"))
TAG     = os.environ.get("TAG", "p2_baseline")

# --- 1. find the dataset (litter_p1/data.yaml) wherever Kaggle mounted it
ymls = [p for p in ROOT.rglob("data.yaml") if (p.parent / "test_official").is_dir()]
assert ymls, f"litter_p1/data.yaml not found under {ROOT}: add the dataset made from litter_p1_clean_balanced.zip"
DATA = ymls[0].resolve(); D = DATA.parent

for s in ["train", "val", "test", "test_official"]:
    print(f"{s:14s} {len(list((D / s / 'images').iterdir())):5d} images")
assert len(list((D / "train" / "images").glob("cp_*"))) > 0, "train has no copy-paste images: wrong dataset version?"

# --- 2. versions, for reproducibility (P7)
import ultralytics
gpus = torch.cuda.device_count()
env = {"python": platform.python_version(), "torch": torch.__version__, "cuda": torch.version.cuda,
       "ultralytics": ultralytics.__version__, "gpus": [torch.cuda.get_device_name(i) for i in range(gpus)],
       "model": MODEL, "seeds": SEEDS, "epochs": EPOCHS, "imgsz": IMGSZ, "batch": BATCH, "patience": PATIENCE,
       "fraction": FRACTION, "data": str(DATA), "labels_override": LABELS or None, "no_copy_paste": NO_CP, "other_settings": "Ultralytics defaults (no change)"}
json.dump(env, open(WORK / f"{TAG}_env.json", "w"), indent=1); print(json.dumps(env, indent=1))
if gpus == 0 and os.environ.get("ALLOW_CPU") != "1":
    raise SystemExit("NO GPU: Session options -> Accelerator -> GPU T4 x2, then run again.")

# --- 3. one training process per seed, as many at once as there are GPUs
def cmd(seed, dev):
    name = f"{Path(MODEL).stem}_seed{seed}"
    return name, [sys.executable, "-c", (
        "from ultralytics import YOLO;"
        f"YOLO({MODEL!r}).train(data={str(DATA)!r}, epochs={EPOCHS}, imgsz={IMGSZ}, batch={BATCH}, seed={seed},"
        f" deterministic=True, patience={PATIENCE}, fraction={FRACTION}, device={dev!r}, workers=4,"
        f" project={str(WORK / TAG)!r}, name={name!r}, exist_ok=True, plots=True)")]

queue = list(SEEDS); running = {}; t0 = time.time()
slots = [0] if gpus <= 1 else list(range(gpus))
while queue or running:
    for dev in slots:
        if dev not in running and queue:
            seed = queue.pop(0); name, c = cmd(seed, dev if gpus else "cpu")
            log = open(WORK / f"{TAG}_{name}.log", "w")
            running[dev] = (name, subprocess.Popen(c, stdout=log, stderr=subprocess.STDOUT), log)
            print(f"[{(time.time() - t0) / 60:5.1f} min] started {name} on device {dev}")
    time.sleep(30)
    for dev, (name, p, log) in list(running.items()):
        if p.poll() is not None:
            log.close(); del running[dev]
            print(f"[{(time.time() - t0) / 60:5.1f} min] finished {name} (exit {p.returncode})")
            if p.returncode: print(open(WORK / f"{TAG}_{name}.log").read()[-3000:])
    # progress: last epoch line of each running log
    for dev, (name, p, log) in running.items():
        lines = [l for l in open(WORK / f"{TAG}_{name}.log", errors="ignore").read().replace("\r", "\n").split("\n")
                 if f"/{EPOCHS}" in l]
        if lines: print(f"   {name}: {lines[-1].strip()[:110]}")
print(f"all seeds done in {(time.time() - t0) / 3600:.2f} h")

