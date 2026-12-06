# P5 — Embedded deployment on an Android phone: results and method

Team Karaxis · Greenathon 1.0 "Coastal-FoundationSeg" · 6 Dec 2026.
Everything below was measured; estimates are labelled as such. Raw files are in `phone/results/`.

## 1. Results against the jury grid (30 pts)

Board: **Redmi Note 10 5G** (Xiaomi M2103K19G, MediaTek Dimensity 700 / MT6833: 2 fast + 6 slow cores,
3.6 GB RAM, Android 13). Grid category "ordinateur monocarte ou smartphone (exécution locale)".
Model: **P3 final, seed 0** (YOLO26n-seg, 7 classes), exported to **INT8 LiteRT (TensorFlow Lite)**, run on the phone CPU with 4 threads, 640×640.

| Criterion | Points | Our result | Expected level |
|---|---|---|---|
| Successful export | 3 | `.pt` → LiteRT FP32 / W8A32 / **INT8** `.tflite`, all checked on the test set | 3 |
| Runs on the board | 3 | Google's LiteRT benchmark tool **and** our own Android app (CoastEye), fully offline | 3 |
| FPS (smartphone: ≥ 10 → 6) | 6 | **11.6–12.1 FPS** (mean latency 82–86 ms) | 6 |
| Latency p95 (< 150 ms → 4) | 4 | **94–107 ms** | 4 |
| RAM + model size | 3 | peak **65 MB** RAM · **3.2 MB** model | 3 |
| Energy (USB wattmeter) | 5 | **2.95 W · 0.25 J/image · 4.0 FPS/W**, battery method, 22 min (no wattmeter: estimate ±15–20 %) | partial without wattmeter |
| Temperature / throttling | 2 | Thermal status 0 in every official run; **11.8 FPS held over 22 min** of non-stop inference | 2 |
| Accuracy kept after quantization | 2 | INT8 loses **0 pts** (0.549 vs 0.546 mask mAP50-95; pycocotools 0.521 vs 0.522) | 2 |
| FLOPs / params | 2 | **10.4 GFLOPs**, **3.09 M** params (2.7 M fused) | 2 |

The FPS and latency ranges cover all our official runs of the final INT8 model:
12.1 FPS / p95 94 ms (cool phone, 300 runs), 11.7 FPS / p95 99 ms (unplugged), 11.6 FPS / p95 107 ms (on charge).

## 2. What we did, step by step

### 2.1 Choosing the board
- The team first tried a **Raspberry Pi 3B+**: 0.5 images/s on the full pipeline (2 s per image), held at 600 MHz by a weak supply; about 1 image/s expected with a proper supply. See the P5 Pi section of `results.md`.
- We moved to an **Android phone**: same grid category, much faster CPU, and camera, screen, battery and Wi-Fi built in, which is what a drone payload needs.
- Phone vs Pi on the full pipeline (camera image → masks drawn): **8.3–10 FPS vs 0.5 FPS**, about 8–16× faster depending on the Pi's supply.

### 2.2 Export and quantization (`export_phone.py`)
- `.pt` → LiteRT `.tflite` at 640×640 with Ultralytics' LiteRT export, in a separate CPU-only Python env (the converter needs torch 2.14.1).
- Three precisions:
  - **FP32**: 10.7 MB;
  - **W8A32** (int8 weights, float activations): 3.1 MB;
  - **INT8** (int8 weights and activations): 3.2 MB, **calibrated on 25 % of the validation images, never on test images**.

### 2.3 Accuracy after export (`quant_loss.py`, and the team's `p4/` scripts)
Clean test split, 803 tiles that share no source photo with training.

| File | Size | mask mAP50-95 (Ultralytics) | mask mAP50-95 (pycocotools) | mIoU (conf 0.5) |
|---|---|---|---|---|
| `best.pt` | 6.3 MB | 0.546 | 0.522 | 0.608 |
| FP32 `.tflite` | 10.7 MB | 0.552 | – | – |
| W8A32 `.tflite` | 3.1 MB | 0.548 | – | – |
| **INT8 `.tflite`** | **3.2 MB** | **0.549** | **0.521** | **0.602** |

