"""Shared helpers for P1 (data preparation): read a YOLO-seg dataset and parse where each tile comes from."""
import re
import zlib
from pathlib import Path

import numpy as np

NAMES = ["Cardboard", "Fabrics", "Glass", "Metal", "Other", "Plastic", "Wood"]
EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def source(path):
    """(family, number, tile) of a Roboflow tile name.
    frame_4476_patch_1280_640 -> ("frame", 4476); renamed_DJI_0337_tile_0_8 -> ("dji", 337); 105 -> ("num", 105).
    Tiles of one photo/frame share (family, number); neighbouring numbers are neighbouring video frames or photos."""
    s = re.sub(r"_(jpg|jpeg|png)\.rf\..*$", "", Path(path).stem)
    m = re.match(r"frame_(\d+)_patch_(\d+)_(\d+)", s)
    if m:
        return "frame", int(m.group(1)), (int(m.group(2)), int(m.group(3)))
    m = re.match(r"renamed_DJI_(\d+)_tile_(\d+)_(\d+)", s)
    if m:
        return "dji", int(m.group(1)), (int(m.group(2)), int(m.group(3)))
    if s.isdigit():
        return "num", int(s), None
    return "other", zlib.crc32(s.encode()) % 10**6, None


def label_path(img):
    img = Path(img)
    return img.parent.parent / "labels" / (img.stem + ".txt")


def read_labels(img):
    """List of (class, Nx2 float array of normalised polygon points)."""
    p = label_path(img)
    out = []
    if p.exists():
        for line in p.read_text().split("\n"):
            v = line.split()
            if len(v) >= 7:
                out.append((int(v[0]), np.array(v[1:], float).reshape(-1, 2)))
    return out


def list_images(root):
    """All images of a YOLO dataset, any split folder (<split>/images)."""
    root = Path(root)
    return sorted(p for d in root.rglob("images") if d.is_dir() for p in d.iterdir() if p.suffix.lower() in EXT)


def poly_area_px(pts, w=640, h=640):
    x, y = pts[:, 0] * w, pts[:, 1] * h
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


# ---------------------------------------------------------------- image fingerprints for the leakage gate
def fingerprints(path):
    """Two small descriptors of one image.
    thumb: 32x32 grey thumbnail (finds plain copies).
    polar: the central disc in polar coordinates, FFT magnitude along the angle -> the same for any rotation or flip
           (finds the dataset's rotated copies; the disc stays inside the tile whatever the angle)."""
    import cv2
    g = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32)
    thumb = cv2.resize(g, (32, 32), interpolation=cv2.INTER_AREA).ravel()
    pol = cv2.warpPolar(g, (24, 96), (64, 64), 60, cv2.WARP_POLAR_LINEAR)  # rows = 96 angles, cols = 24 radii
    polar = np.log1p(np.abs(np.fft.rfft(pol, axis=0))[:16]).ravel()
    return _z(thumb), _z(polar)


def _z(v):
    v = v - v.mean()
    return (v / (np.linalg.norm(v) + 1e-6)).astype(np.float32)


def max_sim(A, B, chunk=1024):
    """For each row of A: best cosine similarity with any row of B, and its index."""
    best = np.full(len(A), -1.0, np.float32); arg = np.zeros(len(A), np.int64)
    for i in range(0, len(A), chunk):
        s = A[i:i + chunk] @ B.T
        arg[i:i + chunk] = s.argmax(1); best[i:i + chunk] = s.max(1)
    return best, arg
