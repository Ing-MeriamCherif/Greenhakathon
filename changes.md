# Changes needed: Coastal-FoundationSeg (from the cahier des charges)

Your work fits the challenge only partly. The challenge is **litter segmentation only**: the final model's mask mAP and its performance on the board are what score. Your litter detector (YOLO26s-seg) is the part that counts. Most of the coast, Posidonia and satellite work is outside what the jury scores.

## Step by step

### ✅ P1. Dataset (5 pts) — DONE (Dec 5)
**Changes made**
- **Official dataset** unzipped to `dataset-hackathon-official-yolo-26/official/`: 9,539 drone tiles, 7 classes. The old copy (`samples/_download`, a third of it, same labels) was archived.
- Split lists in `data/p1_split/*.txt` use paths relative to the project root: run the scripts from there.
- **Data leakage handled:** the official split leaks (1,423 of the 1,440 test tiles share a photo or frame with train). New split grouped by source photo and neighbouring frames, with a gap: `p1/make_split.py`, output in `data/p1_split/`.
  - Clean train 5,894 / val 814 / test 803 images; 588 tiles (7.3%) dropped by the gap.
  - The official test (1,440) is kept apart and never trained on.
- **Leakage gate** `p1/gate.py`: 0 shared sources, 0 neighbours, 0 near-duplicates (plain or rotated copies) → **PASS**, also on the final balanced dataset.
- **Balancing (mandatory)** by copy-paste of rare-class objects, train only (`p1/balance.py`): max/min ratio **9.5 → 3.0**. Every class ≥ 2,140 objects; Plastic stays 6,419; 1,192 copy-paste tiles added.
- **Final training dataset:** `data/litter_p1/` (`data.yaml`, train / val / test / test_official, `balance_manifest.json`, `lists/train_original.txt` for the ablation without balancing).
- **Statistics and mask check** (`p1/stats_and_check.py`), in `reports/p1/`:
  - `class_counts.png` (before/after), `splits.png`, `object_sizes.png`;
  - `label_checks.json`: 0 broken polygons, 6 tiny ones, 55 double labels, about 0.2% of the objects, kept as published;
  - 4 `mask_check_*.jpg` sheets and `copy_paste_check.jpg`, reviewed by eye.
- **Write-up for the report:** `reports/p1/P1_summary.md` (method, tables, reproduce commands).
- `.gitignore`: the dataset folders `dataset-hackathon-official-yolo-26/`, `data/litter_p1/` and `data/p1_cache/` stay out of git.

**Still open**
- Ask the organisers which test set the jury scores for P4: the official 1,440 tiles or their own.
- Have a teammate look through `reports/p1/mask_check_*.jpg` too (a second pair of eyes for the 1 point).

### ✅ P2. Baseline (5 pts) — DONE (Dec 5)
**Results (Kaggle, 3 seeds × 40 epochs, mean ± std)**: `p2/results/` (summary `p2_baseline_summary.csv/json`, curves, `best.pt` per seed)

| Mask mAP | val | clean test | official test (leaky) |
|---|---|---|---|
| mAP50 | 0.748 ± 0.008 | **0.702 ± 0.012** | 0.893 ± 0.002 |
| mAP50-95 | 0.604 ± 0.005 | **0.552 ± 0.007** | 0.721 ± 0.002 |

- Test mIoU (conf 0.25) 0.591 ± 0.011. Weakest classes on the clean test (mask mAP50-95): Other 0.28–0.29, Cardboard 0.44–0.48. Best: Glass 0.83–0.85.
- Official test is +0.17 mAP50-95 above the clean test: the leaked near-duplicates inflate it. Report the clean test as the real score.
- Best val epoch = 35 of 40; the curve is flattening, so 80 epochs is still worth it for the final model.
- Ablation (no copy-paste balancing, seed 0, same settings): clean-test mask mAP50-95 0.537 vs 0.560 for P2 seed 0, i.e. **balancing adds +2.2 pts** (≈ 3× the seed-to-seed std). Cardboard +12 pts, Other +4 pts. Official test is unchanged (0.723 vs 0.720). mIoU at conf 0.25 is lower with balancing (0.580 vs 0.643), mostly on Metal, so check its confidence threshold in P4. Results in `p3/ablation-results/unzipped/`.

