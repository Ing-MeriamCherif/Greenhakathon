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
| P3 final: SAM 2 pre-training → 20-epoch fine-tune on annotator masks | 3 | **0.554 ± 0.012** | **0.710 ± 0.015** | **+0.2 pts** mAP50-95 · +0.8 mAP50 · **+3.0 mIoU** (vs P2) |
| Control: P2 + same 20 epochs, no SAM 2 | 3 | 0.540 ± 0.009 | 0.691 ± 0.012 | −1.2 pts vs P2 · **P3 final − control = +1.4 mAP50-95, +1.9 mAP50, +3.3 mIoU** |

---

## The story so far (for the report and the pitch)

**Method: SAM 2 pseudo-label pre-training, then fine-tuning on the annotators' masks**
1. **Leak-free data (P1):**
   - the official split leaks (1,423/1,440 test tiles share a photo with train);
   - we split by source photo, with a gap, and a leakage gate checks it;
   - copy-paste balancing brings the class ratio from 9.5 to 3.0.
2. **Baseline (P2):** YOLO26n-seg, Ultralytics defaults, 40 epochs, 3 seeds.
3. **SAM 2 refinement (P3, stage 1):**
   - SAM 2.1-tiny is prompted with each annotator box;
   - its mask replaces the annotator polygon only if they agree (IoU ≥ 0.75, one clean piece): 94.8% of the train outlines are replaced;
   - the model is trained 40 epochs on these masks.
4. **Fine-tuning (P3, stage 2):** 20 epochs on the original annotator masks, so the outlines match the style the test is labelled in.

**Ablation (clean test, mask mAP50-95, mean of 3 seeds unless noted)**

| Step | mAP50-95 | mIoU | Gain |
|---|---|---|---|
| No balancing (1 seed) | 0.537 | 0.643 | — |
| + copy-paste balancing = **P2 baseline** | 0.552 | 0.591 | +2.2 (seed 0 vs seed 0) |
| + 20 more epochs, no SAM 2 (control) | 0.540 | 0.588 | −1.2 (overfits) |
| SAM 2 labels only, 40 epochs | 0.526 | 0.595 | −2.5 (outline-style shift) |
| **SAM 2 pre-training + 20-epoch fine-tune = P3 final** | **0.554** | **0.621** | **+1.4 vs control** · +0.2 vs P2 |

**Three messages**
1. **The official split leaks:** it inflates mAP by +17 pts. We report the honest score on a test set that never saw training.
2. **SAM 2 alone hurts mAP50-95:** its masks are tighter than the annotators', and the test is labelled by annotators. The model learns a different outline style.
3. **SAM 2 as pre-training is a regulariser.** For the same 20 extra epochs:
   - without SAM 2, the model overfits: clean test −1.2, leaky official test +0.9;
   - with SAM 2, it generalises: **+1.4 mAP50-95, +1.9 mAP50, +3.3 mIoU** over the control.

**Honest limits**
- The gain over the P2 baseline on mask mAP50-95 is +0.2 pts, within the seed noise (std 0.007–0.012). The clear gain is in mIoU (+3.0 pts vs P2).
- The ablation without balancing has 1 seed.
- The final seed is chosen on val (seed 0), not on test.

**Final model:** P3 final, seed 0, YOLO26n-seg, 3.09 M parameters (2.7 M fused), 10.4 GFLOPs, 6.3 MB.
**Board:** an Android phone (same category as the Raspberry Pi in the grid). The Pi 3B+ was the first target; see P5.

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

### P3 final — SAM 2 pre-training, then fine-tuning on the annotator masks (Dec 6)
**Setup:** each P3 seed is fine-tuned for 20 epochs on the original annotator masks (mosaic off for the last 10; `warmup_epochs=1, warmup_bias_lr=0.0`, otherwise defaults). Files: `p3/results_ft/`

