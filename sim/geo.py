"""From the board's masks to a litter map.

1. Decode each mask (packed bits, cropped to the box), outline it, move it from tile to image to field pixels with the
   ESTIMATED pose (GNSS, barometer, compass): GNSS error moves the whole capture on the map, as on a real drone.
2. Merge detections into map items: the same object seen in two overlapping captures, or cut in two by a tile edge,
   becomes one item.
3. Export: field metres, WGS84 longitude / latitude (GeoJSON), CSV.
"""
import base64, math
from dataclasses import dataclass, field

import cv2
import numpy as np

from .camera import cam_to_field
from .config import FIELD_GSD_M, NAMES, Camera

EARTH_R = 6378137.0


def decode_mask(m: dict) -> np.ndarray:
    """{"x", "y", "w", "h", "bits": base64 of packed bits (row-major, most significant bit first)} -> bool (h, w)."""
    w, h = int(m["w"]), int(m["h"])
    raw = np.frombuffer(base64.b64decode(m["bits"]), np.uint8)
    return np.unpackbits(raw)[:w * h].reshape(h, w).astype(bool)


def encode_mask(mask: np.ndarray, x: int, y: int) -> dict:
    return {"x": int(x), "y": int(y), "w": int(mask.shape[1]), "h": int(mask.shape[0]),
            "bits": base64.b64encode(np.packbits(mask.astype(np.uint8).ravel()).tobytes()).decode()}


def mask_polygon(mask: np.ndarray, eps: float = 1.0) -> np.ndarray | None:
    """Outline of the largest piece of a mask, (N, 2) float pixels, or None."""
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    if cv2.contourArea(c) < 6:
        return None
    p = cv2.approxPolyDP(c, eps, True).reshape(-1, 2).astype(np.float64)
    return p if len(p) >= 3 else None


def field_to_lonlat(x_m: float, y_m: float, site: dict) -> tuple[float, float]:
    """Field metres (x east, y south of the top-left corner, rotated by heading) -> WGS84 longitude, latitude."""
    h = math.radians(site.get("heading_deg", 0.0))
    e = x_m * math.cos(h) + y_m * math.sin(h)
    n = -(-x_m * math.sin(h) + y_m * math.cos(h))
    lat = site["origin_lat"] + math.degrees(n / EARTH_R)
    lon = site["origin_lon"] + math.degrees(e / (EARTH_R * math.cos(math.radians(site["origin_lat"]))))
    return lon, lat


@dataclass
class Detection:
    capture: int
    tile: int
    cls: int
    score: float
    poly: np.ndarray             # field pixels (estimated pose)
    edge: bool                   # touches a tile edge (may be cut)


@dataclass
class Item:
    id: int
    dets: list[Detection] = field(default_factory=list)
    _poly: np.ndarray | None = field(default=None, repr=False, compare=False)

    def add(self, det: Detection):
        self.dets.append(det); self._poly = None

    @property
    def score(self) -> float:
        return max(d.score for d in self.dets)

    @property
    def cls(self) -> int:
        votes = np.zeros(len(NAMES))
        for d in self.dets:
            votes[d.cls] += d.score
        return int(votes.argmax())

    def best_capture(self) -> int:
        return max(self.dets, key=lambda d: d.score).capture

    def polygon(self) -> np.ndarray:
        """Outline from the capture where the item scored best; pieces cut by tile edges in that capture are joined."""
        if self._poly is None:
            cap = self.best_capture()
            parts = [d.poly for d in self.dets if d.capture == cap]
            self._poly = parts[0] if len(parts) == 1 else union_polygon(parts)
        return self._poly

    def centroid(self) -> np.ndarray:
        p = self.polygon()
        return p.mean(0)

    def views(self) -> int:
        return len({d.capture for d in self.dets})


def _bbox(p: np.ndarray, pad: float = 0.0):
    return p[:, 0].min() - pad, p[:, 1].min() - pad, p[:, 0].max() + pad, p[:, 1].max() + pad


