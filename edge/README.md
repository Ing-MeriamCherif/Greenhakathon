# CoastEye edge: the pipeline on the Raspberry Pi

`coasteye_edge.py` runs the whole CoastEye pipeline on the board itself, with no GPU and no cloud:
camera → coast map (DINOv2 + head) → litter (YOLO26s-seg) → PosidoniaGuard decisions.
It streams results to the web console's **Live · Pi** tab and can draw its own overlay on an HDMI screen.

## Files

| File | What it does |
|---|---|
| `coasteye_edge.py` | The server: camera/replay input, live inference, event stream, vitals, `/api/analyze`, HDMI view |
| `bench.py` | Measures ms per model and peak memory on this board, to choose the settings |
| `sync_to_pi.sh` | Copies code, weights, the DINOv2 cache, the replay frames and the static site to the Pi |
| `coasteye-edge.service` | Starts it on boot (systemd user service), capped at 880 MB |
| `requirements-pi.txt` | Python packages for the Pi |
| `export/litter_yolo26s-seg_ncnn_model` | YOLO exported to NCNN at 416 px (same accuracy as PyTorch on the test set) |

## 1. Prepare the Pi (once)

On the Pi (64-bit Raspberry Pi OS, user `berry`):

```bash
sudo apt update && sudo apt install -y python3-venv python3-picamera2 rsync
python3 -m venv --system-site-packages ~/coasteye-venv     # system packages = Picamera2 from apt
~/coasteye-venv/bin/pip install --upgrade pip
```

**Power first.** `vcgencmd get_throttled` must print `throttled=0x0` while the Pi is busy.
Your board reported `0x50005` (under-voltage now and since boot). Use the official 5.1 V / 2.5 A supply.

## 2. Copy everything from the laptop

```bash
cd web && npm run build:static && cd ..        # static site -> web/out (optional: the Pi can serve the console)
edge/sync_to_pi.sh berry@jmalpi.local           # or berry@<the Pi's IP>
```

Then on the Pi:

```bash
~/coasteye-venv/bin/pip install -r ~/coasteye/edge/requirements-pi.txt
cd ~/coasteye/edge && ~/coasteye-venv/bin/python bench.py --quick     # check speed and memory on the real board
```

## 3. Run it

```bash
cd ~/coasteye/edge
# USB webcam + replay of the 30 test frames, Pi speed preset, NCNN litter model, serve the console too:
~/coasteye-venv/bin/python coasteye_edge.py --camera 0 --replay ../web/public/data/drone --pi \
    --yolo export/litter_yolo26s-seg_ncnn_model --site ../web/out
# Pi camera module instead of USB:  --camera picam
# Fullscreen overlay on the HDMI screen (run from the Pi's desktop session):  add --display
```

Open the console:
- served by the Pi: `http://jmalpi.local:8000/console`, then the **Live · Pi** tab (it connects to the same address);
- or from the laptop's own copy of the site: `http://localhost:3000/console` → Live · Pi → set the address to `http://jmalpi.local:8000`.

If `jmalpi.local` does not resolve on the phone hotspot, use the Pi's IP (`hostname -I` on the Pi).

### Settings

| Flag | Default | `--pi` preset | Effect |
|---|---|---|---|
| `--coast-size` | 644 | 364 | DINOv2 input. mIoU 0.883 at 644, 0.859 at 448, 0.827 at 364 |
| `--coast-every` | 1 | 3 | Coast map every N frames; reused in between (the coastline barely moves) |
| `--imgsz` | 640 | 416 | YOLO input. F1 0.88 at both 640 and 416 on the 179 test tiles |
| `--conf` | 0.55 | 0.55 | Litter threshold: precision 0.89, recall 0.86 at 640 px |
| `--threads` | all | 4 | CPU threads |
| `--sure` / `--no-smooth` | 0.75 | | Live smoothing: an item is shown if it is above 0.75, or seen again in the last 2 frames |

All accuracy numbers above were measured on frames neither model trained on.

Measured with `bench.py --quick` pinned to 4 cores of the laptop (Intel i5-13420H): coast 324 ms at 364 px,
YOLO about 130 ms at 416 px, peak memory 0.75–1.05 GB (the laptop's CUDA build of torch is heavier than the Pi's CPU build).
A Pi 3B+ core is roughly 15–25× slower, so expect **about 5–8 s per coast map and 2–3 s per YOLO pass**, i.e. one
analysed frame every 4–5 s with the preset (the camera video itself stays smooth). These are estimates: run
`bench.py` on the Pi. The next speed step is the distilled small coast model (target: under 0.5 s on the Pi).

### API

| Endpoint | |
|---|---|
| `GET /api/info` | board, CPU, models, settings |
| `GET /api/status` | CPU per core, RAM, SoC temperature, `vcgencmd get_throttled`, fps, ms per step |
| `GET /api/events` | Server-Sent Events: `status` every second, `result` after every analysed frame |
| `GET /api/stream` / `/api/annotated` | raw camera / board-drawn overlay, MJPEG |
| `GET /api/frame/N.jpg`, `/api/coast/N.png` | the exact frame and coast map of result N |
| `POST /api/analyze` | body = image file → full pipeline result |
| `POST /api/mode` `{"mode":"camera"\|"replay"\|"pause"}`, `POST /api/next`, `POST /api/snapshot` | controls |

HDMI window keys: `m` camera/replay, `n` next replay frame, `s` snapshot, `c` coast layer on/off, `q` quit.

## 4. The pitch demo

1. **Prints under the camera (live).** A4/A3 matte prints of the test frames, camera on a stand, your own lamp.
   The console shows the overlay, the decisions and the board's vitals: `jmalpi`, Cortex-A53, 4 cores, 905 MiB.
2. **A juror picks a frame** in the gallery under the viewer. The board analyses it and the result appears with
   "Computed on jmalpi · X s on board". Toggle **Ground truth** to compare with the hand-drawn outlines.
3. **Cut the Wi-Fi.** The console turns to *Board offline · last frame hh:mm:ss* and freezes. The HDMI screen on
   the Pi (`--display`) keeps detecting. Nothing could have been computed on the laptop.
4. Keep a screen recording of a full run as a backup.

## Troubleshooting

- **Slow or freezing:** check `throttled` in the Vitals card. Anything other than `0x0` is a power problem.
- **Memory:** the Vitals card shows RAM and swap. If swap climbs, use `--coast-size 308` or close the desktop browser on the Pi.
- **Hot:** the 3B+ slows itself down from 60 °C. A heatsink or small fan keeps it at full speed.
- **No camera:** `ls /dev/video*` for USB; `rpicam-hello` for the camera module.