| Mean of 3 seeds | P2 | P3 (SAM 2 only) | **P3 final** | P3 final − P2 |
|---|---|---|---|---|
| Clean test mask mAP50-95 | 0.552 ± 0.007 | 0.526 | **0.554 ± 0.012** | +0.2 (within noise) |
| Clean test mask mAP50 | 0.702 ± 0.012 | 0.709 | **0.710 ± 0.015** | +0.8 |
| Clean test mIoU (conf 0.25) | 0.591 ± 0.011 | 0.595 | **0.621 ± 0.011** | **+3.0** |
| Val mask mAP50-95 | 0.604 ± 0.005 | 0.579 | 0.604 ± 0.004 | 0.0 |
| Official test mask mAP50-95 | 0.721 ± 0.002 | 0.665 | 0.722 ± 0.004 | +0.1 |

- Per seed (clean test mAP50-95): 0.546 / 0.548 / **0.568**. Seed 2 is the best run of the whole project, but the final model is chosen on **val** (no peeking at the test).
- **What it tells us:**
  - The fine-tuning recovers the annotators' outline style: −2.5 → +0.2 pts.
  - It keeps SAM 2's gain in recognition (mAP50 +0.8) and in pixel overlap (**mIoU +3.0 pts, about 3 std**).
  - On mAP50-95, the gain over P2 is within the noise.

### Control — P2 + the same 20 epochs, without SAM 2 (Dec 6)
Files: `p2/results_ft_control/`

| Mean of 3 seeds | P2 | Control (P2 + 20 ep) | P3 final (SAM 2 + 20 ep) | **SAM 2 effect** (P3 final − control) |
|---|---|---|---|---|
| Clean test mask mAP50-95 | 0.552 | 0.540 ± 0.009 | **0.554 ± 0.012** | **+1.4** |
| Clean test mask mAP50 | 0.702 | 0.691 ± 0.012 | **0.710 ± 0.015** | **+1.9** |
| Clean test mIoU | 0.591 | 0.588 ± 0.017 | **0.621 ± 0.011** | **+3.3** |
| Val mask mAP50-95 | 0.604 | 0.603 | 0.604 | 0.0 |
| Official test (leaky) mAP50-95 | 0.721 | **0.730** | 0.722 | −0.8 |

- **What it tells us:**
  - The 20 extra epochs **without SAM 2 make the model worse on unseen images** (−1.2 on the clean test) and **better on the leaky official test** (+0.9). That is overfitting: the model memorises the training photos, and the official test shares those photos.
  - **With SAM 2 first, the same 20 epochs do not overfit:** +1.4 mAP50-95 and +3.3 mIoU over the control. SAM 2's masks act as a regulariser and transfer to unseen images.
  - **So the gain from SAM 2, at equal training budget, is +1.4 pts mAP50-95 (+1.9 mAP50, +3.3 mIoU).**
  - Per class (clean test mAP50-95, P3 final vs control): Metal +4.2, Glass +1.8, Fabrics +1.7, Wood +1.6, Other +1.1; Cardboard and Plastic about equal.
- **Final model:** P3 final. The seed is chosen on **val**, so seed 0 (val 0.6085; clean test 0.546, mIoU 0.609). Seed 2 has the best test score (0.568), but picking it would mean choosing on the test.

## P4 — Test-set predictions, Karaxis (Dec 6)
**Model:** P3 final, seed 0 (chosen on val). **File:** `data/p4/deliverables/Karaxis_predictions.json`.
- **Format:** COCO results, one entry per object: image_id, category_id, segmentation (RLE at full resolution), bbox, score.
- **Settings:** conf 0.001, NMS IoU 0.7, max 100 objects per image (COCO maxDets).
- **Scored with pycocotools, as the jury does.** Code: `p4/`.

| COCO tools (pycocotools) | Clean test (803) | Official test (1,440, leaky) |
|---|---|---|
| Mask mAP50-95 | **0.522** | 0.704 |
| Mask mAP50 | 0.663 | 0.875 |
| Mask mAP75 | 0.582 | 0.802 |
| Box mAP50-95 | 0.566 | 0.762 |
| **mIoU** (conf 0.5, chosen on val) | **0.608** | 0.772 |

