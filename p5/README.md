# P5 — Running the model on the board

The final board is an **Android phone** (same category as the Raspberry Pi in the grid: "ordinateur monocarte ou smartphone, exécution locale"). The Raspberry Pi 3B+ was the first target; its tools and first measurements are kept here.

The board runs **inference only**: numpy + OpenCV + ncnn or onnxruntime. No PyTorch, no Ultralytics.

| File | Where it runs | What it does |
|---|---|---|
| `export.py` | laptop | `best.pt` → `model.onnx`, `model_int8.onnx` (static QDQ, Conv only), `ncnn_fp32/`, `ncnn_fp16/`, `export_info.json` |
| `litter_infer.py` | board | `LitterSeg(model)(image)` → boxes, scores, classes, masks, timings (pre / infer / post) |
| `check_vs_ultralytics.py` | laptop | checks that `litter_infer.py` gives the same detections and masks as Ultralytics, for each format |
| `bench_pi.py` | board | FPS, p50/p95 latency, peak RAM, model size, temperature, clock, throttling; energy from a USB wattmeter reading |
| `cam_stream.py` | board | live camera in a browser (`/`), with the model's masks (`/seg`) |
| `bench_results/` | — | measurements so far |

## Export (laptop)
```
python p5/export.py <best.pt> <out_dir> --calib data/litter_p1/train/images
python p5/check_vs_ultralytics.py <out_dir> data/litter_p1/test/images --n 20
```

## Measure (board), at 640 x 640 as the rules require
```
python bench_pi.py <ncnn_fp16 folder or model.onnx> <images_dir> --runs 60 --warmup 5 [--watts W --idle-watts W0]
```
- `--watts`: the USB wattmeter reading during the run → J/image and FPS/W.
- On a phone, `vcgencmd` does not exist: clock and throttling fields stay empty; temperature is read from `/sys/class/thermal` when allowed.

## Findings so far (stand-in model, Pi 3B+ under-voltage at 600 MHz)
- NCNN FP16 is the best format: fastest (≈ 2 s/image at 600 MHz) and half the size; matches Ultralytics (mask IoU 0.988).
- ONNX INT8 is not faster on this CPU and loses accuracy (11/21 detections matched).
- Peak RAM ≈ 250 MB.
- Numbers in `bench_results/pi3b_standin_600MHz.json`.