- The `.pt` numbers match the team's P3 (0.546) and P4 (0.522 / 0.608) results, so the evaluation is the same.
- INT8 changes the score by +0.3 pts (Ultralytics) / −0.1 pt (pycocotools), within the seed noise (std 0.007–0.012). **No measurable loss.**
- Files: `results/quant_loss_final.json`, `results/coco/`.

### 2.4 Speed, latency, RAM, temperature (`phone_bench.py`)
- **Tool:** Google's official LiteRT `benchmark_model`, pushed to the phone and driven over adb from the laptop.
- **Protocol:** 640×640, 20 warm-up runs then 300 timed runs, CPU 4 threads.
- **Conditions:** all other apps closed, phone cool.
- **What it times:** the network (input tensor → outputs), not image decoding or mask drawing. The app numbers in 2.7 include those.
- **Also recorded:** peak RAM, model size, CPU / battery temperatures, Android thermal status, whether the phone was charging.
- File: `results/final_int8_cpu4t.json`.

What we learned while measuring:

| Test | Result |
|---|---|
| MIUI "Performance" battery mode | no effect (12.0 vs 11.9 FPS) |
| Another app open in the background | latency 83 → ~116 ms: **close every app before measuring** |
| Phone hot after 3 h of tests and on charge (36 °C) | fast cores capped at 1.1–1.8 GHz instead of 2.2; the same benchmark took 111 ms instead of 83 |
| Number of CPU threads (benchmark, fast cores only) | 2 threads on the 2 fast cores ≈ 4 threads on all cores; 4 threads on 2 cores = 1 s per image (oversubscription) |
| NNAPI (Android's AI-accelerator interface) | only its CPU reference is available: **no usable AI accelerator** on this phone |

### 2.5 Accuracy – latency – energy curve (`pareto.py`)
Every precision × CPU / GPU, measured on the phone. Plot: `results/pareto_final.png`, table: `results/pareto_final.csv`.

| Variant | Size | mask mAP50-95 | mean / p95 latency | FPS | Peak RAM | J/image |
|---|---|---|---|---|---|---|
| **INT8 CPU** | 3.2 MB | 0.549 | **82 / 94 ms** | **12.1** | **65 MB** | **0.24** (measured) |
| FP32 GPU | 10.7 MB | 0.552 | 138 / 142 ms | 7.2 | 158 MB | 0.41 |
| W8A32 GPU | 3.1 MB | 0.548 | 139 / 142 ms | 7.2 | 153 MB | 0.41 |
| W8A32 CPU | 3.1 MB | 0.548 | 145 / 165 ms | 6.9 | 87 MB | 0.43 |
| INT8 GPU | 3.2 MB | 0.549 | 155 / 160 ms | 6.4 | 157 MB | 0.46 |
| FP32 CPU | 10.7 MB | 0.552 | 180 / 185 ms | 5.6 | 96 MB | 0.53 |

- **INT8 on the CPU wins on every axis:**
  - same accuracy within noise;
  - 1.7× faster than any other variant, and the only one above 10 FPS;
  - least memory and least energy.
- The phone GPU is slower than the CPU for this small model.
- Energy: measured for INT8 CPU; for the other variants it is 2.95 W × their latency (only a wattmeter can measure each one).

### 2.6 Energy without a USB wattmeter (`energy_long.py`)
- **The problem:** this phone hides its instantaneous battery current, so the usual software reading is not possible.
- **The method:**
  - run the model non-stop on the battery (phone unplugged, adb over Wi-Fi, screen on);
  - timestamp every 1 % drop of the battery level;
  - compute E = battery % used × capacity (4,878 mAh, learned by Android) × 3.6 × mean voltage, between the first and the last step.
- **Final model result:**
  - 15,000 images in 22 min (11.8 FPS average);
  - battery 60 % → 55 %, over 916 s between 5 steps at 3.84 V;
  - **2.95 W → 0.25 J/image → 4.0 FPS/W**.
- **It repeats:** the base COCO model, measured the same way, gave 2.88 W, 0.25 J/image.
- **Limits:**
  - it is the power of the whole phone (screen on at low brightness, Wi-Fi on), not of the model alone;
  - the 1 % steps give about ±15–20 %.
- The jury's grid asks for a USB wattmeter. `phone_bench.py --watts-idle X --watts-load Y` takes its readings when one is available.
- File: `results/energy_final_int8_cpu4t.json`.

### 2.7 CoastEye, the live app on the phone (`app/`)
**What it does:**
- Android app (Java, CameraX, LiteRT, NanoHTTPD).
- Back camera → model → masks, boxes and counts per class on screen, **100 % on the phone, offline**.
- A PC on the same Wi-Fi watches the result at `http://<phone-ip>:8080`: the image plus the counts as JSON.
- An "Images drone" mode replays 16 drone tiles from the test set, for a demo without a drone.

**Bug found and fixed: from 6 to ~10 FPS.**

| Version | Model in the app | Full pipeline |
|---|---|---|
| `Interpreter` API, `setNumThreads(4)` | 142 ms | ~6 FPS |
| `CompiledModel` API, `CpuOptions(4 threads)` | ~95–105 ms | **8.3–9.2 FPS** (in-app benchmark, camera off) |
| + 3-stage pipeline (prepare / model / draw in parallel) | | **+15 %** vs sequential (A/B on the same phone) |
| Seen from the laptop, phone cool | 82–89 ms | **~10 FPS** (screen recording of the web view) |

How we found the bug:
- the app was ~2× slower than the benchmark, whatever the thread setting;
- `/proc/<pid>/task` showed **no inference worker threads**;
- the benchmark with `--num_threads=1` gave 138 ms, the same as the app;
- other causes ruled out: camera off (still 142 ms), higher thread priority (−3 ms), 2 to 8 threads (no change);
- through the old `Interpreter` API (LiteRT 1.4.2 and 2.4.1), the thread setting was ignored on this phone. The newer `CompiledModel` API honours it.

**What is left:**
- the app is still ~15 ms slower than the benchmark, because input and outputs are copied through the API on every frame;
- the FPS shown varies with the number of objects, since more masks means more drawing.

### 2.8 Demo material
- `results/demo_coasteye_laptop.mp4` (not in git, 1.5 MB): 60 s screen recording **of the laptop** showing the phone's web view at ~10 FPS.
  We recorded the laptop because recording the phone's own screen slows the phone down (5.7–6.7 FPS shown).

## 3. Honest limits
- **Energy** is a battery estimate (±15–20 %), not a USB-wattmeter reading.
- **Benchmark FPS (12) vs app FPS (~9–10):**
  - the benchmark times the network only;
  - the app adds the camera, mask drawing and the web server.
  Both numbers are reported.
- **Heat and charging** slow the phone by up to 30–50 %. Official runs must be done on a cool, unplugged phone with no other app open.
- **The live camera is indoors and close up,** not on a drone. The "Images drone" mode replays real drone tiles from the test set.

## 4. Reproduce
Commands to copy and paste: `phone/COMMANDES.txt` (French). Slot checklist: `phone/CHECKLIST_CRENEAU.md`.
```bash
cd ~/Greenhakathon/phone
.venv/bin/python export_phone.py models/final_best.pt --tag final                      # export (needs ../p3/best.zip as models/final_best.pt)
.venv/bin/python quant_loss.py models/final_best.pt models/final_*.tflite               # accuracy after export
python3 phone_bench.py models/final_int8.tflite --threads 4                              # speed, latency, RAM, temperature
python3 energy_long.py models/final_int8.tflite --serial <phone-ip>:5555                # energy, battery method, ~23 min
.venv/bin/python pareto.py                                                               # accuracy-latency-energy curve
app/build_app.sh ../models/final_int8.tflite                                             # CoastEye APK
```
