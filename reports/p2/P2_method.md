# P2 — Baseline (YOLO26n-seg, no foundation model)

## 1. Choice of network
- **YOLO26n-seg**, family 2 of the 8 allowed families, trained without any foundation model.
- **Why the nano size:** the final model must run on a Raspberry Pi 3B+ (1 GB of RAM). The baseline is the same network as the final model, so the P3 gain is measured on the model that is actually deployed.
- **Why family 2:** YOLO26 is NMS-free, which removes a post-processing step that is costly on an embedded CPU.
- **Size:** 3.09 M parameters, 10.4 GFLOPs at 640 × 640.

## 2. Settings
The rules ask for a baseline "sans modification", so every Ultralytics default is kept. Only these are set:

| Setting | Value | Why |
|---|---|---|
| Image size | 640 | the tile size; the jury measures at 640 × 640 |
| Epochs | 40 | same for P2, P3 and the ablation |
| Batch | 32 | fits one T4 |
| Seeds | 0, 1, 2 | mean ± std over 3 runs |
| Patience | 20 | stops a seed after 20 epochs without gain |
| Deterministic | on | same seed, same result |

Data: the leakage-free, copy-paste balanced dataset from P1 (7,086 train, 814 val, 803 test images).

## 3. Evaluation
Each seed is evaluated on three sets:
- **val**: model selection only;
- **clean test** (803 images): the main number;
- **official test** (1,440 images): reported for the submission format, but it shares source photos with the official train set.

Metrics:
- mask and box mAP50 and mAP50-95, mask mAP50-95 per class (Ultralytics);
- semantic mIoU over the 7 litter classes, background excluded, at confidence 0.25;
- parameters, GFLOPs at 640, size of `best.pt`.

Every number is given as mean ± std over the 3 seeds.

## 4. Results
To fill from `results/p2/p2_baseline_summary.json` once the Kaggle run finishes.

| Metric (clean test) | Mean ± std |
|---|---|
| Mask mAP50 | |
| Mask mAP50-95 | |
| Box mAP50-95 | |
| mIoU (7 classes) | |

## 5. Reproduce
`kaggle/p2_baseline.ipynb` on Kaggle (see `kaggle/README.md`). Versions are logged in `p2_baseline_env.json`.
