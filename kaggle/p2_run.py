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
INIT_FROM = os.environ.get("INIT_FROM", "")   # fine-tuning: start each seed from <INIT_FROM>/yolo26n-seg_seed<N>/weights/best.pt
TRAIN_ARGS = os.environ.get("TRAIN_ARGS", "")  # extra Ultralytics train arguments, e.g. "warmup_bias_lr=0.0, warmup_epochs=1"
# (bonus, multi-architecture) MODELS = comma list of networks trained with the SAME data, settings and seeds, e.g.
#   "yolo11n-seg.pt,yolo12n-seg.yaml+yolo12n.pt". "cfg.yaml+weights.pt" builds the network from its config and loads the
#   matching public weights (used when no pretrained -seg checkpoint is published, e.g. YOLO12).
MODELS  = [m.strip() for m in os.environ.get("MODELS", MODEL).split(",") if m.strip()]
def stem(spec): return Path(spec.split("+")[0]).stem
def build(spec):  # python expression that creates the model for one spec
    cfg, _, w = spec.partition("+")
    return f"YOLO({cfg!r}).load({w!r})" if w else f"YOLO({cfg!r})"

# --- 1. find the dataset (litter_p1/data.yaml) wherever Kaggle mounted it
#     (skip working copies saved in an attached notebook output, e.g. data_p3_sam/: their images are dead symlinks
#      and their train labels may be the SAM 2 ones)
def _real_dataset(y):
    if not (y.parent / "test_official").is_dir() or y.parent.name.startswith("data_"): return False
    first = next((y.parent / "train" / "images").iterdir(), None) if (y.parent / "train" / "images").is_dir() else None
    return first is not None and first.is_file() and not first.is_symlink()
ymls = sorted((p for p in ROOT.rglob("data.yaml") if _real_dataset(p)), key=lambda p: len(p.parts))
assert ymls, f"litter_p1/data.yaml not found under {ROOT}: add the dataset made from litter_p1_clean_balanced.zip"
DATA = ymls[0].resolve(); D = DATA.parent; print("dataset:", DATA)

# --- 1b. (P3) LABELS = name of a folder holding refined train/labels (e.g. litter_p3_sam_labels): build a working copy
#         of the dataset = same images (symlinks) + those train labels; val/test labels stay the official ones
LABELS = os.environ.get("LABELS", "")
if LABELS:
    # Kaggle may drop the zip's top folder and rename it after the dataset, so do not rely on names: the labels input
    # is the only one holding train/labels WITHOUT train/images
    cand = sorted({p.parent.parent for p in ROOT.rglob("labels")
                   if p.is_dir() and p.parent.name == "train" and not (p.parent / "images").exists()})
    if not cand:
        print("Folders seen under", ROOT, "(7 levels):")
        for p in sorted(q for k in range(1, 8) for q in ROOT.glob("/".join(["*"] * k)) if q.is_dir()
                        and q.name not in ("images",))[:80]:
            print("  ", p)
    assert cand, (f"no labels-only dataset (train/labels without train/images) under {ROOT}: attach the dataset made "
                  f"from litter_p3_sam_labels.zip as a second input (Add Input), next to the P1 dataset")
    if len(cand) > 1: print("several labels datasets found, using the first:", cand)
    NEW = WORK / f"data_{TAG}"; shutil.rmtree(NEW, ignore_errors=True)
    for s in ["train", "val", "test", "test_official"]:
        (NEW / s / "images").mkdir(parents=True); (NEW / s / "labels").mkdir(parents=True)
        for img in (D / s / "images").iterdir():
            os.symlink(img, NEW / s / "images" / img.name)
        shutil.copytree(cand[0] / "train" / "labels" if s == "train" else D / s / "labels", NEW / s / "labels", dirs_exist_ok=True)
    shutil.copy(DATA, NEW / "data.yaml")
    n_lab = len(list((NEW / "train" / "labels").glob("*.txt")))
    assert n_lab == len(list((NEW / "train" / "images").iterdir())), "refined labels do not match the train images"
    print(f"P3 dataset: train labels from {cand[0]} ({n_lab} files), val/test labels unchanged")
    DATA = NEW / "data.yaml"; D = NEW
