# Kaggle notebooks

All training runs on Kaggle (2 × T4). Every notebook has the same two cells:

- **Cell 1** (`cell1.py`): installs Ultralytics 8.4.227 without upgrading torch, numpy or OpenCV.
- **Cell 2** (`p2_run.py`): trains, evaluates and zips the results. Its behaviour is set by environment variables at the top of the cell.

## P2 baseline: `p2_baseline.ipynb`

**Inputs and settings**
- *Add Input*: the Kaggle dataset made from `data/litter_p1_clean_balanced.zip` (folder `litter_p1/` with `data.yaml`).
- *Accelerator*: **GPU T4 x2**. Two seeds train at the same time, one per GPU.
- *Internet*: **On** (Ultralytics downloads `yolo26n-seg.pt`).
- Start it with **Save Version → Save & Run All**, so the run survives a closed browser.

**What it does**
- YOLO26n-seg, Ultralytics defaults; only epochs (40), image size (640), batch (32) and seed are set.
- Seeds 0, 1, 2. Seeds 0 and 1 run first, one per GPU; seed 2 starts when a GPU is free.
- Evaluation of each seed on val, the clean test and the official test.

**Timing (first run, Dec 5)**
- About 18 min of setup before the first epoch (model check, label scan of 7,086 images).
- About 8 min per epoch per seed while two seeds share the 4 CPU cores.
- About 9–9.5 h in total, under Kaggle's 12 h limit.

**Reading the output**
- Nothing is printed during setup and the first epoch.
- Then, every 30 s, one line per running seed, e.g. `yolo26n-seg_seed0: 1/40 ... 13%`.
- A crashed seed prints `finished ... (exit N)` and the end of its log.

**Outputs** (in `/kaggle/working`)
- `p2_baseline_results.zip`: weights (`best.pt`), logs, `p2_baseline_summary.json` / `.csv`, Ultralytics plots.
- Put it in `results/p2/` locally.

**Environment variables** (set before cell 2 runs)

| Variable | Default | Use |
|---|---|---|
| `MODEL` | `yolo26n-seg.pt` | another network, e.g. `yolo11n-seg.pt` for a second family |
| `SEEDS` | `0,1,2` | seeds to train |
| `EPOCHS` | `40` | must be the same for every compared run |
| `FRACTION` | `1.0` | below 1 only for a quick smoke test |
| `TAG` | `p2_baseline` | prefix of every output file |
| `CONF_MIOU` | `0.25` | confidence threshold for the mIoU |
