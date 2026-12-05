# Greenathon 1.0 — Coastal-FoundationSeg

Segmentation of beach litter in drone images (TUN-MED-MAR-UAV-LITTER, 7 classes), with a foundation model in the training pipeline and a final model small enough for a Raspberry Pi 3B+.

The challenge brief is in `cahier de charges/`. The plan and progress, part by part, are in `changes.md`.

## Parts

| Part | Status | Code | Write-up |
|---|---|---|---|
| P1 Data preparation | done | `p1/` | `reports/p1/P1_summary.md` |
| P2 Baseline (YOLO26n-seg, no foundation model) | notebook ready, running on Kaggle | `kaggle/p2_baseline.ipynb`, `kaggle/p2_run.py` | `reports/p2/P2_method.md` |
| P3 Foundation model (gated SAM 2 label refinement) | labels made, training to run | `p3/`, `kaggle/p3_sam.ipynb`, `kaggle/ablation_no_balancing.ipynb` | `reports/p3/P3_method.md` |
| P4 Test set, P5 Raspberry Pi, P6 agents, P7 report | to do | | |

## Layout

```
p1/              split, leakage gate, copy-paste balancing, checks
p3/              SAM 2 label refinement, ablation table
kaggle/          Kaggle notebooks (training and evaluation), how to run them
data/p1_split/   split lists and gate report (the images themselves are not in git)
data/litter_p3_sam_labels/   refinement stats and examples (labels not in git)
reports/         write-ups and figures per part
labeling/scripts SAM 2 segment helpers
```

## Data and weights
Datasets, archives and model weights are not in git (see `.gitignore`):
- the official dataset goes in `dataset-hackathon-official-yolo-26/`;
- `p1/*.py` rebuilds `data/litter_p1/` from it (see `reports/p1/P1_summary.md`);
- `p3/sam_refine.py` rebuilds the refined labels (see `p3/README.md`);
- training runs on Kaggle from the zips of those folders (see `kaggle/README.md`).
