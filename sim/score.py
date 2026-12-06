"""Score the litter map of a mission against the dataset's own outlines (ground truth), the way a survey is judged:
did we find each item, where, and as what?

- Ground-truth items count only if they lie in the ground the board actually processed (true footprints of the
  processed tiles): an item under a dropped frame is a coverage loss, reported separately.
- Map items are matched to ground-truth items one to one, nearest centroids first, within a geolocation tolerance
  (3 x the GNSS error + 0.25 m for the item's own size).
"""
import cv2
import numpy as np

from .config import NAMES

COVER_SCALE = 8                      # coverage raster: 1 cell = 8 field pixels (4 cm)


class Coverage:
    def __init__(self, field_w_px: int, field_h_px: int):
        self.w, self.h = field_w_px // COVER_SCALE + 1, field_h_px // COVER_SCALE + 1
        self.processed = np.zeros((self.h, self.w), np.uint8)
        self.planned = np.zeros((self.h, self.w), np.uint8)

    def add(self, quad: np.ndarray, processed: bool):
        q = np.round(quad / COVER_SCALE).astype(np.int32)
        cv2.fillPoly(self.planned, [q], 1)
        if processed:
            cv2.fillPoly(self.processed, [q], 1)

    def contains(self, x_px: float, y_px: float) -> bool:
        i, j = int(y_px // COVER_SCALE), int(x_px // COVER_SCALE)
        return 0 <= i < self.h and 0 <= j < self.w and bool(self.processed[i, j])

    def share(self) -> dict:
        n = self.w * self.h
        return {"processed": round(float(self.processed.mean()), 4), "imaged": round(float(self.planned.mean()), 4),
                "cells": n}


def match(items: list[dict], gt: list[dict], gsd: float, tol_m: float):
    """Greedy one-to-one matching on centroid distance. Returns [(item_index, gt_index, distance_m)]."""
    if not items or not gt:
        return []
    a = np.array([[i["cx"], i["cy"]] for i in items], float)
    b = np.array([[g["cx"], g["cy"]] for g in gt], float)
    d = np.linalg.norm(a[:, None] - b[None], axis=2) * gsd
    pairs = np.argwhere(d <= tol_m)
    pairs = pairs[np.argsort(d[pairs[:, 0], pairs[:, 1]])]
    used_i, used_g, out = set(), set(), []
    for i, g in pairs:
        if i in used_i or g in used_g:
            continue
        used_i.add(i); used_g.add(g); out.append((int(i), int(g), float(d[i, g])))
    return out


def _ratio(a: float, b: float):
    return round(a / b, 4) if b else None


def score(items: list[dict], gt_all: list[dict], cover: Coverage, gsd: float, gnss_sigma_m: float) -> dict:
    tol = 3 * gnss_sigma_m + 0.25
    gt = [g for g in gt_all if cover.contains(g["cx"], g["cy"])]
    missed_by_coverage = len(gt_all) - len(gt)
    m = match(items, gt, gsd, tol)
    tp = len(m); fp = len(items) - tp; fn = len(gt) - tp
    p, r = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    f1 = round(2 * p * r / (p + r), 4) if p and r else 0.0
    cls_ok = sum(items[i]["cls"] == gt[g]["cls"] for i, g, _ in m)
    err = np.array([d for _, _, d in m]) if m else np.zeros(0)
    per = {}
    for c, n in enumerate(NAMES):
        g_c = sum(g["cls"] == c for g in gt)
        i_c = sum(i["cls"] == c for i in items)
        found = sum(gt[g]["cls"] == c for _, g, _ in m)
        right = sum(gt[g]["cls"] == c and items[i]["cls"] == c for i, g, _ in m)
        per[n] = {"gt": g_c, "mapped": i_c, "found": found, "found_right_class": right,
                  "recall": _ratio(found, g_c), "class_recall": _ratio(right, g_c)}
    matched_gt = {g for _, g, _ in m}
    matched_items = {i for i, _, _ in m}
    return {"tolerance_m": round(tol, 3), "gt_in_field": len(gt_all), "gt_in_processed_ground": len(gt),
            "gt_missed_by_coverage": missed_by_coverage, "map_items": len(items),
            "tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f1,
            "class_accuracy": _ratio(cls_ok, tp), "class_aware_recall": _ratio(cls_ok, len(gt)),
            "geo_error_m": {"mean": round(float(err.mean()), 3) if len(err) else None,
                            "p95": round(float(np.percentile(err, 95)), 3) if len(err) else None},
            "count_error": len(items) - len(gt), "per_class": per,
            "matches": [{"item": items[i]["id"], "gt": gt[g]["id"], "dist_m": round(d, 3)} for i, g, d in m],
            "missed_gt": [g["id"] for k, g in enumerate(gt) if k not in matched_gt],
            "false_items": [items[k]["id"] for k in range(len(items)) if k not in matched_items]}
