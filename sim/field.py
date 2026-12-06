"""Build the survey field: a mosaic of real held-out drone tiles with their litter outlines in field coordinates.

Only tiles of the clean TEST split are used (never seen in training, P1 gate PASS). The dataset holds several copies of
some tiles (rotated with black corners, or flipped); one copy per source position is kept, the one without black
corners. Tiles from the same source photo or video frame are laid next to each other.

    python -m sim.field data/litter_p1 data/sim_field [--cols 14 --rows 7]

Writes field.jpg (full resolution, 5 mm/px), texture.jpg (4096 px wide, for the 3D view and the map) and field.json
(size, GSD, tiles, and every ground-truth object as a polygon in field pixels).
"""
import argparse, json, re
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from .config import FIELD_GSD_M, NAMES, TILE, Site

PATTERNS = [("frame", re.compile(r"^frame_(\d+)_patch_(\d+)_(\d+)_")),
            ("dji", re.compile(r"^renamed_DJI_(\d+)_tile_(\d+)_(\d+)_")),
            ("image", re.compile(r"^(\d+)_jpg"))]


def source_key(name: str):
    """(kind, source id, position) of a dataset tile, from its file name."""
    for kind, rx in PATTERNS:
        m = rx.match(name)
        if m:
            g = [int(v) for v in m.groups()]
            return kind, g[0], tuple(g[1:]) if len(g) > 1 else (0, 0)
    return "other", hash(name) % 10**9, (0, 0)


def black_border(img: np.ndarray, thr: int = 16) -> float:
    """Share of the 2-px border that is pure black. Rotated copies made by the uploader have black corner triangles."""
    b = np.concatenate([img[:2].reshape(-1, 3), img[-2:].reshape(-1, 3), img[:, :2].reshape(-1, 3), img[:, -2:].reshape(-1, 3)])
    return float((b.max(1) < thr).mean())


def block_of(key) -> tuple:
    """Neighbouring sources show the same ground (P1 blocks: 60 frame numbers, 10 photo or image numbers)."""
    kind, sid, _ = key
    return kind, sid // (60 if kind == "frame" else 10)


def read_polygons(label: Path):
    out = []
    if label.exists():
        for line in label.read_text().split("\n"):
            v = line.split()
            if len(v) >= 7:
                out.append((int(v[0]), np.array(v[1:], float).reshape(-1, 2) * TILE))
    return out


def pick_tiles(data: Path, sim_max: float = 0.95, per_block: int = 8):
    """Distinct, clean tiles of the test split, ordered by source then position.

    Rejected: rotated copies (black border), a second copy of the same source position, a tile overlapping one already
    kept from the same source, more than `per_block` tiles of one block of neighbouring sources, and any tile whose
    fingerprint (P1: grey thumbnail and rotation-invariant polar FFT) is closer than `sim_max` to a kept one.
    """
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p1"))
    from common import fingerprints

    groups = defaultdict(list)
    for p in sorted((data / "test" / "images").iterdir()):
        groups[source_key(p.name)].append(p)
    kinds = {"frame": 0, "dji": 1, "image": 2, "other": 3}
    chosen, thumbs, polars, per = [], [], [], defaultdict(list)
    for key in sorted(groups, key=lambda k: (kinds[k[0]], k[1], k[2][1], k[2][0])):
        best = None
        for p in groups[key]:
            img = cv2.imread(str(p))
            if img is None or img.shape[:2] != (TILE, TILE):
                continue
            b = black_border(img)
            if best is None or b < best[0]:
                best = (b, p)
        if best is None or best[0] > 0.002:
            continue
        blk = block_of(key)
        if len(per[blk]) >= per_block:
            continue
        if any(k[1] == key[1] and abs(k[2][0] - key[2][0]) < TILE and abs(k[2][1] - key[2][1]) < TILE
               for k in per[blk] if key[0] in ("frame", "dji")):
            continue
        t, q = fingerprints(best[1])
        if thumbs and max(float((np.array(thumbs) @ t).max()), float((np.array(polars) @ q).max())) > sim_max:
            continue
        chosen.append((key, best[1])); thumbs.append(t); polars.append(q); per[blk].append(key)
    return chosen


def build(data: Path, out: Path, cols: int, rows: int, texture_w: int = 4096):
    tiles = pick_tiles(data)
    n = min(len(tiles), cols * rows)
    rows = n // cols
    assert rows >= 2, f"only {len(tiles)} usable test tiles"
    tiles = tiles[:cols * rows]
    W, H = cols * TILE, rows * TILE
    mosaic = np.zeros((H, W, 3), np.uint8)
    objects, placed = [], []
    for i, (key, p) in enumerate(tiles):
        x0, y0 = (i % cols) * TILE, (i // cols) * TILE
        mosaic[y0:y0 + TILE, x0:x0 + TILE] = cv2.imread(str(p))
        placed.append({"name": p.name, "x": x0, "y": y0, "source": f"{key[0]}_{key[1]}"})
        for c, poly in read_polygons(data / "test" / "labels" / (p.stem + ".txt")):
            q = poly + [x0, y0]
            area = float(cv2.contourArea(q.astype(np.float32)))
            if area < 4:
                continue
            objects.append({"id": len(objects), "cls": c, "name": NAMES[c], "tile": i,
                            "poly": np.round(q, 1).tolist(), "area_px": round(area, 1),
                            "cx": round(float(q[:, 0].mean()), 1), "cy": round(float(q[:, 1].mean()), 1)})
    out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out / "field.jpg"), mosaic, [cv2.IMWRITE_JPEG_QUALITY, 95])
    th = round(H * texture_w / W)
    cv2.imwrite(str(out / "texture.jpg"), cv2.resize(mosaic, (texture_w, th), interpolation=cv2.INTER_AREA),
                [cv2.IMWRITE_JPEG_QUALITY, 85])
    site = Site()
    meta = {"version": 1, "width_px": W, "height_px": H, "gsd_m": FIELD_GSD_M,
            "width_m": W * FIELD_GSD_M, "height_m": H * FIELD_GSD_M, "cols": cols, "rows": rows,
            "texture": {"file": "texture.jpg", "width_px": texture_w, "height_px": th},
            "site": {"name": site.name, "origin_lat": site.origin_lat, "origin_lon": site.origin_lon,
                     "heading_deg": site.heading_deg},
            "source": "clean test split (data/p1_split/test.txt), unseen in training",
            "names": NAMES, "tiles": placed, "objects": objects,
            "counts": {nm: sum(o["cls"] == c for o in objects) for c, nm in enumerate(NAMES)}}
    (out / "field.json").write_text(json.dumps(meta))
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", type=Path, help="P1 dataset folder (litter_p1) with test/images and test/labels")
    ap.add_argument("out", type=Path)
    ap.add_argument("--cols", type=int, default=14); ap.add_argument("--rows", type=int, default=7)
    a = ap.parse_args()
    m = build(a.data, a.out, a.cols, a.rows)
    print(f"field {m['cols']} x {m['rows']} tiles = {m['width_m']:.1f} x {m['height_m']:.1f} m, "
          f"{len(m['objects'])} litter objects: {m['counts']}")


if __name__ == "__main__":
    main()
