# Results log — Coastal-FoundationSeg

One section per part (P) or experiment: what was run and what it gave us. Newest numbers are added as they come in.
Main metric: **mask mAP50-95 on our clean test** (803 tiles that share no source photo with training). The official test (1,440 tiles) leaks into train, so it is shown but not used to decide.

---

## Summary table (clean test, mask mAP)

| Experiment | Seeds | mAP50-95 | mAP50 | Gain vs previous row |
|---|---|---|---|---|
| Ablation: no balancing | 1 (seed 0) | 0.537 | 0.688 | — |
| P2 baseline: + copy-paste balancing | 3 | **0.552 ± 0.007** (seed 0: 0.560) | 0.702 ± 0.012 | **+2.2 pts** (seed 0 vs seed 0) |
| P3: + SAM 2 refined labels | 3 | 0.526 ± 0.006 | 0.709 ± 0.006 | −2.5 pts mAP50-95 · +0.8 pts mAP50 |

---

## P1 — Dataset (Dec 5)
- **Leakage found:** in the official split, 1,423 of the 1,440 test tiles share a photo or frame with train.
- **Clean split** (grouped by source photo, with a gap between neighbouring frames): train 5,894 / val 814 / test 803. 588 tiles (7.3%) dropped by the gap.
- **Leakage gate:** 0 shared sources, 0 neighbours, 0 near-duplicates → **PASS**.
- **Balancing:** max/min class ratio **9.5 → 3.0**, with 1,192 copy-paste tiles added to train only. Every class has ≥ 2,140 objects.
- **Label check:** 0 broken polygons, 6 tiny ones, 55 double labels (about 0.2%, kept).

## P2 — Baseline YOLO26n-seg (Dec 5)
**Setup:** Ultralytics defaults, 40 epochs, 640 px, batch 32, seeds 0/1/2, on Kaggle 2×T4. Model: 3.09 M parameters, 10.4 GFLOPs, 6.3 MB.
Files: `p2/results/`

| Mask mAP | val | clean test | official test (leaky) |
|---|---|---|---|
| mAP50 | 0.748 ± 0.008 | **0.702 ± 0.012** | 0.893 ± 0.002 |
| mAP50-95 | 0.604 ± 0.005 | **0.552 ± 0.007** | 0.721 ± 0.002 |

- **Test mIoU** at conf 0.25: 0.591 ± 0.011.
- **Per class** (clean test, mask mAP50-95, range over seeds): Glass 0.83–0.85 · Metal 0.62–0.69 · Plastic 0.64–0.65 · Wood 0.50–0.52 · Fabrics 0.47–0.49 · Cardboard 0.44–0.48 · **Other 0.28–0.29** (the weakest).
- **What it tells us:**
  - The official test scores **+17 pts** higher than the clean test, because of the leakage. The clean test is the honest score.
  - Best val epoch is 35 of 40 and the curve is flattening, so the final model gets 80 epochs.
  - The 3 seeds agree closely (std 0.007), so a difference above about 1.5 pts is real.

## Ablation — no copy-paste balancing (Dec 5)
**Setup:** same as P2, seed 0 only, trained on the 5,894 original train tiles (no `cp_` tiles).
Files: `p3/ablation-results/unzipped/`

| Clean test, mask mAP50-95 | No balancing | With balancing (P2, seed 0) | Gain |
|---|---|---|---|
| All classes | 0.537 | **0.560** | **+2.2 pts** |
| Cardboard | 0.354 | 0.478 | +12.4 pts |
| Other | 0.247 | 0.290 | +4.3 pts |
| Fabrics | 0.475 | 0.473 | ≈ 0 |
| Metal | 0.714 | 0.695 | −1.9 pts |

- **What it tells us:**
  - The balancing helps, mostly on the rare classes. The +2.2 pts is about 3× the variation between seeds.
  - Official test: unchanged (0.723 vs 0.720).
  - **To watch:** mIoU at conf 0.25 is lower with balancing (0.580 vs 0.643), mostly on Metal. Tune the confidence threshold in P4.