**Setup (Dec 5)**
- Notebook `kaggle/p2_baseline.ipynb`, 2 cells: `cell1.py` (dependencies, Kaggle-safe) and `p2_run.py` (training + evaluation). The old notebook, which made its own leaky split, was removed.
- What it does:
  - YOLO26n-seg (family 2), Ultralytics defaults with no foundation model; only epochs 40, image size 640, batch 32 and the seed are set;
  - 3 seeds (0, 1, 2), trained in parallel on Kaggle's 2 T4 GPUs;
  - evaluation on val, the clean test and the official test: mask and box mAP50 and mAP50-95, mAP50-95 per class, mIoU (7 classes), parameters, GFLOPs, model size, then the mean ± std over the seeds;
  - versions logged in `p2_baseline_env.json`.
- Smoke-tested on the laptop (1 epoch, 3% of the data): runs end to end. YOLO26n-seg = **3.09 M parameters, 10.4 GFLOPs at 640**.

**Still for the report (P7)**
- Why YOLO26n (it is the size that runs on the Pi 3B+ with 1 GB of RAM; family 2 is NMS-free, which helps on an embedded board), 640 px (the tile size, and the jury measures at 640), defaults (the rules say "sans modification").
- Optional, for the +5 bonus: the same notebook with `MODEL=yolo11n-seg.pt` (family 1) gives a second family under the same conditions.