- **mIoU threshold chosen on val:** swept 0.1–0.8; val mIoU peaks at 0.5 (0.668, vs 0.652 at 0.25). Applied unchanged on test.
- **Per class, clean test mask mAP50-95:** Glass 0.848 · Metal 0.635 · Plastic 0.632 · Wood 0.468 · Fabrics 0.439 · Cardboard 0.363 · Other 0.270.
- **COCO tools vs Ultralytics:**
  - pycocotools gives about 2–3 pts less than Ultralytics' own validator for every model, on masks and boxes alike (P2 seed 0: 0.528 vs 0.560; P3 final seed 0: 0.522 vs 0.546).
  - The cause is how predictions are matched to objects, not the file: the mIoU agrees (0.577 vs 0.580).
  - The jury's tool decides, so the report shows both.
- **Same file format, P2 seed 0 vs P3 final seed 0 (clean test):** mask mAP50-95 0.528 → 0.522 (−0.6), **mIoU at 0.5: 0.573 → 0.608 (+3.5)**.
- **Image ids:**
  - without the jury's annotation file: 1..N in file-name order; the map is in `Karaxis_predictions.images.json`;
  - if the jury gives its COCO file, re-run with `--gt <their file>` (about 30 s): ids and classes are matched by file name and class name.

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

## P5 — On the Android phone, the board we keep (Dec 6)
**Phone:** Redmi Note 10 5G (MediaTek Dimensity 700: 2 fast + 6 slow cores, Android 13). Same category as the Pi in the grid ("ordinateur monocarte ou smartphone, exécution locale").
**Runtime:** LiteRT (TensorFlow Lite) on the phone CPU, 4 threads. Input 640×640. Code and raw logs: `phone/` (see `phone/README.md`).

### Accuracy kept after export (final model, P3 final seed 0, clean test, 803 tiles)

| Model file | Size | mask mAP50-95 (Ultralytics) | mask mAP50-95 (pycocotools) | mIoU at conf 0.5 |
|---|---|---|---|---|
| `best.pt` | 6.3 MB | 0.546 | 0.522 | 0.608 |
| FP32 `.tflite` | 10.7 MB | 0.552 | – | – |
| W8A32 `.tflite` (int8 weights) | 3.1 MB | 0.548 | – | – |
| **INT8 `.tflite` (phone)** | **3.2 MB** | **0.549** | **0.521** | **0.602** |

- **INT8 loses nothing measurable:** +0.3 pts (Ultralytics), −0.1 pt (pycocotools), −0.6 pt mIoU. Both are within the seed noise (std 0.007–0.012).
- The `.pt` numbers match P3 final (0.546) and P4 (0.522 / 0.608), so the evaluation is the same.
- Files: `phone/results/quant_loss_final.json`, `phone/results/coco/`.

### Speed, memory, energy (official measurement)
Google's LiteRT benchmark tool on the phone, 300 runs after 20 warm-up runs, 640×640, all other apps closed, phone cool.
It times the network (input tensor → outputs), not image decoding or mask drawing.
Model: YOLO26n-seg, 7 classes, 3.09 M params, 10.4 GFLOPs.

| INT8, CPU 4 threads | Final model | Ablation model (same architecture) | Grid level |
|---|---|---|---|
| FPS | **12.1** (mean 82.4 ms) | 12.0 (mean 83 ms) | ≥ 10 → 6/6 |
| Latency p50 / p95 | 81.5 / **94.3 ms** | 82 / 96–98 ms | p95 < 150 ms → 4/4 |
| Peak RAM | 65 MB | 65 MB | |
| Model size | 3.2 MB | |
| Thermal status during runs | 0 (no throttling), fast cores at full 2.2 GHz, 32 °C | 0 | |
| Power, battery method (22 min run, screen on, unplugged) | **2.95 W · 0.25 J/image · 4.0 FPS/W** | – | estimate (±15–20%), see below |

