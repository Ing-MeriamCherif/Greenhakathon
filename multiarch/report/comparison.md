# Multi-architecture comparison (bonus)

Same conditions for every network: P1 balanced, leakage-free dataset; Ultralytics defaults; 40 epochs; 640 px; batch 32; patience 20; seed 0; Kaggle 2 × T4; the same evaluation code (`kaggle/p2_run.py`). Main metric: mask mAP50-95 on the clean test (803 tiles never seen in training).

| Network | Family | Params (M) | GFLOPs @640 | Weights (MB) | Val mask mAP50-95 | **Clean test mask mAP50-95** | Clean test mask mAP50 | Clean test mIoU | Official test mAP50-95 (leaky) | Train time (h) | Best epoch | Phone p50 (ms, fp32 gpu) | Phone FPS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yolo11n-seg | 1 · CNN / light YOLO | 2.86 | 9.9 | 5.8 | 0.593 | 0.546 | 0.703 | 0.626 | 0.724 | 1.60 | 37 |  |  |
| **yolo26n-seg** | 2 · YOLO new generation (NMS-free) | 3.09 | 10.4 | 6.3 | 0.609 | **0.559** | 0.716 | 0.580 | 0.720 |  |  | 124.4 | 8.13 |
| yolo12n-seg | 3 · YOLO with attention (Area Attention) | 2.84 | 10.8 | 5.8 | 0.580 | 0.519 | 0.678 | 0.573 | 0.714 | 1.79 | 36 |  |  |

Seed 0 for every network, so the rows are compared on the same seed. For reference, the P2 seed spread is about 0.007 mAP50-95, so differences under about 0.015 are within the noise.

**Networks with several seeds (mean ± std, clean test mask mAP50-95):** yolo26n-seg: 0.552 ± 0.007 (3 seeds)

## Per class (clean test, mask mAP50-95, seed 0)

| Network | Cardboard | Fabrics | Glass | Metal | Other | Plastic | Wood |
|---|---|---|---|---|---|---|---|
| yolo11n-seg | 0.382 | 0.502 | 0.848 | 0.706 | 0.239 | 0.653 | 0.495 |
| yolo26n-seg | 0.478 | 0.473 | 0.833 | 0.695 | 0.290 | 0.651 | 0.496 |
| yolo12n-seg | 0.421 | 0.447 | 0.848 | 0.628 | 0.222 | 0.608 | 0.456 |

## Notes

- YOLO12: Ultralytics publishes no COCO-segmentation checkpoint for YOLO12, so `yolo12n-seg.yaml` is built and the public COCO detection weights `yolo12n.pt` are loaded (691 of 753 tensors; the mask head starts from scratch). YOLO11n-seg and YOLO26n-seg start from COCO-segmentation weights. This favours them slightly, and is stated as a limit.
- Families 5–8 (RT-DETRv2, D-FINE, DEIM, RF-DETR) have no segmentation head in Ultralytics; adding one and training it in the same conditions did not fit in the challenge time.
- Train time comes from Ultralytics' `results.csv` and includes validation after each epoch; both networks shared the notebook's CPU cores, so it compares them with each other, not with the P2 run.
