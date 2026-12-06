"""P5 check (laptop): the numpy pipeline (litter_infer.py) must give the same detections and masks as Ultralytics.

Usage: python p5/check_vs_ultralytics.py <export_dir> <images_dir> [--n 20] [--conf 0.05]
For every exported format: detections (Ultralytics vs ours), how many match (box IoU > 0.9, same class), mask IoU.
"""
import argparse, os, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from litter_infer import LitterSeg  # noqa: E402


def box_iou(a, b):
    x0 = np.maximum(a[:, 0], b[0]); y0 = np.maximum(a[:, 1], b[1]); x1 = np.minimum(a[:, 2], b[2]); y1 = np.minimum(a[:, 3], b[3])
    inter = (x1 - x0).clip(0) * (y1 - y0).clip(0)
    area = lambda z: (z[..., 2] - z[..., 0]) * (z[..., 3] - z[..., 1])
    return inter / (area(a) + area(b) - inter + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export"); ap.add_argument("images"); ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--conf", type=float, default=0.05)
    a = ap.parse_args()
    from ultralytics import YOLO
    E = Path(a.export); imgs = sorted(Path(a.images).iterdir())[:a.n]
    ref = YOLO(str(E / "model.pt"))
    R = [ref.predict(str(p), imgsz=640, conf=a.conf, iou=0.7, retina_masks=True, verbose=False, device="cpu")[0] for p in imgs]
    for name in ["ncnn_fp32", "ncnn_fp16", "model.onnx", "model_int8.onnx"]:
        if not (E / name).exists(): continue
        m = LitterSeg(str(E / name), conf=a.conf)
        n_ref = n_us = matched = 0; mi = []; ms = []
        for p, r in zip(imgs, R):
            d = m(cv2.imread(str(p))); ms.append(d["ms"]["total"])
            rb = r.boxes.xyxy.numpy(); rc = r.boxes.cls.numpy().astype(int)
            rm = r.masks.data.numpy() > 0.5 if r.masks is not None else np.zeros((0,) + r.orig_shape, bool)
            n_ref += len(rb); n_us += len(d["boxes"])
            for k in range(len(d["boxes"])):
                if not len(rb): break
                bi = box_iou(rb, d["boxes"][k]); j = int(bi.argmax())
                if bi[j] > 0.9 and rc[j] == d["classes"][k]:
                    matched += 1; u = (rm[j] | d["masks"][k]).sum(); mi.append((rm[j] & d["masks"][k]).sum() / u if u else 1)
        print(f"{name:16s} Ultralytics {n_ref:3d} det | ours {n_us:3d} | matched {matched:3d} | mask IoU vs Ultralytics "
              f"mean {np.mean(mi) if mi else 0:.3f} min {np.min(mi) if mi else 0:.3f} | laptop {np.median(ms):.0f} ms/img")


if __name__ == "__main__":
    main()