for s in ["train", "val", "test", "test_official"]:
    print(f"{s:14s} {len(list((D / s / 'images').iterdir())):5d} images")
assert len(list((D / "train" / "images").glob("cp_*"))) > 0, "train has no copy-paste images: wrong dataset version?"

# --- 1c. (ablation) NO_CP=1: train without the copy-paste balancing images (same val/test)
NO_CP = os.environ.get("NO_CP") == "1"
if NO_CP:
    import yaml as _y
    lst = WORK / f"train_nocp_{TAG}.txt"
    lst.write_text("\n".join(str(p) for p in sorted((D / "train" / "images").iterdir()) if not p.name.startswith("cp_")) + "\n")
    cfg = _y.safe_load(open(DATA)); cfg.update({"path": str(D), "train": str(lst)})
    DATA = WORK / f"data_nocp_{TAG}.yaml"; _y.safe_dump(cfg, open(DATA, "w"), sort_keys=False)
    print(f"ablation without balancing: {len(lst.read_text().splitlines())} train images (no copy-paste)")

# --- 2. versions, for reproducibility (P7)
import ultralytics
gpus = torch.cuda.device_count()
env = {"python": platform.python_version(), "torch": torch.__version__, "cuda": torch.version.cuda,
       "ultralytics": ultralytics.__version__, "gpus": [torch.cuda.get_device_name(i) for i in range(gpus)],
       "model": MODEL, "models": MODELS, "seeds": SEEDS, "epochs": EPOCHS, "imgsz": IMGSZ, "batch": BATCH, "patience": PATIENCE,
       "fraction": FRACTION, "data": str(DATA), "labels_override": LABELS or None, "no_copy_paste": NO_CP, "init_from": INIT_FROM or None, "train_args": TRAIN_ARGS or None,
       "other_settings": "Ultralytics defaults (no change)" + (f" except {TRAIN_ARGS}" if TRAIN_ARGS else "")}
json.dump(env, open(WORK / f"{TAG}_env.json", "w"), indent=1); print(json.dumps(env, indent=1))
if gpus == 0 and os.environ.get("ALLOW_CPU") != "1":
    raise SystemExit("NO GPU: Session options -> Accelerator -> GPU T4 x2, then run again.")

# --- 3. one training process per seed, as many at once as there are GPUs
# --- 2b. (fine-tuning) INIT_FROM: the trained weights of each seed, from an attached notebook output or dataset
INIT = {}
if INIT_FROM:
    found = [p for p in ROOT.rglob("best.pt") if INIT_FROM in p.parts or any(INIT_FROM in q for q in p.parts)]
    for seed in SEEDS:
        c = sorted((p for p in found if p.parent.parent.name == f"{Path(MODEL).stem}_seed{seed}"), key=lambda p: len(p.parts))
        if c: INIT[seed] = str(c[0])
    print("start weights:", json.dumps(INIT, indent=1))
    if len(INIT) != len(SEEDS):
        print("best.pt files seen under", ROOT, ":"); [print("  ", p) for p in sorted(ROOT.rglob("best.pt"))[:40]]
        raise SystemExit(f"INIT_FROM={INIT_FROM}: missing start weights for seeds {sorted(set(SEEDS) - set(INIT))}. "
                         f"Attach the {INIT_FROM} notebook output (Add Input -> Your Work -> Notebooks) or the weights zip.")
    env["init_weights"] = INIT; json.dump(env, open(WORK / f"{TAG}_env.json", "w"), indent=1)


def cmd(spec, seed, dev):
    name = f"{stem(spec)}_seed{seed}"
    extra = f", {TRAIN_ARGS}" if TRAIN_ARGS else ""
    start = f"YOLO({INIT[seed]!r})" if seed in INIT and spec == MODEL else build(spec)
    return name, [sys.executable, "-c", (
        "from ultralytics import YOLO;"
        f"{start}.train(data={str(DATA)!r}, epochs={EPOCHS}, imgsz={IMGSZ}, batch={BATCH}, seed={seed},"
        f" deterministic=True, patience={PATIENCE}, fraction={FRACTION}, device={dev!r}, workers=4,"
        f" project={str(WORK / TAG)!r}, name={name!r}, exist_ok=True, plots=True{extra})")]

