"""CoastEye pipeline: one RGB frame -> coast map (CoastSeg) + litter outlines (YOLO-seg) -> PosidoniaGuard cells.

Used by export_web.py (site data) and edge/coasteye_edge.py (live on the Raspberry Pi).

    from pipeline import Pipeline, to_web
    pipe = Pipeline(device='cpu', coast_size=644, yolo_imgsz=640)
    r = pipe.run(rgb_uint8)            # r['lab'] (H,W) class map, r['lit'] litter, r['cells'], r['ms'] timings
    frame = to_web(r)                  # JSON-ready dict in the site's DroneFrame format (normalised coordinates)
"""
import io, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from posidonia_guard import analyze, COAST  # noqa: E402

# same colours as the site legend (web/src/lib/data.ts COAST)
COAST_RGB = np.array([(233, 214, 160), (128, 132, 138), (40, 90, 200), (150, 96, 44), (40, 200, 110), (186, 164, 214)], np.uint8)
GSD, CELL = 0.0016, 0.256          # m/px of a 640 px drone tile at ~5 m; 160 px cells = exact 4x4 grid


class Pipeline:
    def __init__(self, coast_weights=f"{HERE}/weights/coast_head.pt", yolo_weights=f"{HERE}/weights/litter_yolo26s-seg.pt",
                 device=None, coast_size=644, yolo_imgsz=640, conf=0.55, threads=None):
        import torch
        if threads:
            torch.set_num_threads(threads)
            try: torch.set_num_interop_threads(1)
            except RuntimeError: pass
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        from coast_seg import CoastSeg
        from ultralytics import YOLO
        self.coast = CoastSeg(coast_weights, device=self.device, size=coast_size)
        self.yolo = YOLO(yolo_weights, task='segment')     # .pt, or an exported *_ncnn_model / .onnx folder for the Pi
        self.names = {int(k): ('Cardboard' if v == 'Cardboar' else v) for k, v in self.yolo.names.items()}
        self.imgsz, self.conf = yolo_imgsz, conf
        self.yolo_device = self.device if str(yolo_weights).endswith('.pt') else 'cpu'

    def litter(self, rgb):
        r = self.yolo.predict(np.ascontiguousarray(rgb[:, :, ::-1]),  # ultralytics reads numpy as BGR
                               imgsz=self.imgsz, conf=self.conf, device=self.yolo_device, verbose=False, retina_masks=False)[0]
        if r.masks is None: return []
        return [(int(c), float(s), [tuple(map(float, p)) for p in poly])
                for c, s, poly in zip(r.boxes.cls, r.boxes.conf, r.masks.xy) if len(poly) > 2]

    def run(self, rgb, lab=None, keep=None):
        """rgb: uint8 HxWx3. lab: reuse a previous coast map (skip the coast model on this frame).
        keep: optional filter on the litter list before the Guard decides (live temporal smoothing)."""
        ms = {}
        t = time.perf_counter()
        if lab is None:
            lab, _ = self.coast.predict(rgb); ms['coast'] = (time.perf_counter() - t) * 1000
        t = time.perf_counter(); lit = self.litter(rgb); ms['litter'] = (time.perf_counter() - t) * 1000
        if keep: lit = keep(lit)
        t = time.perf_counter(); cells = analyze(lab, lit, gsd=GSD * 640 / rgb.shape[1], cell=CELL); ms['guard'] = (time.perf_counter() - t) * 1000
        return dict(lab=lab, lit=lit, cells=cells, ms={k: round(v, 1) for k, v in ms.items()}, names=self.names, w=rgb.shape[1], h=rgb.shape[0])


def square(rgb, size=640):
    """Centre-crop to a square and resize, so any camera frame looks like a 640 px drone tile."""
    h, w = rgb.shape[:2]; s = min(h, w); y, x = (h - s) // 2, (w - s) // 2
    return np.asarray(Image.fromarray(rgb[y:y + s, x:x + s]).resize((size, size), Image.BILINEAR))


def coast_png(lab, alpha=255):
    """Class map -> RGBA PNG bytes in the site's legend colours."""
    a = np.dstack([COAST_RGB[np.minimum(lab, 5)], np.full(lab.shape, alpha, np.uint8)])
    b = io.BytesIO(); Image.fromarray(a).save(b, 'PNG', optimize=False, compress_level=3); return b.getvalue()


def to_web(r, poly_step=1):
    """Pipeline result -> the site's DroneFrame fields (all coordinates normalised 0..1)."""
    W, H, lab, names = r['w'], r['h'], r['lab'], r['names']
    return dict(
        w=W, h=H, coast={k: round(float((lab == i).mean()), 4) for i, k in enumerate(COAST)},
        litter=[dict(cls=names.get(c, str(c)), conf=round(s, 3), poly=[[round(x / W, 4), round(y / H, 4)] for x, y in poly[::poly_step]])
                for c, s, poly in r['lit']],
        cells=[dict(box=[round(v / (W if k % 2 == 0 else H), 4) for k, v in enumerate(cl['box'])], action=cl['action'], reason=cl['reason'],
                    n=cl['c']['n_litter'], frac={k: round(v, 3) for k, v in cl['c']['frac'].items()}) for cl in r['cells']],
        ms=r['ms'])
