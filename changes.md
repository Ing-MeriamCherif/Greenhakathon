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

### ⏳ P2. Baseline (5 pts) — notebook ready, training to run on Kaggle
**Ready (Dec 5)**
- Notebook `kaggle/p2_baseline.ipynb`, 2 cells: `cell1.py` (dependencies, Kaggle-safe) and `p2_run.py` (training + evaluation). The old notebook, which made its own leaky split, was removed.
- What it does:
  - YOLO26n-seg (family 2), Ultralytics defaults with no foundation model; only epochs 40, image size 640, batch 32 and the seed are set;
  - 3 seeds (0, 1, 2), trained in parallel on Kaggle's 2 T4 GPUs;
  - evaluation on val, the clean test and the official test: mask and box mAP50 and mAP50-95, mAP50-95 per class, mIoU (7 classes), parameters, GFLOPs, model size, then the mean ± std over the seeds;
  - versions logged in `p2_baseline_env.json`.
- Smoke-tested on the laptop (1 epoch, 3% of the data): runs end to end. YOLO26n-seg = **3.09 M parameters, 10.4 GFLOPs at 640**.

**To do**
1. Kaggle → *Datasets → New dataset* → upload `data/litter_p1_clean_balanced.zip` (Kaggle unzips it).
2. Import `kaggle/p2_baseline.ipynb` → *Add Input* = that dataset · *Accelerator* = **GPU T4 x2** · *Internet* = **On** → *Run all*.
3. Download `/kaggle/working/p2_baseline_results.zip` and put it in `results/p2/`.
4. Report: why YOLO26n (it is the size that runs on the Pi 3B+ with 1 GB of RAM; family 2 is NMS-free, which helps on an embedded board), 640 px (the tile size, and the jury measures at 640), defaults (the rules say "sans modification").
- Optional, for the +5 bonus: the same notebook with `MODEL=yolo11n-seg.pt` (family 1) gives a second family under the same conditions.

### ⏳ P3. Foundation-model contribution (30 pts) — SAM 2 labels made, training to run on Kaggle
**Done (Dec 5)**
- **Contribution:** agreement-gated SAM 2 refinement of the train masks (`p3/sam_refine.py`). SAM 2.1-tiny is prompted with the box of each annotator polygon. Its mask is kept only if IoU with the annotator ≥ 0.75 and it forms one clean piece; otherwise the annotator's polygon stays.
- **Why gated:** on 150 images, the median IoU between SAM 2 and the annotators is 0.90. SAM 2 is tighter around caps and bottles but sometimes fragments fabrics, and the val/test labels keep the annotators' style.
- **Result:** 18,294 of 19,302 train outlines refined (94.8%); 982 kept (low agreement), 26 kept (fragmented); 39 min on the RTX 3050. Labels in `data/litter_p3_sam_labels/` (zip: `data/litter_p3_sam_labels.zip`, 5.6 MB). Stats in `refine_stats.json`, examples in `refine_examples.jpg`.
- **Notebooks** (same 2 cells and settings as P2, tested on the laptop):
  - `kaggle/p3_sam.ipynb`: P3, 3 seeds. Inputs: the P1 dataset + the labels zip.
  - `kaggle/ablation_no_balancing.ipynb`: the ablation row without copy-paste balancing, 1 seed. Input: the P1 dataset.

**To do**
- Run P3 and the ablation on Kaggle, then the gain (P3 − P2), the ablation table (no balancing → + balancing → + SAM 2), mean ± std and the charts.
- Final model: the P3 settings at 80 epochs, 1 seed (for P4 and the Pi).
- Report: place the method against the state of the art (SAM-based label refinement) and explain why it suits drone images (thin and shiny objects on sand, generous hand outlines).

### P4. Test set (10 pts)
**Already done**
- Nothing in the required format yet.

**To do**
- Export the predictions as **COCO JSON with masks**, named `NomEquipe_predictions.json`. You get 5 submissions at most.
- Compute the **mIoU** on the test set.
- Ask the organisers whether they supply their own test images.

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

### P6. AI agents (optional, 10 pts)
**Already done**
- Nothing.

**To do**
- Only if you have time: an n8n workflow (or a script) that runs the seeds and ablations, logs the parameters and draws the accuracy/latency/energy Pareto curve automatically.

### P7. Report and pitch (10 pts)
**Already done**
- Notes, honest limits and the website.

**To do**
- A PDF report of 10 pages at most.
- A file listing the versions, parameters and seeds.
- The model as `.pt` and `.onnx`.
- The results of every seed.
- A 5-minute pitch on the method and the results.

### Bonuses (+15)
- **+5, several network families:** train YOLO11n-seg the same way. Your notebook already supports it.
- **+10, simulated drone mission:** reuse your edge replay mode. Slide a "flight" over a large image tile by tile, on the Pi.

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
