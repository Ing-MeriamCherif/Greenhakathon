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

## P3 SAM 2 labels: `p3_sam.ipynb`

Same cell 2 and settings as P2; the top of the cell sets `LABELS=litter_p3_sam_labels` and `TAG=p3_sam`.

**Inputs (2)**
- the P1 dataset (as for P2);
- a second Kaggle dataset made from `data/litter_p3_sam_labels.zip` (5.6 MB, the refined train labels).

**Check at the start of the output**
- `P3 dataset: train labels from ... (7086 files), val/test labels unchanged`: the refined labels are in use.
- `folder litter_p3_sam_labels/train/labels not found`: the labels dataset is not attached.

The notebook builds a working copy of the dataset in `/kaggle/working/data_p3_sam` (images as links, train labels from the refined set, val/test labels unchanged). Timing and outputs are as for P2, with the prefix `p3_sam_`.

## Ablation without balancing: `ablation_no_balancing.ipynb`

Same cell 2 and settings as P2, with `NO_CP=1`, `TAG=abl_no_balancing` and 1 seed.
- Input: the P1 dataset only.
- Train uses the 5,894 original images: the 1,192 copy-paste images (`cp_*`) are left out through a train list; val and test are unchanged.
- Output check: `ablation without balancing: 5894 train images (no copy-paste)`.
- With one seed on 4 CPU cores, expect about 4–5 min per epoch.

## P3 final: `p3_finetune.ipynb` and its control `p2_finetune_control.ipynb`

Stage 2 of P3: each P3 seed is fine-tuned for 20 epochs on the **original annotator masks**. The control gives the P2 seeds the same 20 epochs without SAM 2, so the gain due to SAM 2 is separated from the gain due to the extra epochs.

| Notebook | Settings at the top of cell 2 | Inputs |
|---|---|---|
| `p3_finetune.ipynb` | `TAG=p3_sam_ft`, `INIT_FROM=p3_sam`, `EPOCHS=20` | P1 dataset + **the P3 notebook's output** (Add Input → Your Work → Notebooks) |
| `p2_finetune_control.ipynb` | `TAG=p2_ft_control`, `INIT_FROM=p2_baseline`, `EPOCHS=20` | P1 dataset + the P2 notebook's output, or a dataset made from `data/p2_init_weights.zip` |

- Both use `TRAIN_ARGS="warmup_epochs=1, warmup_bias_lr=0.0"`; everything else is the Ultralytics default (mosaic off for the last 10 epochs).
- Check at the start: `start weights:` lists one `best.pt` per seed. If one is missing, the notebook stops and lists every `best.pt` it can see.
- Timing (Dec 6): about 2 h each on 2 × T4, both run at the same time.

**New environment variables**

| Variable | Default | Use |
|---|---|---|
| `INIT_FROM` | empty | start each seed from `<INIT_FROM>/yolo26n-seg_seed<N>/weights/best.pt` found under `/kaggle/input` |
| `TRAIN_ARGS` | empty | extra Ultralytics train arguments, e.g. `warmup_epochs=1, warmup_bias_lr=0.0` |

The dataset finder skips the working copies (`data_*`) that an attached notebook output contains, so the P1 dataset is always the one used.

## Bonus, multi-architecture comparison: `multiarch_compare.ipynb`

Several of the 8 families, trained **in the same conditions as the P2 baseline**: same P1 dataset, 40 epochs, 640 px, batch 32, patience 20, Ultralytics defaults, seed 0, same evaluation.

| Family | Network | Start weights |
|---|---|---|
| 1 | YOLO11n-seg | public COCO-seg `yolo11n-seg.pt` |
| 2 | YOLO26n-seg | already trained in P2 (seed 0 and 3 seeds), not retrained |
| 3 | YOLOv12n-seg | `yolo12n-seg.yaml` + public COCO detection `yolo12n.pt` (no -seg checkpoint is published) |

**Inputs and settings:** the P1 dataset only; **GPU T4 x2** (one network per GPU, both at once); **Internet On**; start with **Save Version → Save & Run All**.

The top of cell 2 sets `TAG=multiarch`, `MODELS=yolo11n-seg.pt,yolo12n-seg.yaml+yolo12n.pt`, `SEEDS=0`. Any network can be added to `MODELS` (comma list); `cfg.yaml+weights.pt` builds from a config and loads public weights.

**Output:** `multiarch_results.zip` → unzip into `multiarch/results/`, then:
```
python multiarch/compare_arch.py p2/results/p2_baseline_results/p2_baseline_summary.json \
       multiarch/results/multiarch_results/multiarch_summary.json
```
→ `reports/multiarch/comparison.md` (+ `comparison.png`). Add the phone latency of each network with `phone/export_phone.py <best.pt> --only fp32` then `phone/phone_bench.py ... --gpu`; the table picks up `phone/results/<model>_fp32_gpu.json`.
