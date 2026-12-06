"""P5 step 1 (laptop): export a trained YOLO26n-seg to every format the Pi and the deliverables need, at 640x640.

  <out>/model.onnx              ONNX FP32 (deliverable; onnxruntime on the Pi)
  <out>/model_int8.onnx         ONNX INT8, static QDQ quantization calibrated on train images (onnxruntime)
  <out>/ncnn_fp32/              NCNN FP32 weights (fastest runtime on the Pi's ARM CPU)
  <out>/ncnn_fp16/              NCNN FP16 weights (half the size)
  <out>/export_info.json        sizes, parameters, FLOPs, class names, input size

Usage: python p5/export.py <best.pt> <out_dir> --calib <dataset>/train/images [--n-calib 200]
"""
import argparse, glob, json, os, random, shutil
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


def letterbox(img, size=640):
    h, w = img.shape[:2]; r = min(size / h, size / w)
    nh, nw = round(h * r), round(w * r)
    out = np.full((size, size, 3), 114, np.uint8)
    top, left = (size - nh) // 2, (size - nw) // 2
    out[top:top + nh, left:left + nw] = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR) if (nh, nw) != (h, w) else img
    return out


def to_input(img_bgr, size=640):
    x = letterbox(img_bgr, size)[:, :, ::-1].transpose(2, 0, 1)
    return np.ascontiguousarray(x, dtype=np.float32)[None] / 255.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("weights"); ap.add_argument("out")
    ap.add_argument("--calib", required=True); ap.add_argument("--n-calib", type=int, default=200)
    a = ap.parse_args()
    OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
    W = Path(a.weights).resolve(); tmp = OUT / "_tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    shutil.copy(W, tmp / "model.pt")
    m = YOLO(str(tmp / "model.pt"))
    info = m.info(imgsz=640, verbose=True)

    onnx = m.export(format="onnx", imgsz=640, simplify=True, verbose=False)
    shutil.move(onnx, OUT / "model.onnx")
    for half, name in [(False, "ncnn_fp32"), (True, "ncnn_fp16")]:
        p = YOLO(str(tmp / "model.pt")).export(format="ncnn", imgsz=640, half=half, verbose=False)
        shutil.rmtree(OUT / name, ignore_errors=True); shutil.move(p, OUT / name)
        for junk in ["__pycache__", "model_ncnn.py"]:
            shutil.rmtree(OUT / name / junk, ignore_errors=True) if (OUT / name / junk).is_dir() else (OUT / name / junk).unlink(missing_ok=True)

    # --- INT8: static QDQ quantization, calibrated on train images (never val/test)
    from onnxruntime.quantization import CalibrationDataReader, QuantFormat, QuantType, quantize_static
    from onnxruntime.quantization.shape_inference import quant_pre_process
    imgs = sorted(p for p in Path(a.calib).iterdir() if not p.name.startswith("cp_"))
    random.Random(0).shuffle(imgs); imgs = imgs[:a.n_calib]

    class Reader(CalibrationDataReader):
        def __init__(self): self.it = iter(imgs)
        def get_next(self):
            p = next(self.it, None)
            return None if p is None else {"images": to_input(cv2.imread(str(p)))}

    pre = tmp / "model_pre.onnx"
    quant_pre_process(str(OUT / "model.onnx"), str(pre), skip_symbolic_shape=True)
    # only the convolutions are quantized: the head's final Concat packs box coordinates (0-640 px) and class scores
    # (0-1) into one tensor; quantizing it to 8 bits rounds every score to 0 (0 detections). Convs = ~all the FLOPs.
    quantize_static(str(pre), str(OUT / "model_int8.onnx"), Reader(), quant_format=QuantFormat.QDQ,
                    activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8, per_channel=True,
                    op_types_to_quantize=["Conv"])

    size = lambda p: round(sum(os.path.getsize(f) for f in glob.glob(str(p) + "/*")) / 2**20, 2) if Path(p).is_dir() \
        else round(os.path.getsize(p) / 2**20, 2)
    exp = {"source_weights": str(W), "imgsz": 640, "names": m.names, "params_M": round(info[1] / 1e6, 3),
           "GFLOPs_640": round(float(info[3]), 2), "calibration_images": len(imgs),
           "sizes_MB": {"pt": size(W), "onnx_fp32": size(OUT / "model.onnx"), "onnx_int8": size(OUT / "model_int8.onnx"),
                        "ncnn_fp32": size(OUT / "ncnn_fp32"), "ncnn_fp16": size(OUT / "ncnn_fp16")}}
    json.dump(exp, open(OUT / "export_info.json", "w"), indent=1); print(json.dumps(exp, indent=1))
    shutil.copy(W, OUT / "model.pt"); shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