### ✅ P3. Foundation-model contribution (30 pts) — DONE (Dec 6)
**Changes made (Dec 6)**
- P3 (SAM 2 labels only, 3 seeds): clean test 0.526 (−2.5 vs P2). The model learned SAM 2's outline style (`p3/results/`).
- P3 final = SAM 2 pre-training → 20-epoch fine-tune on the annotator masks (3 seeds): **0.554 ± 0.012** mAP50-95, 0.710 mAP50, **0.621 mIoU** (`p3/results_ft/`).
- Control = P2 + the same 20 epochs without SAM 2 (3 seeds): 0.540 ± 0.009 (`p2/results_ft_control/`). It overfits: clean test down, leaky official test up.
- **SAM 2 effect at equal training budget: +1.4 mAP50-95, +1.9 mAP50, +3.3 mIoU.** Gain vs the P2 baseline (the grid's criterion): +0.2 mAP50-95, +0.8 mAP50, +3.0 mIoU.
- Ablation rows: no balancing 0.537 → + balancing (P2) 0.552 → + 20 ep (control) 0.540 → + SAM 2 pre-training + 20 ep (P3 final) 0.554.
- Final model: P3 final seed 0 (best val). All numbers in `results.md`.

**Done (Dec 5)**
- **Contribution:** agreement-gated SAM 2 refinement of the train masks (`p3/sam_refine.py`). SAM 2.1-tiny is prompted with the box of each annotator polygon. Its mask is kept only if IoU with the annotator ≥ 0.75 and it forms one clean piece; otherwise the annotator's polygon stays.
- **Why gated:** on 150 images, the median IoU between SAM 2 and the annotators is 0.90. SAM 2 is tighter around caps and bottles but sometimes fragments fabrics, and the val/test labels keep the annotators' style.
- **Result:** 18,294 of 19,302 train outlines refined (94.8%); 982 kept (low agreement), 26 kept (fragmented); 39 min on the RTX 3050. Labels in `data/litter_p3_sam_labels/` (zip: `data/litter_p3_sam_labels.zip`, 5.6 MB). Stats in `refine_stats.json`, examples in `refine_examples.jpg`.
- **Notebooks** (same 2 cells and settings as P2, tested on the laptop):
  - `kaggle/p3_sam.ipynb`: P3, 3 seeds. Inputs: the P1 dataset + the labels zip.
  - `kaggle/ablation_no_balancing.ipynb`: the ablation row without copy-paste balancing, 1 seed. Input: the P1 dataset.

**To do**
- P3 result (Dec 6): −2.5 pts mask mAP50-95 vs P2 (mAP50 +0.8): the model learned SAM 2's tighter outline style (see results.md).
- **Plan B (Dec 6, running):** SAM 2 pseudo-label pre-training → 20-epoch fine-tune on the annotator masks.
  - `kaggle/p3_finetune.ipynb`: starts from the 3 P3 seeds.
  - `kaggle/p2_finetune_control.ipynb`: the same 20 epochs from the 3 P2 seeds, so the gain from SAM 2 is separated from the gain from the extra epochs.
  - Both use `warmup_epochs=1, warmup_bias_lr=0.0`; everything else is the default.
  - `p2_run.py` got `INIT_FROM` and `TRAIN_ARGS`, and a dataset finder that skips the working copies inside attached outputs.
  - P2 weights for the control are in `data/p2_init_weights.zip` (19 MB).
  - Smoke-tested on the laptop.
- Then: the gain (P3 − P2), the ablation table (no balancing → + balancing → + SAM 2), mean ± std and the charts.
- Final model: the P3 settings at 80 epochs, 1 seed (for P4 and the Pi).
- Report: place the method against the state of the art (SAM-based label refinement) and explain why it suits drone images (thin and shiny objects on sand, generous hand outlines).

### ✅ P4. Test set (10 pts) — DONE (Dec 6)
**Changes made**
- `p4/yolo_to_coco.py`: COCO ground truth from a YOLO split (Roboflow ids: 0 = dataset, 1..7 = classes).
- `p4/predict_coco.py`: COCO results with full-resolution RLE masks; `--gt` matches the jury's image and class ids by name.
- `p4/eval_coco.py`: pycocotools mask/box mAP, per class, and mIoU with a threshold sweep.
- **Deliverable:** `data/p4/deliverables/Karaxis_predictions.json`.
  - It covers the official test (1,440 tiles), with its id map.
  - The clean-test version sits next to it.
- **Final model:** P3 final seed 0.
  - Clean test: mask mAP50-95 0.522 (COCO tools), **mIoU 0.608** at conf 0.5 (chosen on val).
  - Official test: 0.704, mIoU 0.772.
- pycocotools scores about 2–3 pts below Ultralytics for every model; explained in results.md.

**Still open**
- Which test set the jury scores, and whether they give a COCO annotation file. If they do, re-run `predict_coco.py --gt` (30 s).

### P5. On the board (30 pts)
**Already done**
- An NCNN export.
- A Pi server, a benchmark script and a vitals display (CPU, RAM, temperature, throttling).

**To do**
- **On the Pi 3B+, YOLO26s will score close to zero.** Your own estimate is 2–3 s per image, which is below 2 FPS, so the lowest level (1 point out of 6). For the latency, the p95 is over 500 ms, so 1 point out of 4.
- Switch to **YOLO26n-seg with NCNN INT8**.
- Measure at **640×640**, as the PDF requires. Your `--pi` preset runs at 416, which is not allowed.
- Report:
  - p50/p95 latency, RAM and model size (MB);
  - parameters and FLOPs;
  - the mAP lost after INT8.
- **You need a USB wattmeter** for W, J/image and FPS/W (5 points).
- **Fix the power supply.** The Pi reports `0x50005`, which is under-voltage and throttling. Use a heatsink as well.
- Your slot is Sunday between 9 h and 12 h.

### ✅ P6. AI agents (10 pts) — DONE (Dec 6)
**Decision (Dec 6):** a real LLM agent instead of the light version. Groq `openai/gpt-oss-120b`, ReAct, LangGraph with orchestration, parallel subgraphs and aggregation.

**Done**
- **Package and runs:** `p6/agent/` (graph, llm, tools, tracing, viz) and `p6/run.py`. Each run gets its own folder in `p6/runs/`.
- **Graph:**
  - planner (ReAct subgraph);
  - one experiment subgraph per format, run in parallel with `Send`;
  - aggregate subgraph (latency → tables → Pareto);
  - analyst (ReAct subgraph), which can ask for a 2nd round;
  - report.
- **Full LLM run on the 803 clean-test images:** `p6/runs/20261206_035657_llm_n803/`, 128 s.
  - The planner called `read_training_results`, then chose 4 formats × 1/2/4 threads (12 experiments), with a reason for each.
  - The analyst called `read_deploy_results` and wrote the analysis: NCNN FP16 for the phone.
  - That is 4 Groq calls and about 3,900 tokens.
- **Run without the LLM** (same graph, rules instead of the LLM): `p6/runs/20261206_035044_nollm_n803/`, 5.8 min. It computed the accuracy, which is cached and reused by every run.
- **Files written automatically:**
  - `deploy_results.csv`, `ablation_table.md`, `pareto.png`;
  - `experiments.jsonl` (all parameters and results);
  - `trace.jsonl` (every node, tool and LLM call, with timings);
  - `timeline.png`;
  - `workflow.png` (subgraphs as clusters) and `workflow.md` (Mermaid from LangGraph);
  - `run_meta.json` (versions).
- **Fixes:**
  - Groq's Cloudflare blocked Python's default `urllib` client (error 1010): we now send our own User-Agent, and fall back to `gpt-oss-120b` if listing the models fails;
  - the report header now shows the LLM name (it said "none" in the first LLM run; corrected in that run's report).

**Left:** energy axis. Put the phone's wattmeter readings in `p6/watts.json` and re-run (about 2 min, using the cached accuracy).

### P7. Report and pitch (10 pts)

**Decision (Dec 6): headline numbers = the official test** (comparable with other teams; probably the jury's set): P3 final mask mAP50-95 0.704, mIoU 0.772 (COCO tools).
- Every results table shows the clean test right next to it (0.522 / 0.608), with the note: "1,423 of the 1,440 official test tiles share a source photo with train; the clean test measures generalisation".
- Why keep it: P1 "test never seen" (2 pts) and P3 "généralisation" (4 pts) need it, and the leak finding is the core of our story.
**Already done**
- Notes, honest limits and the website.

**Report draft (Dec 6):** `reports/rapport/main.tex` → `main.pdf`, 8 pages, in French, following the grid section by section (see `reports/rapport/README.md`). Still to fill in: the wattmeter values after the jury slot.

**To do**
- A PDF report of 10 pages at most: drafted, to proofread with the team.
- A file listing the versions, parameters and seeds.
- The model as `.pt` and `.onnx`.
- The results of every seed.
- A 5-minute pitch on the method and the results.
  - **Deck done (Dec 6):** `reports/slides/CoastEye_pitch.pptx` is the pitch deck: 14 slides + 1 appendix, CoastEye UI theme, fade transitions, BMC included, speaker notes on each slide. `CoastEye_pitch_preview.pdf` is a preview of it, and it is rebuilt from `reports/slides/pptx_src/` with `node build.js`. The older `pitch.html` / `pitch.pdf` are kept as a backup. Still to fill: the board name and the P5 jury measurements (`[ __ ]` boxes on slide 9), and the team members on slide 1.

### Bonuses (+15)
- ✅ **+5, several network families — DONE (Dec 6, Meriam):** YOLO11n-seg (family 1) and YOLO12n-seg (family 3) vs YOLO26n-seg (family 2), same conditions, seed 0. Clean test mAP50-95: 0.546 / **0.559** / 0.519. Summary in `multiarch/results/` (pushed), table and chart in `multiarch/report/`, report §8.1, results.md.
- ✅ **+10, simulated drone mission — DONE (Dec 6):** `sim/` + a new **Mission · sim** tab in the original operator console (`/console/`); the rest of the web UI is unchanged. See `sim/README.md`.
  - The ground station (FastAPI) flies a simulated quadcopter (lawnmower plan, wind and gusts, GNSS/baro/compass noise, battery, RTH) over a 44.8 × 22.4 m beach built from 98 held-out test tiles (155 GT items).
  - Board in the loop: an Android phone opens `/board/` (after `adb reverse`) and runs the final model in onnxruntime-web. The model is checked by SHA-256. The JS post-processing is a port of `p5/litter_infer.py`, and parity with Python is verified (`POST /api/parity`: mask IoU 1.00).
  - The drone's speed adapts to the board: it slows or holds when the buffer is full, or drops photos.
  - Geo-referencing uses the estimated pose plus ORB co-registration. Detections are merged across photos into one litter map: GeoJSON (WGS84), CSV, mosaic.
  - Scoring against ground truth: recall, precision, F1, class accuracy, geolocation error, coverage, sustainable speed.
  - UI: a 3D view (real-imagery beach, procedural quadcopter, camera frustum, footprints, item pins), camera → board tiles, live map, telemetry, report, history.
  - Still to do: the run on the jury phone, with its numbers on the slide.

## Drop, or keep only as a slide
**Done (Dec 5):** all of this was moved, not deleted, to `../greenathon-prep-archive/` (same folder layout, 2.4 GB). The old Pi server (`edge/`) and the web console are there too: P5 gets a new litter-only Pi server.
**Cleanup (Dec 5, after P1):** the official dataset zip and the fingerprint cache were deleted (both can be recreated). The old leaky Kaggle run (`results-Kaggle-yolo/`) and the old model (`litter_yolo26s-seg.pt`) were moved to the archive. The project now holds only the official data, the P1 outputs and the code.

- **Sentinel-2 meadow model**: completely off-topic.
- **Coast segmentation and PosidoniaGuard** (MACHINE/HUMAN/PROTECT zones, GeoJSON): not scored. At most one "impact" slide at the end of the pitch.
- **Business pitch** (hotels, NeptuTherm, investors): the jury scores method and results.
- **3D website sections** (Atlas, Descent, Paradox…): freeze them. Keep only the Live · Pi console for the demo.

## Order of work
1. ~~Balance the data~~ (done, P1), then retrain the baseline on Kaggle (YOLO26n and s) on `data/litter_p1`.
2. Train the SAM2 or Grounding DINO contribution, with 3 seeds.
3. Export the COCO JSON, then submit.
4. Do the INT8 NCNN export at 640 and benchmark on the Pi with the wattmeter.
5. Write the report and prepare the pitch.