queue = [(m, s) for m in MODELS for s in SEEDS]; running = {}; t0 = time.time()
slots = [0] if gpus <= 1 else list(range(gpus))
while queue or running:
    for dev in slots:
        if dev not in running and queue:
            spec, seed = queue.pop(0); name, c = cmd(spec, seed, dev if gpus else "cpu")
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


# ================================================================ evaluation
# Metrics: mask and box mAP50 / mAP50-95 (Ultralytics), per-class mask mAP50-95, mIoU (semantic, 7 litter classes),
# parameters and GFLOPs at 640. Writes <TAG>_summary.json / .csv and a zip of everything to download.
import numpy as np, cv2, torch, yaml
from ultralytics import YOLO

NAMES = list(yaml.safe_load(open(DATA))["names"].values())
CONF_MIOU = float(os.environ.get("CONF_MIOU", 0.25))
dev = 0 if torch.cuda.is_available() else "cpu"

# yaml whose "test" is the official test split (Ultralytics evaluates split="test")
off = WORK / "data_test_official.yaml"
yaml.safe_dump({"path": str(D), "train": "train/images", "val": "val/images", "test": "test_official/images",
                "names": dict(enumerate(NAMES))}, open(off, "w"), sort_keys=False)


def read_gt(img):
    lab = D / Path(img).parent.parent.name / "labels" / (Path(img).stem + ".txt")
    out = []
    if lab.exists():
        for l in lab.read_text().split("\n"):
            v = l.split()
            if len(v) >= 7: out.append((int(v[0]), np.array(v[1:], float).reshape(-1, 2)))
    return out


def miou(model, split):
    """Semantic IoU per litter class over all pixels of the split (background excluded from the mean)."""
    inter = np.zeros(7); union = np.zeros(7)
    imgs = sorted((D / split / "images").iterdir())
    for i in range(0, len(imgs), 32):
        for img, r in zip(imgs[i:i + 32], model.predict([str(p) for p in imgs[i:i + 32]], imgsz=640, conf=CONF_MIOU,
                                                         device=dev, verbose=False, retina_masks=True)):
            h, w = r.orig_shape; gt = np.zeros((h, w), np.uint8); pr = np.zeros((h, w), np.uint8)
            for c, pts in read_gt(img):
                cv2.fillPoly(gt, [np.round(pts * [w, h]).astype(np.int32)], c + 1)
            if r.masks is not None:
                order = np.argsort(r.boxes.conf.cpu().numpy())          # most confident painted last
                m = r.masks.data.cpu().numpy() > 0.5; cl = r.boxes.cls.cpu().numpy().astype(int)
                for k in order: pr[m[k]] = cl[k] + 1
            for c in range(7):
                g, p = gt == c + 1, pr == c + 1
                inter[c] += (g & p).sum(); union[c] += (g | p).sum()
    iou = np.where(union > 0, inter / np.maximum(union, 1), np.nan)
    return float(np.nanmean(iou)), {NAMES[c]: round(float(iou[c]), 4) for c in range(7)}