## P3 — SAM 2 refined labels
- **Label refinement** (Dec 5): 18,294 of 19,302 train outlines (94.8%) replaced by the SAM 2 mask, under the agreement gate (IoU ≥ 0.75, one clean piece). On 150 images, the median IoU between SAM 2 and the annotators is 0.90.
- **Training** (Dec 6, Kaggle, 3 seeds × 40 epochs, same settings as P2; only the train labels change). Files: `p3/results/`

| Mask mAP (mean ± std) | P2 | P3 (SAM 2 labels) | Gain |
|---|---|---|---|
| Clean test mAP50-95 | 0.552 ± 0.007 | 0.526 ± 0.006 | **−2.5 pts** |
| Clean test mAP50 | 0.702 ± 0.012 | 0.709 ± 0.006 | +0.8 pts |
| Val mAP50-95 | 0.604 ± 0.005 | 0.579 ± 0.012 | −2.4 pts |
| Val mAP50 | 0.748 ± 0.008 | 0.767 ± 0.014 | **+1.9 pts** |
| Official test mAP50-95 (leaky) | 0.721 ± 0.002 | 0.665 ± 0.005 | −5.6 pts |
| Clean test mIoU (conf 0.25) | 0.591 ± 0.011 | 0.595 ± 0.020 | +0.4 pts |

- Per class, clean test mAP50-95: every class drops slightly (Cardboard/Fabrics −0.8, the others about −3). mIoU on Metal +10 pts.
- **What it tells us:**
  - The model **finds the objects as well or better** (mAP50 and mIoU are equal or up).
  - Its outlines follow SAM 2's style, which is tighter than the annotators' outlines, so the strict IoU thresholds (0.75–0.95) of mAP50-95 penalise them against annotator-drawn test masks.
  - The drop is largest on the official test (−5.6 pts), whose masks are the annotators' exact style.
  - So replacing the labels everywhere is a **label-style shift**, not a gain. That is a real, explainable result for the report.

## P5 — On the Raspberry Pi 3B+ (first measurement, Dec 5)
**Setup:** a **1-epoch test model**, not the final one, so the speed and memory numbers are valid but the accuracy is not. 640 px, full pipeline including masks, 15 runs.
**Caveat:** the Pi was under-voltage (`throttled=0x50005`), so the **CPU was held at 600 MHz instead of 1,400 MHz**.

| Format | Images/s | Latency median / 95th pct | Peak RAM | Size |
|---|---|---|---|---|
| NCNN FP16 | **0.50** | **1.98 / 2.15 s** | 248 MB | 5.3 MB |
| NCNN FP32 | 0.50 | 2.01 / 2.12 s | 248 MB | 10.5 MB |
| ONNX INT8 | 0.45 | 2.19 / 2.51 s | 269 MB | 3.3 MB |
| ONNX FP32 | 0.35 | 2.84 / 3.04 s | 251 MB | 10.6 MB |

- **Matches Ultralytics** (laptop, 20 images):
  - NCNN FP32: 21/21 detections matched, mask IoU 0.991;
  - NCNN FP16: 20/21 matched, mask IoU 0.988;
  - ONNX INT8: only 11/21 matched, mask IoU 0.944.
- **What it tells us:**
  - NCNN FP16 is the best format: the fastest and half the size.
  - INT8 is not worth it on this CPU: it isn't faster and it is less accurate.
  - RAM is fine (about 250 MB of 905 MB).
  - With a proper 5.1 V / 2.5 A supply, expect **about 0.85–1 s per image**.
- **USB webcam:**
  - it works on the power bank: 1 of 5 starts succeed, the rest fail because of the weak power;
  - camera → model → masks in 1.9 s;
  - live view through `p5/cam_stream.py` (port 8000).
