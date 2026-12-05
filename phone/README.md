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
| Params, FLOPs | `yolo26n-seg`: 3.13 M params, 10.6 GFLOPs at 640 (same for the trained model) |
| Temperature, throttling | battery + hottest thermal zone; Android thermal status (0 = none) |
| Power, J/image, FPS/W | battery gauge (W idle vs W during the run) **and** USB wattmeter, see 3 |
| mAP lost after INT8 | `quant_loss.py` with the final trained model (FP32 file = same mAP as the .pt) |

The tool times the network itself (input tensor → outputs). Say so in the report: image decoding and
mask drawing are not included.

## 3. Power: two readings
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
