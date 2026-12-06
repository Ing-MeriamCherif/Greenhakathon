"""Online co-registration of captures (what survey software does before mapping).

GNSS error moves each capture on the map by up to about a metre, so one object seen in two overlapping captures lands
in two places. Each new capture is warped into a low-resolution, field-aligned mosaic with its ESTIMATED pose and its
overlap with the mosaic so far is matched (ORB features, RANSAC similarity); the transform found corrects the pose
(position, heading, height) before its detections are mapped. The first capture anchors the map: relative errors vanish, the absolute GNSS error of the anchor remains.
The mosaic is also what the console shows as the map the drone has built.
"""
import math

import cv2
import numpy as np

from .camera import cam_to_field
from .config import Camera

SCALE = 4                    # mosaic pixel = 4 field pixels (2 cm)


class Registrar:
    def __init__(self, field_w_px: int, field_h_px: int, cam: Camera, gsd: float, max_shift_m: float = 1.5,
                 min_overlap_px: int = 2000, min_inliers: int = 25):
        self.cam, self.gsd = cam, gsd
        self.W, self.H = math.ceil(field_w_px / SCALE), math.ceil(field_h_px / SCALE)
        self.mosaic = np.zeros((self.H, self.W, 3), np.uint8)
        self.filled = np.zeros((self.H, self.W), np.uint8)
        self.max_shift = max_shift_m / gsd / SCALE
        self.min_overlap, self.min_inliers = min_overlap_px, min_inliers
        self.log: list[dict] = []

    def _warp(self, frame_small: np.ndarray, pose: dict, small: float):
        """Frame (already downscaled by `small`) -> mosaic canvas + mask, placed with `pose`."""
        M = cam_to_field(pose, self.cam, self.gsd).copy()           # camera px -> field px
        M[:, :2] /= small                                            # small-frame px -> field px
        M /= SCALE                                                   # -> mosaic px
        M = np.vstack([M, [0, 0, 1]])
        img = cv2.warpPerspective(frame_small, M, (self.W, self.H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
        mask = cv2.warpPerspective(np.full(frame_small.shape[:2], 255, np.uint8), M, (self.W, self.H),
                                   flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT)
        mask = cv2.erode(mask, np.ones((5, 5), np.uint8))
        return img, mask > 0

    def register(self, frame: np.ndarray, pose: dict) -> tuple[dict, dict]:
        """Returns (corrected pose, info). Updates the mosaic with the frame placed at the corrected pose.

        ORB features of the new capture (placed with its estimated pose) are matched to the mosaic in their overlap;
        RANSAC fits a rotation + translation + scale. That transform corrects the pose: position, heading and height.
        """
        small = self.cam.gsd(pose["z"]) / self.gsd / SCALE          # frame px per mosaic px (about 1/4 at 11 m)
        fs = cv2.resize(frame, None, fx=small, fy=small, interpolation=cv2.INTER_AREA)
        img, mask = self._warp(fs, pose, small)
        ov = mask & (self.filled > 0)
        info = {"overlap_px": int(ov.sum()), "dx_m": 0.0, "dy_m": 0.0, "dyaw_deg": 0.0, "scale": 1.0,
                "inliers": 0, "applied": False}
        corrected = dict(pose)
        if info["overlap_px"] >= self.min_overlap:
            T, inl = self._match(self.mosaic, img, ov)
            info["inliers"] = inl
            if T is not None:
                rot = math.degrees(math.atan2(T[1, 0], T[0, 0])); sc = math.hypot(T[0, 0], T[1, 0])
                cx, cy = pose["x"] / self.gsd / SCALE, pose["y"] / self.gsd / SCALE
                nx, ny = T @ np.array([cx, cy, 1.0])
                shift = math.hypot(nx - cx, ny - cy)
                if shift <= self.max_shift and abs(rot) <= 5 and abs(sc - 1) <= 0.05:
                    corrected["x"] = nx * SCALE * self.gsd; corrected["y"] = ny * SCALE * self.gsd
                    corrected["yaw"] = pose["yaw"] + rot; corrected["z"] = pose["z"] * sc
                    info.update(dx_m=round(corrected["x"] - pose["x"], 3), dy_m=round(corrected["y"] - pose["y"], 3),
                                dyaw_deg=round(rot, 3), scale=round(sc, 4), applied=True)
                    img, mask = self._warp(fs, corrected, small)
        self.mosaic[mask] = img[mask]
        self.filled[mask] = 1
        self.log.append(info)
        return corrected, info

    def _match(self, ref: np.ndarray, new: np.ndarray, ov: np.ndarray):
        """Similarity transform (2 x 3) taking `new` mosaic coordinates onto `ref`, from ORB + RANSAC, or None."""
        ys, xs = np.nonzero(ov)
        pad = 40
        y0, y1 = max(ys.min() - pad, 0), min(ys.max() + 1 + pad, ov.shape[0])
        x0, x1 = max(xs.min() - pad, 0), min(xs.max() + 1 + pad, ov.shape[1])
        m = cv2.dilate(ov[y0:y1, x0:x1].astype(np.uint8) * 255, np.ones((2 * pad + 1, 2 * pad + 1), np.uint8))
        ga = cv2.cvtColor(ref[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        gb = cv2.cvtColor(new[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        ma = m & (self.filled[y0:y1, x0:x1] * 255); mb = m & ((new[y0:y1, x0:x1].max(2) > 0).astype(np.uint8) * 255)
        orb = cv2.ORB_create(nfeatures=3000, fastThreshold=7)
        ka, da = orb.detectAndCompute(ga, ma); kb, db = orb.detectAndCompute(gb, mb)
        if da is None or db is None or len(ka) < 20 or len(kb) < 20:
            return None, 0
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(db, da, k=2)
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < 0.8 * p[1].distance]
        if len(good) < self.min_inliers:
            return None, len(good)
        pb = np.float32([kb[g.queryIdx].pt for g in good]) + [x0, y0]
        pa = np.float32([ka[g.trainIdx].pt for g in good]) + [x0, y0]
        T, inl = cv2.estimateAffinePartial2D(pb, pa, method=cv2.RANSAC, ransacReprojThreshold=2.0, maxIters=4000,
                                             confidence=0.999)
        n = int(inl.sum()) if inl is not None else 0
        if T is None or n < self.min_inliers:
            return None, n
        return T, n

    def preview(self, width: int = 1600, quality: int = 80) -> bytes:
        h = round(self.H * width / self.W)
        ok, buf = cv2.imencode(".jpg", cv2.resize(self.mosaic, (width, h), interpolation=cv2.INTER_AREA),
                               [cv2.IMWRITE_JPEG_QUALITY, quality])
        return buf.tobytes()
