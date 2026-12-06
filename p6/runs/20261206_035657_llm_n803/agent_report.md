# P6 agent report

Model: P3 final (seed 0). 12 deployment experiments on 803 clean-test images, 1 round(s). LLM: openai/gpt-oss-120b (Groq). Latency on a laptop CPU (100 images per configuration).

## Plan (planner)

[
  {
    "format": "onnx_fp32",
    "threads": [1, 2, 4],
    "why": "Baseline fp32 accuracy (test_mask_mAP50_95 ≈ 0.554) and latency on CPU; serves as reference for quantization loss."
  },
  {
    "format": "onnx_int8",
    "threads": [1, 2, 4],
    "why": "Assess int8 quantization impact versus fp32 (expected accuracy drop) and measure latency/size benefits."
  },
  {
    "format": "ncnn_fp32",
    "threads": [1, 2, 4],
    "why": "Baseline fp32 in ncnn runtime; compare to ncnn_fp16 to isolate fp16 quantization effects."
  },
  {
    "format": "ncnn_fp16",
    "threads": [1, 2, 4],
    "why": "Evaluate fp16 quantization accuracy loss versus ncnn_fp32 and capture latency/size trade‑off on mobile CPU."
  }
]

## Deployment experiments

| Format | Threads | Mask mAP50-95 | Δ vs FP32 (pts) | p50 ms | p95 ms | FPS | Size MB | J/image |
|---|---|---|---|---|---|---|---|---|
| onnx_fp32 | 1 | 0.5242 | 0.0 | 112.2 | 116.6 | 9.11 | 10.62 | — |
| onnx_fp32 | 2 | 0.5242 | 0.0 | 69.0 | 103.0 | 12.92 | 10.62 | — |
| onnx_fp32 | 4 | 0.5242 | 0.0 | 67.5 | 105.1 | 14.46 | 10.62 | — |
| onnx_int8 | 1 | 0.5075 | -1.67 | 86.0 | 88.9 | 11.98 | 3.3 | — |
| onnx_int8 | 2 | 0.5075 | -1.67 | 73.8 | 123.9 | 12.35 | 3.3 | — |
| onnx_int8 | 4 | 0.5075 | -1.67 | 67.6 | 112.0 | 13.47 | 3.3 | — |
| ncnn_fp32 | 1 | 0.5242 | 0.0 | 141.0 | 166.3 | 7.12 | 10.45 | — |
| ncnn_fp32 | 2 | 0.5242 | 0.0 | 97.0 | 133.1 | 9.79 | 10.45 | — |
| ncnn_fp32 | 4 | 0.5242 | 0.0 | 77.8 | 127.1 | 11.15 | 10.45 | — |
| ncnn_fp16 | 1 | 0.5245 | 0.03 | 141.6 | 145.8 | 7.23 | 5.3 | — |
| ncnn_fp16 | 2 | 0.5245 | 0.03 | 97.9 | 134.3 | 9.56 | 5.3 | — |
| ncnn_fp16 | 4 | 0.5245 | 0.03 | 83.7 | 140.0 | 10.47 | 5.3 | — |

Pareto front: ['onnx_fp32·4t', 'ncnn_fp16·4t'] — `pareto.png`.

## Ablation (built automatically)

| Experiment | What changes | Seeds | Clean test mask mAP50-95 | mAP50 | mIoU | Official test mAP50-95 |
|---|---|---|---|---|---|---|
| No balancing (ablation) | train without the copy-paste tiles | 1 | 0.537 (1 seed) | 0.688 (1 seed) | 0.643 (1 seed) | 0.723 (1 seed) |
| P2 baseline | + copy-paste balancing | 3 | 0.552 ± 0.007 | 0.702 ± 0.012 | 0.591 ± 0.011 | 0.721 ± 0.002 |
| Control: P2 + 20 epochs | + 20 epochs, no SAM 2 | 3 | 0.540 ± 0.009 | 0.691 ± 0.012 | 0.588 ± 0.017 | 0.730 ± 0.006 |
| P3: SAM 2 labels only | train masks refined by SAM 2 | 3 | 0.526 ± 0.006 | 0.709 ± 0.006 | 0.595 ± 0.020 | 0.665 ± 0.005 |
| P3 final: SAM 2 + fine-tune | SAM 2 pre-training + 20 epochs on annotator masks | 3 | 0.554 ± 0.012 | 0.710 ± 0.015 | 0.621 ± 0.011 | 0.722 ± 0.004 |
## Analysis (analyst)

**Quantization loss** – Switching from FP32 to INT8 drops mask mAP₅₀₉₅ by ≈1.67 points (0.5242 → 0.5075). FP16 (via NCNN) actually gains a tiny 0.03 point (0.5242 → 0.5245), essentially loss‑free.

**Latency & size** – ONNX FP32 @ 4 threads runs at p50 ≈ 67 ms (≈14.8 FPS) and occupies 10.6 MB. NCNN FP16 @ 4 threads is slower (p50 ≈ 84 ms, ≈12 FPS) but half the footprint at 5.3 MB.

**Pareto front** – The two configurations are non‑dominated: ONNX FP32 offers the fastest inference, while NCNN FP16 provides the smallest model with a marginal accuracy gain. No other format/thread combo beats both metrics simultaneously.

**Best phone‑CPU deployment** – NCNN FP16 @ 4 threads is the preferred choice. Mobile CPUs (ARM Neon) efficiently handle FP16, the model size fits tighter storage/memory budgets, and the ≈12 FPS latency is acceptable for on‑device vision. The slight accuracy edge further justifies its selection over ONNX FP32.

```json
{"more": []}
```
