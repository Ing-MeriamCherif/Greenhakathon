# Changes needed: Coastal-FoundationSeg (from the cahier des charges)

Your work fits the challenge only partly. The challenge is **litter segmentation only**: the final model's mask mAP and its performance on the board are what score. Your litter detector (YOLO26s-seg) is the part that counts. Most of the coast, Posidonia and satellite work is outside what the jury scores.

## Step by step

### P1. Dataset (5 pts)
**Already done**
- The dataset is on disk: 2,946 training images and 179 test images, 7 classes.
- On Kaggle, training and validation were split by source photo, so tiles from one photo never end up on both sides. The 179 test images were held back as unseen.

**To do**
- **Balancing is mandatory and you haven't done it.** The classes are very uneven: Plastic has 1,549 objects, Metal 73, Glass 175, Cardboard 187. Add oversampling or copy-paste of the rare classes, or class weights. Show the class counts before and after, and train only on the balanced set.
- **Check the source.** Your copy comes from the Roboflow project `rabie1996/base-kqfkj` v4, but the official link in the PDF is `anas-aouadi-28tuc/...`. Confirm they are the same images.
- **Mask check (1 pt).** Add a few images with the masks drawn on top.

### P2. Baseline (5 pts)
**Already done**
- YOLO26s-seg (family 2), trained without any foundation model: mask mAP50 0.834, mask mAP50-95 0.678 on the test set.

**To do**
- Retrain it on the **balanced** dataset. That retrained model is your official baseline.
- Write one line explaining why you chose this network, its size and its settings.

### P3. Foundation-model contribution (30 pts, the biggest part)
**Already done (but on the wrong task)**
- SAM2 and DINOv2 are already set up and working, in `labeling/scripts/sam_segments.py` and `drone_autolabel.py`.
- You used them for the sand/rock/Posidonia labels, which the jury doesn't score.

**To do**
- Point them at the **litter** instead. Some options:
  - SAM2 refines the dataset's rough polygons into sharper masks.
  - Grounding DINO plus SAM2 pseudo-label litter the dataset missed. Your own README notes that unlabelled litter stays as background.
  - Distil DINOv2 into the YOLO backbone.
- Then build:
  - an ablation table: baseline, then baseline + each contribution;
  - **3 to 5 seeds**, with mean and standard deviation;
  - a short argument for why this suits drone images (tiny objects, so the P2 head or SAHI tiling).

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
- **Sentinel-2 meadow model**: completely off-topic.
- **Coast segmentation and PosidoniaGuard** (MACHINE/HUMAN/PROTECT zones, GeoJSON): not scored. At most one "impact" slide at the end of the pitch.
- **Business pitch** (hotels, NeptuTherm, investors): the jury scores method and results.
- **3D website sections** (Atlas, Descent, Paradox…): freeze them. Keep only the Live · Pi console for the demo.

## Order of work
1. Balance the data, then retrain the baseline on Kaggle (YOLO26n and s).
2. Train the SAM2 or Grounding DINO contribution, with 3 seeds.
3. Export the COCO JSON, then submit.
4. Do the INT8 NCNN export at 640 and benchmark on the Pi with the wattmeter.
5. Write the report and prepare the pitch.
