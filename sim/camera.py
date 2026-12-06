"""Camera: render what the nadir camera sees from a pose, cut it into the 640 x 640 tiles the board receives.

Image axes: u to the drone's right, v towards the back (the top of the image is forward). Field axes: x right, y down.
The pose's yaw is the heading in field axes (0 = +x, 90 = +y).
"""
import math

import cv2
import numpy as np

from .config import FIELD_GSD_M, TILE, Camera


def cam_to_field(pose: dict, cam: Camera, field_gsd: float = FIELD_GSD_M) -> np.ndarray:
    """2 x 3 affine: camera pixel (u, v) -> field pixel, for a pose with x, y in metres, z (height) and yaw in degrees."""
    s = cam.gsd(pose["z"]) / field_gsd                   # field pixels per camera pixel
    th = math.radians(pose["yaw"])
    f = np.array([math.cos(th), math.sin(th)])           # forward, in field axes
    r = np.array([-math.sin(th), math.cos(th)])          # right
    c = np.array([pose["x"], pose["y"]]) / field_gsd     # centre, field pixels
    A = np.stack([r * s, -f * s], 1)                     # columns: field step per +u, per +v
    t = c - A @ np.array([cam.width_px / 2, cam.height_px / 2])
    return np.hstack([A, t[:, None]])


def footprint(pose: dict, cam: Camera, field_gsd: float = FIELD_GSD_M) -> np.ndarray:
    """The 4 image corners on the ground, field pixels (clockwise from top-left)."""
    M = cam_to_field(pose, cam, field_gsd)
    pts = np.array([[0, 0, 1], [cam.width_px, 0, 1], [cam.width_px, cam.height_px, 1], [0, cam.height_px, 1]], float)
    return pts @ M.T


def capture(field_img: np.ndarray, pose: dict, cam: Camera, rng: np.random.Generator | None = None,
            realism: bool = True, field_gsd: float = FIELD_GSD_M) -> np.ndarray:
    """The camera frame (height_px x width_px x 3, BGR) seen from the TRUE pose."""
    M = cam_to_field(pose, cam, field_gsd)
    img = cv2.warpAffine(field_img, M, (cam.width_px, cam.height_px), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                         borderMode=cv2.BORDER_REFLECT_101)
    if realism and rng is not None:
        img = degrade(img, pose, cam, rng)
    return img


def degrade(img: np.ndarray, pose: dict, cam: Camera, rng: np.random.Generator) -> np.ndarray:
    """Motion blur along the track (speed x exposure), exposure change, sensor noise. JPEG is applied per tile."""
    blur_px = pose.get("speed", 0.0) * cam.exposure_s / cam.gsd(pose["z"])
    if blur_px >= 1.0:
        k = int(round(blur_px)) | 1
        ker = np.zeros((k, k), np.float32); ker[:, k // 2] = 1.0 / k     # vertical in the image = along the track
        img = cv2.filter2D(img, -1, ker)
    gain = float(np.clip(rng.normal(1.0, 0.05), 0.85, 1.15))
    noise = rng.normal(0, 2.0, img.shape[:2] + (1,)).astype(np.float32)
    return np.clip(img.astype(np.float32) * gain + noise, 0, 255).astype(np.uint8)


def tiles(frame: np.ndarray, cam: Camera, quality: int | None = None, limit: int = 0) -> list[dict]:
    """640 x 640 tiles of a frame, JPEG-encoded as sent to the board: {"i", "u", "v", "jpeg"}."""
    q = quality or cam.jpeg_quality
    out = []
    for i, (u, v) in enumerate(cam.tiles()):
        ok, buf = cv2.imencode(".jpg", frame[v:v + TILE, u:u + TILE], [cv2.IMWRITE_JPEG_QUALITY, q])
        assert ok
        out.append({"i": i, "u": u, "v": v, "jpeg": buf.tobytes()})
        if limit and len(out) >= limit:
            break
    return out


def thumbnail(frame: np.ndarray, width: int = 960, quality: int = 80) -> bytes:
    h = round(frame.shape[0] * width / frame.shape[1])
    ok, buf = cv2.imencode(".jpg", cv2.resize(frame, (width, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes()