- **Power (estimate, ±15–20%), final model INT8: 2.95 W → 0.25 J/image, 4.0 FPS/W.**
  22 min of non-stop inference (15,000 images, 11.8 FPS average, so no sustained throttling), phone unplugged, screen on.
  Method: battery level drop × capacity (4,878 mAh learned) × mean voltage (3.84 V), over 916 s between the first and last of 5 battery steps.
  File: `phone/results/energy_final_int8_cpu4t.json`. The base COCO model gave the same (2.88 W, 0.25 J/image), so the method repeats.
- MIUI "Performance" mode changes nothing (12.0 vs 11.9 FPS). Closing the other apps matters (an app in the background: 83 → ~116 ms).
- **Heat and charging slow the phone:** after 3 h of tests, on charge, 36 °C, the fast cores were capped at 1.1–1.8 GHz instead of 2.2 and the same benchmark took 111 ms. Measure on a cool, unplugged phone.

### Accuracy – latency – energy curve (final model)
`phone/results/pareto_final.png` (and `pareto_abl.png` for the ablation model, same conclusions). Latency measured on the phone (cool, 2.2 GHz, 300 runs on CPU, 100 on GPU); mAP on the clean test (Ultralytics).

| Variant | Size | mask mAP50-95 | mean / p95 latency | FPS | Peak RAM | J/image (2.95 W × latency) |
|---|---|---|---|---|---|---|
| **INT8 CPU** | 3.2 MB | 0.549 | **82 / 94 ms** | **12.1** | **65 MB** | **0.24** (measured) |
| FP32 GPU | 10.7 MB | 0.552 | 138 / 142 ms | 7.2 | 158 MB | 0.41 |
| W8A32 GPU | 3.1 MB | 0.548 | 139 / 142 ms | 7.2 | 153 MB | 0.41 |
| W8A32 CPU | 3.1 MB | 0.548 | 145 / 165 ms | 6.9 | 87 MB | 0.43 |
| INT8 GPU | 3.2 MB | 0.549 | 155 / 160 ms | 6.4 | 157 MB | 0.46 |
| FP32 CPU | 10.7 MB | 0.552 | 180 / 185 ms | 5.6 | 96 MB | 0.53 |

- **INT8 on the CPU is best on every axis**: the same accuracy within noise (FP32 is +0.003, below the seed std), 1.7× faster than any other variant, least memory, least energy. It is the only variant above 10 FPS.
- The phone GPU is slower than the CPU for this small model.
- The phone has no usable AI accelerator for apps: Android's NNAPI only offers its CPU reference.
- Energy per image: power measured for INT8 CPU (2.95 W), × each variant's latency for the others. Only a wattmeter can give the power of each variant.

### CoastEye: live app on the phone
The camera, the model, the masks and the counts per class all run on the phone, offline. A PC on the same Wi-Fi can watch at `http://<phone-ip>:8080`. Code: `phone/app/`.

| Version | Model time in the app | Full pipeline (camera → masks on screen) |
|---|---|---|
| `Interpreter` API | 142 ms | ~6 FPS |
| **`CompiledModel` API, 4 threads** | ~100–105 ms | **8.3 FPS** (in-app benchmark, camera off, 640 drone image) |
| + 3-stage pipeline (prepare / model / draw in parallel) | | **+15%** vs sequential, A/B on the same hot phone (7.0 vs 6.1 FPS) |

- **Bug found and fixed:** through the `Interpreter` API (LiteRT 1.4.2 and 2.4.1) the model ran on **one thread** whatever the setting. Evidence:
  - no worker threads in `/proc/<pid>/task`;
  - the benchmark with 1 thread gives 138 ms, the same as the app;
  - turning the camera off, raising the thread priority or changing the thread count did not change it.
  The newer `CompiledModel` API honours the thread count.
- The app adds about 20 ms over the benchmark: the input and outputs are copied through the API on every frame.

### Phone vs Raspberry Pi 3B+
- **Network only:** 12 FPS on the phone.
- **Full pipeline with masks:**
  - phone app: 8.3 FPS (120 ms);
  - Pi 3B+: 0.5 FPS (2 s), but held at 600 MHz by a weak supply; about 1 FPS expected with a proper supply.
