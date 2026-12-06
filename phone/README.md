# P5 · Android phone as the embedded board

Category in the cahier des charges: **"Ordinateur monocarte (Raspberry Pi…) ou smartphone (exécution locale)"**.
FPS: ≥10 → 6 pts · 5–10 → 4 · 2–5 → 2 · <2 → 1. Latency p95: <150 ms → 4 · 150–500 → 2 · >500 → 1. Input 640×640.

Everything runs **on the phone**. The laptop only sends the model and reads the numbers over adb.

## 0. Laptop, once (tools and env are not in git)
```bash
cd ~/Greenhakathon/phone
./get_tools.sh                                        # adb + Google's LiteRT benchmark tool -> tools/
uv venv .venv -p 3.12 && uv pip install -p .venv/bin/python "torch==2.14.1" "torchvision==0.29.2" \
    --index-url https://download.pytorch.org/whl/cpu && uv pip install -p .venv/bin/python -r req-export.in \
    "torch==2.14.1" "torchvision==0.29.2"             # CPU-only env for the exports (the converter needs torch 2.14.1)
```
The dataset is read from `../data/litter_p1` (team layout); unzip `litter_p1_clean_balanced.zip` into `data/`.

## 1. Phone, once
1. Settings → About phone → tap **Build number** 7 times (Developer options on).
2. Settings → Developer options → **USB debugging** ON, and **Wireless debugging** ON.
3. Plug the phone in by USB, accept the "Allow USB debugging" prompt, then check:
   `tools/platform-tools/adb devices` → one line ending in `device`.

## 2. Measure (laptop)
```bash
cd ~/Greenhakathon/phone
python3 phone_bench.py models/*.tflite              # CPU, 4 threads
python3 phone_bench.py models/*.tflite --gpu        # phone GPU (usually faster)
```
Output: a table + `results/*.json` and the raw logs `results/*.log`.

| Jury criterion | Where it comes from |
|---|---|
| FPS, latency p50 / p95 | LiteRT benchmark tool on the phone, 300 runs after 20 warm-up runs, 640×640 |
| RAM | peak memory footprint reported by the tool |
| Model size (MB) | the `.tflite` file |
| Params, FLOPs | trained 7-class `yolo26n-seg`: 3.09 M params, 10.4 GFLOPs at 640 (base COCO model: 3.13 M, 10.6 G) |
| Temperature, throttling | battery + hottest thermal zone; Android thermal status (0 = none) |
| Power, J/image, FPS/W | battery gauge (W idle vs W during the run) **and** USB wattmeter, see 3 |
| mAP lost after INT8 | `quant_loss.py` with the final trained model (FP32 file = same mAP as the .pt) |

The tool times the network itself (input tensor → outputs). Say so in the report: image decoding and
mask drawing are not included.

## 3. Power

**Redmi Note 10 5G (Android 13):** the instantaneous battery current is blocked, but `dumpsys battery` gives the
**charge counter** (µAh) and the voltage. Without a wattmeter, the script measures energy from it:
W = (charge used × voltage) / time, over a long idle window and a long run, **phone unplugged** (wireless debugging):

```bash
python3 phone_bench.py models/yolo26n-seg_int8.tflite --threads 4 --idle 90 --min-secs 180 --runs 300
```
`power_source` in the JSON says which method was used (`usb_wattmeter`, `battery_gauge`, `charge_counter`).
The counter moves in steps, so keep the windows long (≥ 90 s idle, ≥ 180 s run). Report it as an estimate:
the brief asks for a USB wattmeter.

Other methods:
- **Battery gauge (software):** needs the cable OUT, otherwise the phone is charging and the reading is wrong.
  Use wireless debugging: Developer options → Wireless debugging → *Pair device with pairing code*, then
  `adb pair <ip>:<pair-port>` and `adb connect <ip>:<port>`. Then unplug and run the script.
- **USB wattmeter (what the jury asks for):** phone charged to **100 %**, wattmeter between the charger and the phone.
  At 100 % the phone runs from the charger, so the wattmeter shows its real draw. Note the W at idle, then the W
  while the benchmark runs. Net W = load − idle, J/image = net W / FPS, FPS/W = FPS / load W.
  **Ask the organisers at your slot which reading they accept for a phone.**

## 4. When the trained model arrives
Export it the same way (`.venv/bin/python export_phone.py best.pt --tag final`, files land in `models/`), then rerun step 2 on `models/final_*.tflite`.
FPS and latency barely change (same architecture); then measure the mAP lost: `.venv/bin/python quant_loss.py best.pt models/final_*.tflite`.

