# CoastEye — 60-second demo video (team Karaxis)

| File | What |
|---|---|
| `CoastEye_demo_60s_black.mp4` | The video, near-black background. H.264 High, yuv420p (TV range), 1920×1080, 30 fps, 60.000 s (1800 frames), +faststart. AAC 48 kHz stereo, −24.3 LUFS integrated. |
| `CoastEye_demo_60s_green.mp4` | The same cut on a dark sea-green background: green preloader, green slides and cards, and the phone page hue-shifted to green (camera view untouched). Same specs. |
| `CoastEye_demo_60s_black_poster.png`, `CoastEye_demo_60s_green_poster.png` | Posters, 1920×1080: the hook text over the website's sea (frame at 5.6 s). |
| `work/` | Every work file: raw recordings, scene source, rendered frames, intermediate clips, build script. |

## Storyboard (version 3)

Seven clips joined by 0.4 s crossfades centred on 6.5, 12.5, 21.5, 31.5, 47.5 and 55 s. The video fades out to black over the last 0.8 s.
Every designed scene sits on the near-black abyss background (`#021015`, with soft lagoon and teal glows), as in version 1.
Version 2 tried a dark sea-green background; version 3 keeps everything else from version 2 and puts the near-black background back.

| Time | Scene | Content | Source |
|---|---|---|---|
| 0–6.5 s | Opening | The website's own intro: the eye preloader, the iris opening onto the 3D coast, and the camera descending over the sea and seagrass. "Beach litter, mapped from the sky, computed on a phone." comes in over it. | `web/out` (the built site), recorded frame by frame |
| 6.5–12.5 s | Problem | "Drones see the beach. Nobody counts the litter." Three points: tiles screened by hand, small and shiny items, no network on the beach. The camera pushes in on a small item in a drone tile. | Wording from the deck, `reports/slides/pitch.html` slide 2; tile `web/public/data/drone/001_posidonia.jpg` |
| 12.5–21.5 s | Method | 1 · "SAM 2 teaches." on `sam2_refine.jpg`. 2 · "A small model does the work." on `hero_tile_masks.jpg`. Both images have a slow Ken Burns move. | `reports/rapport/figures/sam2_refine.jpg`, `reports/slides/assets/hero_tile_masks.jpg` |
| 21.5–31.5 s | Live | Lead-in card ("Now, on a real phone."), then the 5 s live clip, then a freeze-frame push-in. Lower third: "Live on a Redmi Note 10 5G, no internet". | `work/live_5s.mp4` |
| 31.5–47.5 s | UAV | The console recording of the mission, labelled "Simulated mission" / "Simulated survey mission, real model in the loop", played at **4×** ("Playback 4×"). | `work/uav_frames/` |
| 47.5–55 s | Numbers | Only the numbers listed in the next section. | `results.md` |
| 55–60 s | End card | The CoastEye eye logo, the wordmark, the tagline, "Team Karaxis", and the dataset credit (CC BY-NC 4.0). | `reports/slides/assets/coasteye-icon.svg` (without its box) |

## Every number on screen, and where it comes from

| On screen | Source (results.md) |
|---|---|
| 12.1 FPS | P5 phone table: "FPS **12.1** (mean 82.4 ms)"; final-model row "INT8 CPU … **12.1**" |
| p95 94 ms | "Latency p50 / p95 81.5 / **94.3 ms**", shown rounded to 94 ms |
| 3.2 MB model | "INT8 `.tflite` (phone) **3.2 MB**" |
| 65 MB RAM | "Peak RAM 65 MB" |
| mIoU 0.621 ± 0.011 (3 seeds) | P3 final, "Clean test mIoU (conf 0.25) **0.621 ± 0.011**" |
| No measurable accuracy lost after INT8 | "INT8 loses nothing measurable: +0.3 pts (Ultralytics), −0.1 pt (pycocotools), −0.6 pt mIoU … within the seed noise" |
| Mission F1 0.83, geolocation error 0.42 m | P7 mission table, laptop worker over WebSocket: "F1 0.830 … Geo error mean 0.42 m" |

The scene text also mentions "7 litter classes" and "YOLO26n-seg" (results.md, P2/P5).
The only other numbers in the video are the ones the recorded screens show themselves:
- the phone app's live FPS overlay (about 10 FPS camera to screen, so the 12.1 FPS card is labelled "LiteRT INT8 benchmark");
- the console's telemetry;
- the preloader's "Calibrating sensors" counter.

## Opening: the website's intro

- Source: the static build `web/out`, served locally, at 1440×810. No project file was changed.
  CSS injected into the test browser hides the nav, the section rail, the altitude display, the site title ("Eyes for the coast.") and its scroll captions.
- The site animates on the real clock (three.js, motion, Lenis), so `work/scenes/vtime.js` is injected first.
  It drives requestAnimationFrame, timers, `performance.now`, `Date.now` and document-timeline Web Animations from a virtual clock.
  The recorder steps that clock by 1/30 s and saves one frame per step (`work/frames/site/0000–0200.jpg`, 6.7 s). The result is a smooth 30 fps capture even though headless WebGL is slow.
- The page scroll goes from 0 to 72% of the hero (orbit → toward the meadow) between 2.6 s and 6.7 s, with eased cubic motion.
- The preloader exit is redrawn in `scenes.html` (scene `opening`) exactly as `web/src/components/ui/Preloader.tsx` defines it:
  clipPath `circle(150% → 0% at 50% 50%)`, 1.1 s, cubic-bezier(0.65, 0, 0.35, 1). It is drawn over the recorded site frames, starting at frame 55, where the site removes the preloader.
  Under the virtual clock motion ends that exit at once, so it is composited instead.

## Live clip

