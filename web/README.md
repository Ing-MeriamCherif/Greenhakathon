# CoastEye — web

The story site and operator console for CoastEye (Greenathon 1.0). Next.js 16 · React 19 · three.js (React Three Fiber) · Motion · Lenis · Tailwind 4.

Everything shown is **real model output**, exported from `../models` — no mock data.

## Run
```bash
npm install
npm run build && npm run start      # http://localhost:3000
```
`npm run dev` works too, but avoid running it next to a Docker build or a test browser on a 14 GB laptop.

## Live · board tab → Phone

`/console` → **Live · board** opens on **Phone · CoastEye app** (the board we keep, see `../phone/`). It connects by itself:
it tries the last address (default `http://172.20.10.6:8080`, or `?phone=http://<ip>:8080`), and if nothing answers it
scans this computer's Wi-Fi network for the app on port 8080 (**Find** does the same by hand). It shows the phone's
annotated frames, its counts per class (legend in the app's mask colours), FPS and model / camera+drawing time, a speed
graph, a detection log, a snapshot button and the LiteRT benchmark numbers. The phone does all the computing.

The app sends no CORS header, so `/stats` is read through `src/app/api/phone/route.server.ts` (private addresses only).
That route needs `npm run dev` or `npm run start`; the static build (`build:static`) leaves it out, and then the page
reads the phone directly, which only shows the frames unless the app adds `Access-Control-Allow-Origin`.
The **Raspberry Pi · edge server** switch next to it brings back the Pi view below.

**Phone as the drone's onboard computer (Mission).** A mission sends each camera tile to a board and needs masks back,
which the app cannot do, so the phone joins through Chrome. While the phone is live, the **Drone mission** card shows a QR
code for the station's `/board/?auto=1`: the page loads the same model and connects by itself (no tap). The station
records each board's IP; when the board's IP is the phone's, the card points missions at it (`/api/boards/select`),
never during a flight, and offers **Open Mission →**. The same QR code is in Mission → Onboard computer when no board is connected.

## Live · Pi

`/console` → **Live · Pi** connects to the edge server (`../edge/coasteye_edge.py`, default `http://<this host>:8000`,
or `?pi=http://jmalpi.local:8000`, remembered in localStorage). It shows the board's live frames with the coast map,
litter and decisions, its hardware and vitals (CPU per core, RAM, SoC temperature, `vcgencmd get_throttled`), a merged
detection log, GeoJSON/CSV export, and a gallery of the 30 test frames that a juror can hand to the board.
If the board disappears, the last frame freezes behind a "connection to the board lost" banner, and it reconnects by itself.

Static build for the Pi (no Node on the board): `npm run build:static` → `out/`, served by `coasteye_edge.py --site ../web/out`.
See `../edge/README.md`.

## Refresh the data
```bash
cd .. && .venv/bin/python models/export_web.py web/public/data            # everything
cd .. && .venv/bin/python models/export_web.py web/public/data --drone-only # keep the satellite export
```
Writes `public/data/coasteye.json` (frames, cells, litter polygons, satellite stats, metrics, guard summary) plus the drone/satellite images and overlays.
Drone frames are 30 YOLO test tiles (unseen by both models), picked for variety; `litter` holds the YOLO predictions
(conf ≥ 0.55) and `gt` the dataset's own outlines, shown with the "Ground truth" toggle.

## Map of the code
| Path | What |
|---|---|
| `src/app/page.tsx` | The story: Hero → Paradox → Descent → Models → Guard → Atlas → Impact → Limits → Footer |
| `src/app/console/page.tsx` | Operator console: frame queue, layers, cell inspector, pick list, GeoJSON/CSV export, satellite tab |
| `src/components/scene/` | Procedural Tunisian coast in three.js: wave-shader sea, 9k swaying Posidonia blades, banquettes, Neptune balls, plastic glints; camera flies orbit → meadow with scroll |
| `src/components/viewer/DroneViewer.tsx` | Shared drone frame viewer (coast map, litter outlines, decision grid) |
| `src/components/ui/` | Logo, preloader, cursor, smooth scroll, depth rail, scramble text, tilt, magnetic, compare slider |
| `src/lib/` | Data loader, types, action/class palettes |

## Design system
- Colours: abyss `#021015`, trench `#0a3440`, lagoon `#127a7a`, foam `#e9f2ee`, sand `#e9d6a6`, Posidonia `#3fd08a`.
- Action colours: Machine `#4c86ff` · Human `#ff8a1e` · Protect `#3fd08a` · Recover `#b77bff`.
- Type: Instrument Serif (display), Geist (text), Geist Mono (data/HUD).
- Logo: an eye — upper lid a wave, lower lid the shoreline, iris = depth contours, pupil = one Posidonia leaf (`src/components/ui/Logo.tsx`, `src/app/icon.svg`).
- Motion respects `prefers-reduced-motion`; the 3D scene lowers its resolution on weak GPUs and waits for the preloader.

Data: TUN-MED-MAR-UAV-LITTER (CC BY-NC 4.0, ENSIT–RIFTSI) — non-commercial. Satellite: Copernicus Sentinel-2.