## 5. Results so far (ablation model `abl_int8`, 6 Dec 2026, Redmi Note 10 5G, Dimensity 700)

Official measurement (benchmark tool, 300 runs, 640×640, all apps closed, phone cool):

| | Value | Jury level |
|---|---|---|
| FPS (INT8, CPU 4 threads) | **12.0** (avg 83 ms) | ≥ 10 → 6/6 |
| Latency p95 | **96–98 ms** | < 150 → 4/4 |
| Peak RAM / size | 65 MB / 3.2 MB | |
| Power (battery %, screen on; measured on the base COCO model `yolo26n-seg` INT8) | 2.88 W · 0.25 J/image · 3.96 FPS/W | estimate, USB wattmeter on the day |
| mAP lost by INT8 (mask mAP50-95, clean test, 803 img) | 0 pts (0.537 `.pt` → 0.546 INT8) | |

- MIUI "Performance" battery mode changes nothing (12.0 vs 11.9 FPS). **Closing every other app matters**: CoastEye
  running in the background pushed the benchmark from 83 to ~116 ms.
- **Heat and charging slow the phone a lot.** After 3 h of tests, on charge, 36 °C: the fast cores were capped at
  1.1–1.8 GHz (max 2.2) and the same benchmark took 111 ms instead of 83. Measure on a cool, unplugged phone.

### Accuracy – latency – energy curve
`.venv/bin/python pareto.py --prefix abl` → `results/pareto_abl.png`, `results/pareto_abl.csv` (logs in `results/pareto/`).

| Variant | MB | mask mAP50-95 | avg / p95 ms | FPS | RAM MB | J/image |
|---|---|---|---|---|---|---|
| **INT8 CPU** | 3.2 | 0.546 | **83 / 96** | **12.0** | **65** | **0.24** (measured) |
| W8A32 GPU | 3.1 | 0.546 | 109 / 117 | 9.2 | 133 | 0.32 (est.) |
| INT8 GPU | 3.2 | 0.546 | 124 / 155 | 8.1 | 156 | 0.36 (est.) |
| FP32 GPU | 10.7 | 0.543 | 129 / 141 | 7.8 | 158 | 0.37 (est.) |
| W8A32 CPU | 3.1 | 0.546 | 146 / 164 | 6.9 | 87 | 0.42 (est.) |
| FP32 CPU | 10.7 | 0.543 | 175 / 191 | 5.7 | – | 0.51 (est.) |

INT8 on the CPU wins on every axis. Power was measured once (2.88 W, base model INT8 CPU); J/image = 2.88 W × each latency.
Differences of 0.003 mAP are noise. NNAPI offers no accelerator on this phone (`nnapi-reference` only).

### CoastEye app (`app/`): from 6 to ~9 FPS
The app runs the same model live on the camera, draws masks and serves the result to a PC on `http://<phone-ip>:8080`.

| Step | Model in the app | App FPS (camera) |
|---|---|---|
| `Interpreter` API, `setNumThreads(4)` | 142 ms | ~6 |
| **`CompiledModel` API, `CpuOptions(4 threads)`** | ~100 ms | ~8–9 (phone cool) |
| + 3-stage pipeline (camera/prep · model · drawing) | | **+15 %** vs sequential, A/B on the same hot phone (7.0 vs 6.1) |

**Bug found:** with LiteRT 1.4.2 and 2.4.1, the `Interpreter` API ran the model on **one thread** whatever
`setNumThreads` said (no worker threads in `/proc/<pid>/task`; the benchmark with `--num_threads=1` gives 138 ms,
same as the app). Tests that ruled out the other causes: camera off (still 142 ms), thread priority (−3 ms),
thread count 2–8 (no change). The new `CompiledModel` API honours the thread count.

The gap left vs the benchmark (~100 vs 83 ms) is the copy of the input and outputs through the API on every frame.
In the report give both numbers: **model 12 FPS (benchmark)**, **full app ~8–9 FPS** with camera, masks and web server.

App controls: tap the top text = threads 2/4/6/8 · long press on it = pipeline on/off ·
middle button = camera / drone images · long press on it = in-app benchmark, camera off.
Build: `app/build_app.sh [model.tflite]`. MIUI blocks `adb install`: push the APK to `/sdcard/Download` and install it
from the file manager.
