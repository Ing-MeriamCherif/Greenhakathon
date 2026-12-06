# Greenathon 1.0 — Coastal-FoundationSeg

Segmentation of beach litter in drone images (TUN-MED-MAR-UAV-LITTER, 7 classes), with a foundation model (SAM 2) in the training pipeline and a final model small enough to run on a phone or a Raspberry Pi.

The challenge brief is in `cahier de charges/`. The plan and progress, part by part, are in `changes.md`; every result and what it tells us is in **`results.md`**.

## Parts

| Part | Status | Code | Results |
|---|---|---|---|
| P1 Data preparation | done | `p1/` | `reports/p1/P1_summary.md`, `results.md` |
| P2 Baseline (YOLO26n-seg, no foundation model) | done: clean test mask mAP50-95 0.552 ± 0.007 | `kaggle/p2_baseline.ipynb`, `kaggle/p2_run.py` | `p2/`, `results.md` |
| Ablation without balancing | done: 0.537 (balancing +2.2) | `kaggle/ablation_no_balancing.ipynb` | `p3/ablation-results/`, `results.md` |
| P3 Foundation model: SAM 2 pre-training → fine-tune | done: 0.554 ± 0.012, mIoU 0.621; +1.4 over the same-budget control | `p3/`, `kaggle/p3_sam.ipynb`, `kaggle/p3_finetune.ipynb`, `kaggle/p2_finetune_control.ipynb` | `p3/results*/`, `p2/results_ft_control/`, `results.md` |
| P4 Test-set predictions (COCO JSON) | to do | | |
| P5 On the board (Android phone; Pi 3B+ first) | inference pipeline done, measurements to do | `p5/` | `p5/README.md` |
| P6 Agents, P7 report and pitch | to do | `reports/slides/` (pitch template) | |

## Layout

```
p1/              split, leakage gate, copy-paste balancing, checks
p3/              SAM 2 label refinement, ablation table, P3 result summaries
p2/              P2 baseline and control result summaries and training curves
p5/              export, numpy-only inference, board benchmark, live camera
kaggle/          Kaggle notebooks (training and evaluation), how to run them
results.md       every result and what it tells us
reports/slides/  pitch slide template (CoastEye theme)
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

## Quick start for a teammate
```
git clone <this repo> && cd <repo>
python -m venv .venv && .venv/bin/pip install ultralytics==8.4.227 onnx onnxslim onnxruntime
# board side only needs: numpy opencv-python ncnn (or onnxruntime) psutil
```
- Weights are not in git: the final model is **P3 final, seed 0** (`p3_sam_ft/yolo26n-seg_seed0/weights/best.pt` in the Kaggle output of `p3_finetune.ipynb`).
- Export it with `p5/export.py`, then run `p5/litter_infer.py` on the board (see `p5/README.md`).
