| Experiment | What changes | Seeds | Clean test mask mAP50-95 | mAP50 | mIoU | Official test mAP50-95 |
|---|---|---|---|---|---|---|
| No balancing (ablation) | train without the copy-paste tiles | 1 | 0.537 (1 seed) | 0.688 (1 seed) | 0.643 (1 seed) | 0.723 (1 seed) |
| P2 baseline | + copy-paste balancing | 3 | 0.552 ± 0.007 | 0.702 ± 0.012 | 0.591 ± 0.011 | 0.721 ± 0.002 |
| Control: P2 + 20 epochs | + 20 epochs, no SAM 2 | 3 | 0.540 ± 0.009 | 0.691 ± 0.012 | 0.588 ± 0.017 | 0.730 ± 0.006 |
| P3: SAM 2 labels only | train masks refined by SAM 2 | 3 | 0.526 ± 0.006 | 0.709 ± 0.006 | 0.595 ± 0.020 | 0.665 ± 0.005 |
| P3 final: SAM 2 + fine-tune | SAM 2 pre-training + 20 epochs on annotator masks | 3 | 0.554 ± 0.012 | 0.710 ± 0.015 | 0.621 ± 0.011 | 0.722 ± 0.004 |
