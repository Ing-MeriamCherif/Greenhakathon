# Simulated drone survey mission (bonus +10)

> Cahier des charges bonus: *"Expérimentation UAV par simulation : test du modèle dans une mission de drone simulée,
> proche d'une expérimentation réelle."*

We have no drone, so we simulate everything around the model and keep the model itself real. A ground station flies
a simulated quadcopter over a beach made from **held-out drone photos**. The drone takes photos and streams 640 px tiles
to a **real board** (an Android phone running our final model in its browser). The station then turns the board's answers into a
geo-referenced litter map and scores that map against ground truth.

```
 ground station (laptop)                                      board (Android phone, in the loop)
 ┌──────────────────────────────────────────────┐   tiles   ┌──────────────────────────────────┐
 │ flight sim → camera render → 18 tiles/photo  │ ────────▶ │ /board/ page: onnxruntime-web    │
 │ GNSS / baro / compass noise, wind, battery   │  WebSocket│ YOLO26n-seg (P3 final, SHA-256   │
 │ co-registration → map builder → scoring      │ ◀──────── │ checked), masks + boxes + timing │
 │ /console/ → Mission · sim tab: 3D, map, report│   masks   └──────────────────────────────────┘
 └──────────────────────────────────────────────┘
```

## What makes it close to a real experiment

| Real mission | Simulated here |
|---|---|
| Survey site | `sim/field.py` builds a 44.8 × 22.4 m beach from 98 distinct **test** tiles (14 × 7, 5 mm/px), with 155 ground-truth items. No training image is used. |
| Flight plan | Lawnmower lines from altitude, camera FOV and overlaps; distance-triggered photos; home point; return-to-home on low battery (`sim/plan.py`). |
| Flight | Point-mass quadcopter with speed, acceleration and yaw-rate limits and a cross-track controller. Wind with gusts; battery drain from hover power (`sim/flight.py`). |
| Sensors | GNSS error as a slow random walk (σ 0.35 m, or RTK 2 cm), barometer and compass errors. The camera sees the **true** pose, but the station only knows the **estimated** pose. |
| Camera | 3840 × 1920, 82° HFOV, nadir. Optional realism: motion blur at the flight speed, exposure, sensor noise, JPEG (`sim/camera.py`). |
| Onboard computer | The phone runs every tile. The flight speed adapts to the board: when the buffer is full the drone slows or holds (`adaptive`), or it drops photos (`drop`). |
| Geo-referencing | Masks are projected to the ground with the estimated pose and corrected by image co-registration (ORB + RANSAC on the mosaic), as photogrammetry would do. Duplicates across photos are merged (`sim/geo.py`, `sim/register.py`). |
| Evaluation | Each map item is matched to ground truth within 3σ_GNSS + 0.25 m. We report recall, precision, F1, class accuracy, geolocation error, coverage and the speed the board can sustain (`sim/score.py`). |
| Outputs | `items.geojson` (WGS84, site at Monastir), `items.csv`, `mosaic.jpg`, `telemetry.jsonl`, `events.jsonl`, `summary.json` per run. |

## Run it

```bash
# 1. once: the field (from the P1 test split) and the deploy model (p5/export.py)
.venv/bin/python -m sim.field data/litter_p1 data/sim_field
# 2. the web console (static export, served by the station)
cd web && npm install && npm run build:static && cd ..
# 3. the ground station
.venv/bin/python -m sim.server            # → http://localhost:8765/console/ , tab « Mission · sim »
```

**Phone as the board** (Android, USB debugging on):

```bash
adb reverse tcp:8765 tcp:8765             # the phone's localhost:8765 is now the station
```

Then open **http://localhost:8765/board/** in Chrome on the phone and tap **Start**. This must be `localhost`: it is a secure
origin, so the browser allows the SHA-256 check and multi-threaded WebAssembly. The page downloads the station's model,
checks its hash, compiles it and connects. The console shows the phone as *Connected*.

Without a phone: `python -m sim.board_worker --station http://<station>:8765 --download` makes any Linux machine (a Pi,
Termux, a laptop) the board. Use the console's **Station reference** board for rehearsal only, because reports mark it as *NOT the board*.

**Fly:** in the console, open the **Mission · sim** tab and set the plan (altitude, speed, overlaps, wind, GNSS/RTK, policy). Click **Preflight check** (to measure the
board's speed) and then **Take off**. The report appears when the drone has landed and the board has finished.

**Check that the phone computes the same thing as Python:**

```bash
curl -X POST localhost:8765/api/parity -H 'content-type: application/json' -d '{"n":12}'
```

This sends the same field tiles to the board and to the Python reference and compares detections and mask IoU.

## Results (Dec 6, final model P3 seed 0, default plan: 11 m / 5 mm/px, 3 m/s, overlaps 0.25, wind 4 m/s, GNSS ±0.35 m)

| Board | Tiles | Latency p50 | Recall | Precision | F1 | Class acc. | Geo error mean / p95 | Photos dropped |
|---|---|---|---|---|---|---|---|---|
| Laptop worker (onnxruntime, 4 threads) | 216 | 111 ms | 0.916 | 0.759 | 0.830 | 0.711 | 0.42 / 0.76 m | 0 / 12 |
| Browser board on the laptop (onnxruntime-web WASM, 4 threads; same page as the phone) | 216 | 205 ms | 0.901 | 0.712 | 0.795 | 0.691 | 0.32 / 0.67 m | 0 / 12 |

- **Parity:** the browser board (onnxruntime-web, WASM SIMD, 4 threads, headless Chromium) matches the Python reference
  on 12 field tiles: 11/11 detections, mask IoU 1.00, score difference 0.000, at 214 ms per tile.
- **Co-registration** corrected 11 of 12 photos. With raw GNSS poses, drift split one object into several map items and
  precision was 0.46. Shape-aligned merging raised it to 0.64, and co-registration on top of that raised it to 0.73–0.77.
- **Sustainable speed:** at 111 ms per tile the board keeps up to 3.7 m/s with no photo dropped. A slower phone makes the
  drone slow down (`adaptive`) or drop photos (`drop`), and the report shows which.
- With the slower browser board (205 ms/tile), the drone slowed itself to 1.6–1.9 m/s and still dropped no photo (flight 84 s instead of 73 s).
- Phone numbers: fill in after the jury run (model, latency p50/p95, sustainable speed, F1).

## Assumptions and limits

- The ground is flat and the camera is nadir with no lens distortion. The field is a mosaic of 640 px tiles, so the seams between tiles are visible.
- 5 mm/px at 11 m assumes our camera model. The model was trained on tiles of about that resolution. Flying higher
  makes objects smaller than in training, and recall falls (try 15 m in the console).
- Ground truth is the hand annotation of the test tiles. Litter that is not annotated counts as a false positive.

## Files

`config.py` (camera, drone, sensors, mission parameters) · `field.py` · `plan.py` · `flight.py` · `camera.py` ·
`register.py` · `geo.py` · `score.py` · `board.py` (board protocol, parity) · `mission.py` (mission loop) · `server.py`
(FastAPI station) · `board_worker.py` · `tests/test_sim.py` (`.venv/bin/python -m pytest sim/tests -q`).
Web: `web/src/components/mission/` (the Mission · sim tab of the operator console, 3D scene) and `web/src/components/board/` (phone board, the JS port of
`p5/litter_infer.py`).
