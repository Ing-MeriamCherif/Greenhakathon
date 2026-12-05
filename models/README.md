# CoastEye models

| Model | What it does | Where it trains | Result (held-out) |
|---|---|---|---|
| **Litter (YOLO26s-seg)** (`weights/litter_yolo26s-seg.pt`) | outlines + class of every piece of litter (7 classes) | Kaggle T4, 100 epochs, 1.8 h: `../kaggle/coasteye_litter_yolo26.ipynb` | mask mAP50 **0.834**, box mAP50 0.815 (179 test tiles). At conf 0.55: precision **0.89**, recall **0.86**, right class 0.98 |
| **Coast segmentation** (`coast_seg.py`) | drone image → sand / rock / dead Posidonia / other, per pixel | laptop, ~5 min | mIoU **0.88**, pixel acc 0.95, dead Posidonia IoU **0.83** (30 val images) |
| **Satellite meadow** (`meadow_seg.py`) | Sentinel-2 → living meadow / bare seabed / deep water / land | laptop, ~12 min | mIoU **0.71**, meadow IoU **0.69** (18 chips from scenes never seen) |
| **PosidoniaGuard** (`posidonia_guard.py`) | coast map + litter → MACHINE / HUMAN / PROTECT / RECOVER per cell, GeoJSON, pick list | rules, no training | demo: `../reports/guard_demo/` |

Weights and metrics: `weights/` (`coast_head.pt`, `litter_yolo26s-seg.pt`, `meadow_unet.pt`, `*_metrics.json`, `*_train.log`).

`pipeline.py` chains the three drone steps (coast map → litter → Guard) for one frame. `export_web.py` and the Raspberry Pi
server (`../edge/coasteye_edge.py`) both use it.

### Faster settings for the Pi (no retraining, measured on held-out data)

| Coast input (`coast_size`) | mIoU | Laptop CPU, ms | | YOLO input (`imgsz`) | F1 at conf 0.55 | Laptop CPU, ms |
|---|---|---|---|---|---|---|
| 644 (trained) | 0.883 | 598 | | 640 | 0.88 (P 0.89 / R 0.86) | 184 |
| 448 | 0.859 | 212 | | 480 | 0.88 (P 0.91 / R 0.85) | 115 |
| 364 | 0.827 | 133 | | 416 | 0.88 (P 0.92 / R 0.84) | 86 |
| 308 | 0.808 | 93 | | 320 | 0.88 (P 0.97 / R 0.80) | — |

YOLO exported to NCNN (`../edge/export/`) gives identical precision and recall.

## Run
```
../.venv/bin/python coast_seg.py train ../labeling 60
../.venv/bin/python meadow_seg.py train ../labeling 150
# guard with the dataset's litter polygons (demo):
../.venv/bin/python posidonia_guard.py ../reports/guard_demo ../labeling/drone/images/182_random_sand.jpg
# guard with the Kaggle YOLO weights (real pipeline):
../.venv/bin/python posidonia_guard.py ../reports/guard_yolo <images...> --yolo weights/litter_yolo26s-seg.pt
# refresh the website's drone frames (30 test tiles unseen by both models) with real predictions:
../.venv/bin/python export_web.py ../web/public/data --drone-only
# options: --gsd 0.0016 (m/px)  --cell 0.25 (m)  --origin lon,lat (GPS of top-left)  --obstruction x0,y0,x1,y1 (RECOVER zone)
```

## Honest limits (say them to the jury before they ask)
- The site and the live demo use the YOLO **test** tiles: YOLO never trained on them, and the coast model trained only on frames from YOLO's train/val split. The 30 coast "held-out" frames are not used for litter, because YOLO trained on them.
- Litter classes "Fabrics" (mAP50-95 0.46) and "Other" (0.35) are weak; glass, metal, cardboard and plastic are strong (0.79–0.89).
- Validation labels are machine-made (SAM2 + DINOv2 + hand cells), not expert ground truth, so scores are optimistic.
- The drone data has **no water and no living Posidonia**, so the coast model never predicts those two classes. Living meadow comes from the satellite model only.
- Satellite: bare seabed is weak (IoU 0.25; it gets confused with meadow and deep water). "Meadow" = dark vegetated seabed in 0–15 m, which may include Cymodocea or algae.
- The dataset patches have no GPS, so the GeoJSON is in local metres unless `--origin` is given. The scale (`--gsd`) is an estimate for 3–7 m flights.
- Guard thresholds (`LIVE_MIN`, `DEAD_MIN`, `DENSITY_T`, `RING_M`) are hand-set, not learned. Check ~50 cells by hand for the "agreement with a human" number.
