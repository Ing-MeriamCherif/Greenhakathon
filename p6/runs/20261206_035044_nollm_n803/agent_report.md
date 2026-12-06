# P6 agent report

Model: P3 final (seed 0). 6 deployment experiments on 803 clean-test images, 1 round(s). LLM: none (no-LLM mode). Latency on a laptop CPU (100 images per configuration).

## Plan (planner)

[{"format": "onnx_fp32", "threads": [4]}, {"format": "onnx_int8", "threads": [4]}, {"format": "ncnn_fp32", "threads": [4]}, {"format": "ncnn_fp16", "threads": [1, 2, 4]}]

## Deployment experiments

| Format | Threads | Mask mAP50-95 | Δ vs FP32 (pts) | p50 ms | p95 ms | FPS | Size MB | J/image |
|---|---|---|---|---|---|---|---|---|
| onnx_fp32 | 4 | 0.5242 | 0.0 | 62.5 | 106.1 | 14.54 | 10.62 | — |
| onnx_int8 | 4 | 0.5075 | -1.67 | 72.8 | 110.9 | 13.14 | 3.3 | — |
| ncnn_fp32 | 4 | 0.5242 | 0.0 | 86.9 | 138.2 | 10.35 | 10.45 | — |
| ncnn_fp16 | 1 | 0.5245 | 0.03 | 145.0 | 174.7 | 6.81 | 5.3 | — |
| ncnn_fp16 | 2 | 0.5245 | 0.03 | 105.0 | 149.2 | 9.04 | 5.3 | — |
| ncnn_fp16 | 4 | 0.5245 | 0.03 | 108.3 | 182.2 | 8.65 | 5.3 | — |

Pareto front: ['onnx_fp32·4t', 'ncnn_fp16·2t'] — `pareto.png`.

## Ablation (built automatically)

| Experiment | What changes | Seeds | Clean test mask mAP50-95 | mAP50 | mIoU | Official test mAP50-95 |
|---|---|---|---|---|---|---|
| No balancing (ablation) | train without the copy-paste tiles | 1 | 0.537 (1 seed) | 0.688 (1 seed) | 0.643 (1 seed) | 0.723 (1 seed) |
| P2 baseline | + copy-paste balancing | 3 | 0.552 ± 0.007 | 0.702 ± 0.012 | 0.591 ± 0.011 | 0.721 ± 0.002 |
| Control: P2 + 20 epochs | + 20 epochs, no SAM 2 | 3 | 0.540 ± 0.009 | 0.691 ± 0.012 | 0.588 ± 0.017 | 0.730 ± 0.006 |
| P3: SAM 2 labels only | train masks refined by SAM 2 | 3 | 0.526 ± 0.006 | 0.709 ± 0.006 | 0.595 ± 0.020 | 0.665 ± 0.005 |
| P3 final: SAM 2 + fine-tune | SAM 2 pre-training + 20 epochs on annotator masks | 3 | 0.554 ± 0.012 | 0.710 ± 0.015 | 0.621 ± 0.011 | 0.722 ± 0.004 |
## Analysis (analyst)

No-LLM mode. Most accurate: ncnn_fp16 (0.5245). Fastest: onnx_fp32 4 threads (62.5 ms). Pareto front: ['onnx_fp32·4t', 'ncnn_fp16·2t']. {"more": []}