- So the phone is about **8–16× faster** for the same job, with a camera, screen, battery and Wi-Fi built in. That is why it is our board.

### Still to measure
- Power with a **USB wattmeter** at the measurement slot (the grid asks for it).

## P6 — Agent deployment experiments, final model (Dec 6)
**Setup:** `p6/run.py --sample 803 --no-llm`, run `p6/runs/20261206_035044_nollm_n803/`, 5.8 min.
- **Model:** P3 final, seed 0.
- **Accuracy:** COCO mask mAP from pycocotools on all **803 clean-test images**, using the numpy pipeline we deploy (`p5/litter_infer.py`).
- **Latency:** laptop CPU, 100 images per configuration, measured one after another.

| Format | Threads | Mask mAP50-95 | Change vs FP32 | p50 / p95 ms | FPS | Size |
|---|---|---|---|---|---|---|
| ONNX FP32 | 4 | 0.5242 | — | **62.5** / 106.1 | 14.5 | 10.6 MB |
| ONNX INT8 | 4 | 0.5075 | **−1.67 pts** | 72.8 / 110.9 | 13.1 | **3.3 MB** |
| NCNN FP32 | 4 | 0.5242 | 0.00 | 86.9 / 138.2 | 10.4 | 10.5 MB |
| NCNN FP16 | 2 | **0.5245** | **+0.03** | 105.0 / 149.2 | 9.0 | 5.3 MB |
| NCNN FP16 | 1 / 4 | 0.5245 | +0.03 | 145.0 / 108.3 (p50) | 6.8 / 8.7 | 5.3 MB |

- **Quantization loss (for P5):**
  - FP16 costs nothing;
  - INT8 costs 1.7 points of mask mAP;
  - INT8 is also not faster on CPU, because only the Conv layers are quantized.
- **Pareto front** (accuracy vs latency): ONNX FP32 with 4 threads (fastest) and NCNN FP16 with 2 threads (most accurate, half the size).
  - The energy axis will be added once we have wattmeter readings from the phone (`p6/watts.json`).
- **0.524 here vs 0.554 in training:** the gap is the evaluator (pycocotools vs Ultralytics, about 2–3 points), as in P4. It is not a deployment loss: FP32 export = 0.524 = reference.
- **Choice for the phone:** NCNN FP16.

### P6 — LLM agent run (Groq `openai/gpt-oss-120b`, Dec 6)
Run `p6/runs/20261206_035657_llm_n803/`, 803 clean-test images, 128 s, 4 LLM calls, about 3,900 tokens.

- **Planner (ReAct):**
  - read the training results through a tool;
  - planned all 4 formats × 1/2/4 threads (12 experiments), each with a reason (e.g. "FP32 is the reference for the quantization loss").
- **Results:** accuracy identical to the run without the LLM (same cache).
- **Latency, p50 (laptop CPU):**

  | Format | 1 thread | 2 threads | 4 threads |
  |---|---|---|---|
  | ONNX FP32 | 112 ms | 69 ms | 68 ms |
  | ONNX INT8 | 86 ms | 74 ms | 68 ms |
  | NCNN FP32 | 141 ms | 97 ms | 78 ms |
  | NCNN FP16 | 142 ms | 98 ms | 84 ms |

  - INT8 helps only at 1 thread (86 vs 112 ms), and costs 1.7 points of mAP.
- **Pareto front:** ONNX FP32 with 4 threads, and NCNN FP16 with 4 threads.
- **Analyst (ReAct):**
  - read the deployment table through a tool;
  - concluded: "FP16 is essentially loss-free, INT8 −1.67 pts; NCNN FP16 @ 4 threads is the preferred phone deployment: half the size, ARM NEON handles FP16 well";
  - asked for no 2nd round.
  - Small slip: it quoted about 12 FPS for NCNN FP16 with 4 threads; the table says 10.5. Check its numbers before copying them into the report.

## Bonus — Simulated drone survey mission, board in the loop (Dec 6)

