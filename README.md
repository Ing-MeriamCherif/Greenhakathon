<p align="center">
  <img src="reports/slides/assets/coasteye-icon.svg" alt="CoastEye logo" width="128">
</p>

<h1 align="center">CoastEye</h1>

<p align="center">
  <b>Beach litter, mapped from the sky, computed on a phone.</b><br>
  Greenathon 1.0 · Coastal-FoundationSeg track · team Karaxis
</p>

---

CoastEye segments beach litter in drone images. It uses the TUN-MED-MAR-UAV-LITTER dataset (7 classes).
A foundation model (SAM 2) improves the training labels, and the final model (YOLO26n-seg, 3.2 MB in INT8) runs offline on an Android phone at 12 FPS.

- The challenge brief is in `cahier de charges/`.
- The plan, part by part, is in `changes.md`.
- Every number and what it tells us is in **`results.md`**. Every number in this README comes from there.

## Pipeline

```
   +--------------------------------------------------------------+
   |  TUN-MED-MAR-UAV-LITTER  - 9,539 drone tiles, 20,767 objects |
   |  7 classes: Plastic, Metal, Glass, Cardboard, Fabrics,       |
   |  Wood, Other                                                 |
   +------------------------------+-------------------------------+
                                  |
                                  v
   +--------------------------------------------------------------+
   |  P1  DATA PREPARATION                                 p1/    |
   |  leakage gate: 1,423 / 1,440 official test tiles share a     |
   |  photo with train  ->  clean split 5,894 / 814 / 803         |
   |  copy-paste balancing (train only): class ratio 9.5 -> 3.0   |
   +------------------------------+-------------------------------+
                                  |
              +-------------------+--------------------+
              v                                        v
   +------------------------------+     +------------------------------+
   |  P2  BASELINE        kaggle/ |     |  P3  FOUNDATION MODEL   p3/  |
   |  YOLO26n-seg, no SAM 2       |     |  SAM 2 refines the masks     |
   |  mask mAP50-95 0.552 +-0.007 |     |  (gated pseudo-labels)       |
   |                              |     |  pre-train on them, then     |
   |                              |     |  fine-tune on annotator masks|
   +------------------------------+     +--------------+---------------+
                                                       |
                                                       v
                                  +----------------------------------------+
                                  |  FINAL MODEL = P3 final, YOLO26n-seg   |
                                  |  mAP50-95 0.554 +-0.012, mIoU 0.621    |
                                  |  +1.4 pts vs same-budget control       |
                                  +---+----------------+---------------+---+
                                      |                |               |
                   +------------------+                |               +------------------+
                   v                                   v                                  v
   +-------------------------------+  +-------------------------------+  +-------------------------------+
   |  P4  PREDICTIONS        p4/   |  |  P5  ON THE BOARD   phone/ p5/|  |  P6  SCIENTIFIC AGENT    p6/  |
   |  COCO JSON, pycocotools       |  |  LiteRT INT8 on a Redmi Note  |  |  LangGraph + Groq LLM         |
   |  clean test 0.522 / mIoU 0.608|  |  10 5G: 12.1 FPS, p95 94.3 ms |  |  plans and runs the deployment|
   |  official   0.704 / mIoU 0.772|  |  65 MB RAM, 0.25 J/image      |  |  experiments, builds tables + |
   |                               |  |  CoastEye Android app; Pi kit |  |  accuracy-latency-energy chart|
   +-------------------------------+  +---------------+---------------+  +-------------------------------+
                                                      |
                                                      v
                       +--------------------------------------------------------------+
                       |  BONUS  SIMULATED DRONE MISSION                sim/  web/    |
                       |  simulated quadcopter over a beach of held-out test tiles    |
                       |  -> tiles -> real model on a board -> geo-referenced litter  |
                       |  map -> scored vs ground truth: F1 0.83, geo error 0.42 m    |
                       +------------------------------+-------------------------------+
                                                      |
                                                      v
                       +--------------------------------------------------------------+
                       |  P7  COMMUNICATION                              reports/     |
                       |  report (LaTeX, FR) . pitch deck (HTML + PPTX) . 60 s video  |
                       |  story website + operator console (Next.js)       web/       |
                       +--------------------------------------------------------------+
```

## Results