def _raster(polys: list[np.ndarray], x0: float, y0: float, w: int, h: int) -> list[np.ndarray]:
    out = []
    for p in polys:
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [np.round(p - [x0, y0]).astype(np.int32)], 1)
        out.append(m.astype(bool))
    return out


def overlap(a: np.ndarray, b: np.ndarray, dilate: int = 0) -> tuple[float, float]:
    """(IoU, intersection / smaller area) of two field-pixel polygons; `dilate` grows both (touching pieces)."""
    ax0, ay0, ax1, ay1 = _bbox(a, dilate); bx0, by0, bx1, by1 = _bbox(b, dilate)
    if ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0:
        return 0.0, 0.0
    x0, y0 = math.floor(min(ax0, bx0)), math.floor(min(ay0, by0))
    w, h = math.ceil(max(ax1, bx1) - x0) + 2, math.ceil(max(ay1, by1) - y0) + 2
    if w * h > 4_000_000:
        return 0.0, 0.0
    ma, mb = _raster([a, b], x0, y0, w, h)
    if dilate:
        k = np.ones((2 * dilate + 1, 2 * dilate + 1), np.uint8)
        ma = cv2.dilate(ma.astype(np.uint8), k).astype(bool); mb = cv2.dilate(mb.astype(np.uint8), k).astype(bool)
    inter = float((ma & mb).sum()); sa, sb = float(ma.sum()), float(mb.sum())
    if inter == 0:
        return 0.0, 0.0
    return inter / (sa + sb - inter), inter / max(min(sa, sb), 1.0)


def union_polygon(polys: list[np.ndarray], close: int = 3) -> np.ndarray:
    xs = np.concatenate(polys)
    x0, y0 = math.floor(xs[:, 0].min()) - close - 1, math.floor(xs[:, 1].min()) - close - 1
    w = math.ceil(xs[:, 0].max() - x0) + close + 2; h = math.ceil(xs[:, 1].max() - y0) + close + 2
    m = np.zeros((h, w), np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.round(p - [x0, y0]).astype(np.int32)], 1)
    if close:
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((2 * close + 1, 2 * close + 1), np.uint8))
    p = mask_polygon(m.astype(bool))
    return (p + [x0, y0]) if p is not None else xs


