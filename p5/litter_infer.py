"""YOLO26n-seg litter segmentation without PyTorch or Ultralytics: numpy + OpenCV + ncnn or onnxruntime.
Runs the same on the laptop and on the Raspberry Pi 3B+ (aarch64, 1 GB RAM).

Model outputs (Ultralytics export, 640x640): out0 (1, 4+7+32, 8400) = box cx,cy,w,h (px) + 7 class scores (already
sigmoid) + 32 mask coefficients; out1 (1, 32, 160, 160) = mask prototypes. Post-processing follows Ultralytics:
score filter, per-class NMS (IoU 0.7), max 300, mask = coeffs @ prototypes, cropped to the box, upsampled, logit > 0.

    from litter_infer import LitterSeg
    m = LitterSeg("ncnn_fp32")            # or "model.onnx" / "model_int8.onnx"
    dets = m(cv2.imread("tile.jpg"))      # dict: boxes (n,4 xyxy, original px), scores, classes, masks (n,H,W bool), ms
"""
import time
from pathlib import Path

import cv2
import numpy as np

NAMES = ["Cardboard", "Fabrics", "Glass", "Metal", "Other", "Plastic", "Wood"]


class LitterSeg:
    def __init__(self, model, imgsz=640, conf=0.25, iou=0.7, max_det=300, threads=4):
        self.imgsz, self.conf, self.iou, self.max_det = imgsz, conf, iou, max_det
        p = Path(model)
        if p.is_dir():                                    # NCNN folder (model.ncnn.param + model.ncnn.bin)
            import ncnn
            self.backend = "ncnn"; self.net = ncnn.Net()
            self.net.opt.num_threads = threads
            self.net.opt.use_fp16_storage = self.net.opt.use_fp16_arithmetic = False   # Cortex-A53: no fp16 math
            self.net.load_param(str(p / "model.ncnn.param")); self.net.load_model(str(p / "model.ncnn.bin"))
        else:                                             # ONNX (FP32 or INT8)
            import onnxruntime as ort
            self.backend = "onnxruntime"
            so = ort.SessionOptions(); so.intra_op_num_threads = threads
            so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            self.sess = ort.InferenceSession(str(p), so, providers=["CPUExecutionProvider"])
            self.inp = self.sess.get_inputs()[0].name
        self.model = str(p)

    # ------------------------------------------------------------------ pre / inference / post
    def preprocess(self, img):
        h, w = img.shape[:2]; s = self.imgsz; r = min(s / h, s / w)
        nh, nw = round(h * r), round(w * r); top, left = (s - nh) // 2, (s - nw) // 2
        canvas = np.full((s, s, 3), 114, np.uint8)
        canvas[top:top + nh, left:left + nw] = img if (nh, nw) == (h, w) else cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        x = np.ascontiguousarray(canvas[:, :, ::-1].transpose(2, 0, 1), dtype=np.float32) / 255.0
        return x, (r, left, top, h, w)

    def infer(self, x):
        if self.backend == "ncnn":
            import ncnn
            with self.net.create_extractor() as ex:
                ex.input("in0", ncnn.Mat(x).clone())
                _, o0 = ex.extract("out0"); _, o1 = ex.extract("out1")
            return np.array(o0)[None], np.array(o1)[None]
        o0, o1 = self.sess.run(None, {self.inp: x[None]})
        return o0, o1

    def postprocess(self, o0, o1, meta):
        r, left, top, h, w = meta
        p = o0[0].T                                       # (8400, 43)
        cls_scores = p[:, 4:11]; cls = cls_scores.argmax(1); score = cls_scores.max(1)
        keep = score > self.conf
        p, cls, score = p[keep], cls[keep], score[keep]
        empty = {"boxes": np.zeros((0, 4), np.float32), "scores": np.zeros(0, np.float32),
                 "classes": np.zeros(0, int), "masks": np.zeros((0, h, w), bool)}
        if not len(p): return empty
        cx, cy, bw, bh = p[:, 0], p[:, 1], p[:, 2], p[:, 3]
        xyxy = np.stack([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], 1)
        idx = cv2.dnn.NMSBoxesBatched([[float(a), float(b), float(c), float(d)] for a, b, c, d in
                                       np.stack([xyxy[:, 0], xyxy[:, 1], bw, bh], 1)],
                                      score.tolist(), cls.tolist(), self.conf, self.iou)
        idx = np.array(idx).reshape(-1)
        if not len(idx): return empty
        idx = idx[np.argsort(-score[idx])][:self.max_det]
        xyxy, cls, score, coef = xyxy[idx], cls[idx], score[idx], p[idx, 11:]
        # masks: coeffs @ prototypes (160x160), upsampled to the 640 input, cropped to the box there (as Ultralytics
        # retina masks), then the letterbox padding is removed and the mask resized to the original image; logit > 0
        pr = o1[0]; c, mh, mw = pr.shape
        logits = (coef @ pr.reshape(c, -1)).reshape(-1, mh, mw).astype(np.float32)
        nh, nw = round(h * r), round(w * r); s = self.imgsz
        masks = np.zeros((len(idx), h, w), bool)
        for k in range(len(idx)):
            m = cv2.resize(logits[k], (s, s), interpolation=cv2.INTER_LINEAR)
            x0, y0, x1, y1 = [int(round(v)) for v in xyxy[k].clip(0, s)]
            crop = np.full_like(m, -1.0); crop[y0:y1, x0:x1] = m[y0:y1, x0:x1]
            crop = crop[top:top + nh, left:left + nw]
            masks[k] = (cv2.resize(crop, (w, h), interpolation=cv2.INTER_LINEAR) if (nh, nw) != (h, w) else crop) > 0
        boxes = (xyxy - [left, top, left, top]) / r
        boxes[:, [0, 2]] = boxes[:, [0, 2]].clip(0, w); boxes[:, [1, 3]] = boxes[:, [1, 3]].clip(0, h)
        return {"boxes": boxes.astype(np.float32), "scores": score.astype(np.float32), "classes": cls.astype(int), "masks": masks}

    def __call__(self, img):
        t0 = time.perf_counter(); x, meta = self.preprocess(img)
        t1 = time.perf_counter(); o0, o1 = self.infer(x)
        t2 = time.perf_counter(); out = self.postprocess(o0, o1, meta)
        t3 = time.perf_counter()
        out["ms"] = {"pre": (t1 - t0) * 1e3, "infer": (t2 - t1) * 1e3, "post": (t3 - t2) * 1e3, "total": (t3 - t0) * 1e3}
        return out


def draw(img, det, alpha=0.45):
    cols = [(0, 165, 255), (255, 0, 255), (255, 255, 0), (0, 0, 255), (200, 200, 200), (0, 220, 0), (30, 90, 160)]
    out = img.copy(); over = img.copy()
    for b, s, c, m in zip(det["boxes"], det["scores"], det["classes"], det["masks"]):
        over[m] = cols[c]
        x0, y0, x1, y1 = map(int, b); cv2.rectangle(out, (x0, y0), (x1, y1), cols[c], 2)
        cv2.putText(out, f"{NAMES[c]} {s:.2f}", (x0, max(14, y0 - 4)), 0, 0.5, cols[c], 2)
    return cv2.addWeighted(out, 1 - alpha, over, alpha, 0)