runs = sorted(glob.glob(str(WORK / TAG / "*" / "weights" / "best.pt")))
assert runs, "no trained run found: run cell 2 first"
rows = []
for w in runs:
    name = Path(w).parent.parent.name; model = YOLO(w); row = {"run": name}
    info = model.info(imgsz=640, verbose=True)           # returns (layers, params, gradients, GFLOPs) only when verbose
    row["params_M"] = round(info[1] / 1e6, 3); row["GFLOPs_640"] = round(float(info[3]), 2)
    row["model_MB"] = round(os.path.getsize(w) / 2**20, 2)
    rc = Path(w).parent.parent / "results.csv"          # training cost, for the multi-architecture comparison
    if rc.exists():
        import csv
        ep = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(open(rc))]
        if ep and "time" in ep[-1]: row["train_hours"] = round(float(ep[-1]["time"]) / 3600, 3)
        row["epochs_run"] = len(ep)
        key = "metrics/mAP50-95(M)"
        if ep and key in ep[0]: row["best_epoch"] = 1 + max(range(len(ep)), key=lambda i: float(ep[i][key] or 0))
    for split, data, s in [("val", DATA, "val"), ("test", DATA, "test"), ("test_official", off, "test")]:
        m = model.val(data=str(data), split=s, imgsz=640, batch=32, device=dev, plots=True, verbose=False,
                      project=str(WORK / TAG / name), name=f"eval_{split}", exist_ok=True)
        row[f"{split}_mask_mAP50"] = round(float(m.seg.map50), 4); row[f"{split}_mask_mAP50_95"] = round(float(m.seg.map), 4)
        row[f"{split}_box_mAP50"] = round(float(m.box.map50), 4); row[f"{split}_box_mAP50_95"] = round(float(m.box.map), 4)
        row[f"{split}_mask_mAP50_95_per_class"] = {NAMES[c]: round(float(m.seg.maps[c]), 4) for c in range(7)}
    for split in ["test", "test_official"]:
        row[f"{split}_mIoU"], row[f"{split}_IoU_per_class"] = miou(model, split)
    rows.append(row); print(json.dumps(row, indent=1))

# mean +- std over seeds for every number (per network when several are compared)
keys = [k for k in rows[0] if all(isinstance(r.get(k), (int, float)) for r in rows)]
def mean_std(rs):
    return {k: {"mean": round(float(np.mean([r[k] for r in rs])), 4),
                "std": round(float(np.std([r[k] for r in rs], ddof=1)) if len(rs) > 1 else 0.0, 4)} for k in keys}
for r in rows: r["model"] = r["run"].rsplit("_seed", 1)[0]
per_model = {m: mean_std([r for r in rows if r["model"] == m]) for m in dict.fromkeys(r["model"] for r in rows)}
agg = mean_std(rows) if len(per_model) == 1 else None
summary = {"tag": TAG, "runs": rows, "mean_std": agg, "per_model": per_model, "n_seeds": len(SEEDS), "conf_for_mIoU": CONF_MIOU,
           "env": json.load(open(WORK / f"{TAG}_env.json")) if (WORK / f"{TAG}_env.json").exists() else None}
json.dump(summary, open(WORK / f"{TAG}_summary.json", "w"), indent=1)
with open(WORK / f"{TAG}_summary.csv", "w") as f:
    f.write("run," + ",".join(keys) + "\n")
    for r in rows: f.write(r["run"] + "," + ",".join(str(r[k]) for k in keys) + "\n")
    for m, a in per_model.items():
        lab = "" if len(per_model) == 1 else f" {m}"
        f.write(f"mean{lab}," + ",".join(str(a[k]["mean"]) for k in keys) + "\n")
        f.write(f"std{lab}," + ",".join(str(a[k]["std"]) for k in keys) + "\n")
for m, a in per_model.items():
    print(f"\n=== {m}: mean +- std over {len(SEEDS)} seed(s) ===")
    for k in ["val_mask_mAP50_95", "test_mask_mAP50", "test_mask_mAP50_95", "test_mIoU", "test_official_mask_mAP50_95",
              "params_M", "GFLOPs_640", "train_hours"]:
        if k in a: print(f"{k:30s} {a[k]['mean']:.4f} +- {a[k]['std']:.4f}")

# one zip to download: weights, logs, metrics, plots (no images)
out = WORK / f"{TAG}_results"; shutil.rmtree(out, ignore_errors=True); out.mkdir()
for p in [WORK / f"{TAG}_summary.json", WORK / f"{TAG}_summary.csv", WORK / f"{TAG}_env.json", *WORK.glob(f"{TAG}_*.log")]:
    if p.exists(): shutil.copy(p, out)
shutil.copytree(WORK / TAG, out / "runs", ignore=shutil.ignore_patterns("last.pt", "*.cache"))
shutil.make_archive(str(out), "zip", out); print("download:", f"{out}.zip")