Default plan: 11 m (5 mm/px), 3 m/s, overlaps 0.25, wind 4 m/s with 1.5 m/s gusts, GNSS ±0.35 m, adaptive policy, camera realism on.
Field: 44.8 × 22.4 m from 98 held-out test tiles, 155 GT items. 12 photos, 216 tiles. Final model (P3 seed 0, ONNX).

| Board | Latency p50 / p95 | Recall | Precision | F1 | Class acc. | Geo error mean / p95 | Dropped | Sustainable speed |
|---|---|---|---|---|---|---|---|---|
| Laptop worker over WebSocket (onnxruntime, 4 thr.) | 111 / 157 ms | 0.916 | 0.759 | 0.830 | 0.711 | 0.42 / 0.76 m | 0 | 3.7 m/s |
| Browser board, laptop Chromium (onnxruntime-web WASM, 4 thr.) — the phone's code path | 205 / 245 ms | 0.901 | 0.712 | 0.795 | 0.691 | 0.32 / 0.67 m | 0 | 1.9 m/s (drone slowed itself to 1.6–1.9 m/s) |
| Station reference (rehearsal, not a board) | — | 0.91 | 0.73 | 0.810 | — | — | 0 | — |

- **Parity, browser vs Python** (12 field tiles, onnxruntime-web WASM 4 threads): 11/11 detections matched, mask IoU 1.00, score diff 0.000. The phone board computes exactly what we evaluated.
- **Map-building ablation** (reference board): raw GNSS poses gave precision 0.46 (F1 0.61). Shape-aligned merging gave 0.64 (F1 0.745). ORB co-registration gave 0.73–0.77 (F1 0.81–0.83). Recall stays at about 0.91.
- **Meaning:** in a realistic flight, 92 % of the litter on the beach ends up on the map within 0.42 m on average. Most remaining errors are class confusions (Fabrics, Metal, Wood) and extra items (unannotated debris, items split across photos). That is consistent with the P4 per-class results.
- Phone run: to fill in on the jury device (latency, sustainable speed, F1).

## Bonus — Multi-architecture comparison (Dec 6, run by Meriam on Kaggle)
**Setup:** same conditions for every network:
- P1 balanced, leakage-free data;
- Ultralytics defaults, 40 epochs, 640 px, batch 32, patience 20;
- seed 0, Kaggle 2× T4, same evaluation code (`kaggle/p2_run.py`).

Files: `multiarch/results/multiarch_summary.json` (pushed); table and chart in `multiarch/report/` (`multiarch/compare_arch.py`).

| Network (family) | Params | GFLOPs | Val mAP50-95 | **Clean test mAP50-95** | Clean test mIoU | Official test mAP50-95 | Train time |
|---|---|---|---|---|---|---|---|
| YOLO11n-seg (1, light CNN) | 2.86 M | 9.9 | 0.593 | 0.546 | **0.626** | **0.724** | 1.6 h |
| **YOLO26n-seg (2, NMS-free)** | 3.09 M | 10.4 | **0.609** | **0.559** | 0.580 | 0.720 | — |
| YOLO12n-seg (3, attention) | 2.84 M | 10.8 | 0.580 | 0.519 | 0.573 | 0.714 | 1.8 h |

- **Per class (clean test):**
  - YOLO26 is far ahead on Cardboard (0.478 vs 0.382 for YOLO11) and Other (0.290 vs 0.239).
  - YOLO11 wins Fabrics (0.502 vs 0.473) and Metal (0.706 vs 0.695).
- **What it tells us:**
  - YOLO26n-seg is the best on val and the clean test, which confirms our choice. The +1.3 pts over YOLO11 is at the edge of the seed noise (about 2σ); the +4.0 over YOLO12 is clearly real.
  - YOLO11 has the best mIoU and is slightly lighter, but it needs NMS on the board.
  - YOLO12's mask head starts from scratch: there is no public segmentation checkpoint, so it starts from detection weights. Stated as a limit.
  - 1 seed per network, and 3 of the 8 families (the DETR families have no segmentation head in Ultralytics).