| Step | What | Result (clean test, 803 tiles) |
|---|---|---|
| P1 | Leakage-free split + copy-paste balancing | balancing adds **+2.2 pts** mask mAP50-95 |
| P2 | YOLO26n-seg baseline, 3 seeds | mask mAP50-95 **0.552 ± 0.007** |
| P3 | SAM 2 pre-training → fine-tune, 3 seeds | mask mAP50-95 **0.554 ± 0.012**, mIoU **0.621 ± 0.011**, +1.4 vs control |
| P4 | COCO predictions scored with pycocotools | **0.522** / mIoU 0.608 (official leaky test: 0.704 / 0.772) |
| P5 | Phone, LiteRT INT8 | **12.1 FPS**, p50 / p95 81.5 / **94.3 ms**, 65 MB RAM, 3.2 MB model, 2.95 W → 0.25 J/image; INT8 loses nothing measurable |
| P6 | LangGraph agent | recorded runs in `p6/runs/` (with and without the LLM) |
| Bonus | Multi-architecture comparison | YOLO26n **0.559** · YOLO11n 0.546 · YOLO12n 0.519 |
| Bonus | Simulated drone mission | F1 **0.83**, geolocation error **0.42 m** |

## Repository layout

```
p1/                  split, leakage gate, copy-paste balancing, checks
p2/                  baseline and control: result summaries, training curves
p3/                  SAM 2 label refinement, ablation, P3 result summaries
p4/                  YOLO -> COCO conversion, predictions, pycocotools evaluation
p5/                  Raspberry Pi: export, numpy-only inference, benchmark, live camera
phone/               Android: exports, LiteRT benchmark, energy, CoastEye app (phone/app)
p6/                  LangGraph scientific agent and its recorded runs
sim/                 simulated drone mission: flight, camera, board link, map, scoring
web/                 Next.js story site, operator console, mission tab, board page
multiarch/           bonus: YOLO11n / YOLO26n / YOLO12n comparison
kaggle/              training notebooks and the shared training script
labeling/            SAM 2 segmentation helpers
reports/rapport/     technical report (LaTeX, French) + PDF
reports/slides/      pitch deck (HTML + PDF, PPTX + generator)
reports/video/       60 s demo video (black and green) + how it is built
research_notes/      background reading
changes.md           plan and progress, P1 to P7
results.md           every result and what it means
```

## Quick start

```bash
# Python side (training tools, evaluation, simulator)
python -m venv .venv && .venv/bin/pip install ultralytics==8.4.227 onnx onnxslim onnxruntime

# Rebuild the clean dataset from the official one (put it in dataset-hackathon-official-yolo-26/)
#   -> see reports/p1/P1_summary.md and p1/

# Score COCO predictions                     -> p4/ (eval_coco.py)
# Run the model on the phone                 -> phone/README.md
# Run the model on a Raspberry Pi            -> p5/README.md
# Run the agent                              -> p6/README.md

# Simulated mission
.venv/bin/python -m sim.field data/litter_p1 data/sim_field
cd web && npm install && npm run build:static && cd ..
.venv/bin/python -m sim.server              # http://localhost:8765/console/  (tab "Mission · sim")
.venv/bin/python -m pytest sim/tests -q

# Website and console
cd web && npm install && npm run build && npm run start     # http://localhost:3000
```

## Data and weights

Datasets, archives, model weights and build outputs are not in git (see `.gitignore`):
- the official dataset goes in `dataset-hackathon-official-yolo-26/`;
- `p1/*.py` rebuilds `data/litter_p1/`, and `p3/sam_refine.py` rebuilds the refined labels;
- training runs on Kaggle from zips of those folders (`kaggle/README.md`);
- the final model is **P3 final, seed 0** (`best.pt` from `kaggle/p3_finetune.ipynb`), exported with `p5/export.py` or `phone/export_phone.py`;
- `web/public/ort/` is copied from `node_modules` by `web/scripts/copy-ort.mjs` before each build;
- video frames and intermediate clips are rebuilt with `reports/video/work/build_video.sh` (`reports/video/README.md`).

## Credits

Dataset: TUN-MED-MAR-UAV-LITTER (CC BY-NC 4.0). Built for Greenathon 1.0 by team Karaxis.