class MapBuilder:
    """Accumulates detections from all captures into unique litter items."""

    def __init__(self, cam: Camera, field_w_px: int, field_h_px: int, field_gsd: float = FIELD_GSD_M,
                 iou_merge: float = 0.2, contain_merge: float = 0.5, edge_px: int = 3, shift_tol_m: float = 1.0,
                 shape_iou: float = 0.3):
        """shift_tol_m: how far GNSS error can move the same object between two captures (merge radius);
        shape_iou: IoU two sightings need once their centres are aligned (same size and shape = same object)."""
        self.cam, self.W, self.H, self.gsd = cam, field_w_px, field_h_px, field_gsd
        self.iou_merge, self.contain_merge, self.edge_px = iou_merge, contain_merge, edge_px
        self.shift_tol_px, self.shape_iou = shift_tol_m / field_gsd, shape_iou
        self.items: list[Item] = []
        self.n_det = 0

    def tile_detections(self, result: dict, capture: int, tile: dict, est_pose: dict, tile_size: int = 640) -> list[Detection]:
        """Board result for one tile -> detections in field pixels (estimated pose). Drops those outside the field."""
        M = cam_to_field(est_pose, self.cam, self.gsd)
        out = []
        for d in result.get("dets", []):
            m = decode_mask(d["m"])
            p = mask_polygon(m)
            if p is None:
                continue
            p = p + [d["m"]["x"], d["m"]["y"]]                                   # tile pixels
            b = d["b"]
            edge = min(b[0], b[1]) <= self.edge_px or max(b[2], b[3]) >= tile_size - self.edge_px
            img = p + [tile["u"], tile["v"]]                                     # image pixels
            fp = np.hstack([img, np.ones((len(img), 1))]) @ M.T                 # field pixels
            c = fp.mean(0)
            if not (0 <= c[0] < self.W and 0 <= c[1] < self.H):
                continue
            out.append(Detection(capture, tile["i"], int(d["c"]), float(d["s"]), fp, bool(edge)))
        return out

    def add(self, dets: list[Detection]) -> list[Item]:
        """Merge new detections into the map; returns the items created or changed."""
        touched = []
        for det in dets:
            self.n_det += 1
            best, best_v = None, 0.0
            dc = det.poly.mean(0)
            bx = _bbox(det.poly, max(40.0, self.shift_tol_px))
            for it in self.items:
                ip = it.polygon()
                ib = _bbox(ip)
                if ib[2] < bx[0] or bx[2] < ib[0] or ib[3] < bx[1] or bx[3] < ib[1]:
                    continue
                same_cap = any(d.capture == det.capture for d in it.dets)
                if same_cap:
                    # same capture: only pieces of one object cut by a tile edge can belong together
                    if not det.edge or not any(d.edge and d.capture == det.capture and d.tile != det.tile for d in it.dets):
                        continue
                    iou, cont = overlap(ip, det.poly, dilate=4)
                    v = cont if cont > 0 else 0.0
                else:
                    iou, cont = overlap(ip, det.poly)
                    v = max(iou, cont * 0.99) if (iou >= self.iou_merge or cont >= self.contain_merge) else 0.0
                    if v == 0.0:
                        # GNSS moved the whole capture: same shape and size within the shift tolerance = same object
                        dist = float(np.linalg.norm(ip.mean(0) - dc))
                        if dist <= self.shift_tol_px:
                            s_iou, _ = overlap(ip - ip.mean(0) + dc, det.poly)
                            if s_iou >= self.shape_iou:
                                v = s_iou * (1 - 0.5 * dist / self.shift_tol_px)
                if v > best_v:
                    best, best_v = it, v
            if best is None:
                best = Item(len(self.items)); self.items.append(best)
            best.add(det)
            if best not in touched:
                touched.append(best)
        return touched

    # ------------------------------------------------------------------ exports
    def item_dict(self, it: Item, site: dict) -> dict:
        p = it.polygon(); c = p.mean(0)
        area_m2 = float(cv2.contourArea(p.astype(np.float32))) * self.gsd ** 2
        lon, lat = field_to_lonlat(c[0] * self.gsd, c[1] * self.gsd, site)
        return {"id": it.id, "cls": it.cls, "name": NAMES[it.cls], "score": round(it.score, 3), "views": it.views(),
                "n_dets": len(it.dets), "cx": round(float(c[0]), 1), "cy": round(float(c[1]), 1),
                "x_m": round(float(c[0]) * self.gsd, 3), "y_m": round(float(c[1]) * self.gsd, 3),
                "lon": round(lon, 8), "lat": round(lat, 8), "area_m2": round(area_m2, 4),
                "poly": np.round(p, 1).tolist()}

    def geojson(self, site: dict) -> dict:
        feats = []
        for it in self.items:
            d = self.item_dict(it, site)
            ring = [list(field_to_lonlat(x * self.gsd, y * self.gsd, site)) for x, y in d["poly"]]
            ring.append(ring[0])
            props = {k: d[k] for k in ("id", "name", "score", "views", "area_m2", "x_m", "y_m")}
            feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]}, "properties": props})
        return {"type": "FeatureCollection", "features": feats}

    def csv(self, site: dict) -> str:
        rows = ["id,class,score,views,lon,lat,x_m,y_m,area_m2"]
        for it in self.items:
            d = self.item_dict(it, site)
            rows.append(f"{d['id']},{d['name']},{d['score']},{d['views']},{d['lon']},{d['lat']},{d['x_m']},{d['y_m']},{d['area_m2']}")
        return "\n".join(rows) + "\n"