- Source: `/home/jesser/Vidéos/Captures vidéo/Capture vidéo du 2026-12-06 05-26-15.mp4` (the FrameServer page streamed from the phone).
- **Window: 25.0–30.0 s** of the source, as requested.
  It is cropped to `1820:1024:80:136` (the page only: no browser tabs, address bar or dock), scaled to 1920×1080 with lanczos, 30 fps → `work/live_5s.mp4`.
  The clip has 150 frames, 34 of them distinct: the stream stalls briefly in places.
  The first cut (13.0–18.0 s) is kept as `work/live_5s_13-18s.mp4`.
- Shown with its original colours. Version 2 hue-shifted the page to green; that is gone.
- Freeze-frame: frame 48 of the clip (source 26.6 s), with Plastic, Cardboard, Fabrics and Glass masks.
- Known label errors in this window (real model output, left as recorded): the two plastic bottles are labelled Cardboard and the bag Fabrics; the red laptop is masked as Plastic.

## UAV mission (simulated)

- Station `python -m sim.server --runs reports/video/work/runs --port 8765`, laptop board worker
  `python -m sim.board_worker --station http://localhost:8765 --download` (the worker board, not the Station reference).
  Default plan: Preflight check at about 1.2 s, Take off at about 4.1 s of the recording.
- Run `20261206-065825-163f` (`work/runs/`): 12 photos, 216 tiles, 0 dropped, 73.1 s of flight, 127 m.
  The run's own report: recall 0.896, precision 0.746, F1 0.814, geolocation error 0.44 m mean.
  This is inside the 0.81–0.83 range of the results.md ablation. The numbers card uses the results.md values (0.83 / 0.42 m) from the brief.
  The video ends the UAV part while the drone is landing, before the report card, so it never shows two different F1 values.
- Captured at 1440×810 with Playwright, page scrolled to y = 466, as JPEG frames at about 4–5 fps (`work/uav_frames/NNNNN_<ms>.jpg`; the time in the name is ms since the capture started).
  `work/uav_raw.mp4` replays them at their real times (204 s at 30 fps), including the final scroll to the mission report (`work/uav_report.png`).
- In the video: capture time 8 s to 72 s at **4×** over 16 s (version 1 was 5×).
  The crops are the 3D view, drone camera and litter map (page x 384–1036) and the telemetry card (x 1049–1408, y 453–810).
  The onboard-computer card is left out because it shows the laptop's host name.

## Brand

Colours from the running console and site: shallow `#4fd1c5`, leaf `#3fd08a`, lagoon `#127a7a`, foam `#e9f2ee`, sand `#e9d6a6`.
The video background is the site's abyss `#021015` with lagoon and teal glows; cards use the UI's glass style. Litter-class colours come from `web/src/components/mission/station.ts`.
Type: Instrument Serif (display), Geist (text), Geist Mono (HUD labels, uppercase, 0.14em tracking), from `reports/slides/assets/*.woff2`.
On-screen text added for the video is at least 22 px at 1440×810, which is at least 29 px at 1080p.
The text inside the recorded UI screens is smaller.

## Audio

Synthesised in ffmpeg, no music: brown-noise surf with a slow 7.5 s swell, plus a soft A-major sine pad with echo.
It fades in over 1.5 s and out over 2.4 s, and is normalised to −24 LUFS (true peak −3 dBTP).

## Rebuild

```bash
# 0. the website opening (only if web/out changed): serve web/out on :8791, then in Playwright at 1440x810
#    addInitScript(work/scenes/vtime.js), load the page, hide the overlays (see "Opening" above), and 201 times:
#    scroll (from 2.6 s), window.__advance(1000/30), screenshot -> work/frames/site/%04d.jpg
# 1. scene frames (1440x810): serve the repo root (python3 -m http.server 8790), and for each scene in
#    opening problem method live_intro live_freeze live_lower uav numbers end:
#      open http://127.0.0.1:8790/reports/video/work/scenes/scenes.html?scene=<scene>,
#      dur = await window.ready; for i in 0..dur*30-1: await window.render(i/30); screenshot ->
#      work/frames/<scene>/%04d.jpg (live_lower: .png with omitBackground: true)
#    Use a fresh browser for this step: vtime.js would also freeze the scene page's own clock.
# 2. everything else (uav_raw.mp4, upscaled clips, live segment, audio, final mux, poster):
reports/video/work/build_video.sh black     # -> CoastEye_demo_60s_black.mp4 (frames/, clips_black/)
reports/video/work/build_video.sh green     # -> CoastEye_demo_60s_green.mp4 (frames_green/, clips_green/, live_green.mp4)
```
The green version renders the scenes with `scenes.html?theme=green&scene=<scene>` into `work/frames_green/`.
Its opening is recorded the same way, with the preloader background set to `#0c3027`, into `work/frames_green/site/`.

`work/scenes/scenes.html` holds every scene. It is driven by time only, so frames come out the same on every render.
`work/scenes/scenes_v1_dark.html` is version 1 (drone-tile opening, 5× drone, live clip at 13–18 s).
`uav_index.json` and `drone_litter.json` are generated inputs. `live_freeze.png` is frame 48 of `live_5s.mp4`.
The build script runs one ffmpeg job at a time, with 4 threads, and takes about 85 s.

## Limits

- The live clip shows real model errors (bottles as Cardboard, the bag as Fabrics, the laptop as Plastic), short stream stalls, and its own FPS overlay (about 10 FPS end to end).
- The UAV mission ran on the laptop board worker (onnxruntime), not on the phone. The label says "real model in the loop", not "on the phone".
- UI text inside the recorded screens (console, phone page) is below 28 px at 1080p. All text added for the video is at least 29 px.
