"""P1 step 4: dataset statistics (before / after balancing) and mask quality control, for the report.

Usage: python p1/stats_and_check.py <official_dir> <dataset_dir> <report_dir>
Writes:
  class_counts.png        objects per class: official train, clean train (before balancing), balanced train
  splits.png              objects per class in the clean val / test sets and the official test
  object_sizes.png        share of small / medium / large objects per class (COCO sizes, in pixels at 640x640)
  stats.json              all the numbers
  label_checks.json       automatic checks of every polygon (too few points, tiny, out of the image, duplicates)
  mask_check_*.jpg        contact sheets of random images with their masks drawn, for the visual check
  copy_paste_check.jpg    contact sheet of balanced (copy-paste) images with their masks
"""
import collections, json, os, sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import NAMES, read_labels, poly_area_px  # noqa: E402

COLS = [(0, 165, 255), (255, 0, 255), (255, 255, 0), (0, 0, 255), (200, 200, 200), (0, 220, 0), (30, 90, 160)]


def images(d):
    return sorted((Path(d) / "images").iterdir()) if (Path(d) / "images").is_dir() else []


def count(imgs, drop_cp=False):
    c = np.zeros(7, int); sizes = np.zeros((7, 3), int); n = 0
    for p in imgs:
        if drop_cp and p.name.startswith("cp_"): continue
        n += 1
        for k, pts in read_labels(p):
            c[k] += 1; a = poly_area_px(pts)
            sizes[k, 0 if a < 32 ** 2 else 1 if a < 96 ** 2 else 2] += 1
    return n, c, sizes


def sheet(imgs, out, title, rng, n=12, cols=4):
    pick = [imgs[i] for i in rng.choice(len(imgs), min(n, len(imgs)), replace=False)]
    tiles = []
    for p in pick:
        im = cv2.imread(str(p)); over = im.copy()
        for k, pts in read_labels(p):
            q = np.round(pts * [im.shape[1], im.shape[0]]).astype(np.int32)
            cv2.fillPoly(over, [q], COLS[k]); cv2.polylines(im, [q], True, COLS[k], 2)
            x, y = q.min(0); cv2.putText(im, NAMES[k], (int(x), max(14, int(y) - 4)), 0, 0.55, COLS[k], 2)
        im = cv2.addWeighted(im, 0.75, over, 0.25, 0)
        im = cv2.resize(im, (400, 400))
        cv2.rectangle(im, (0, 0), (400, 22), (0, 0, 0), -1); cv2.putText(im, p.name[:44], (4, 16), 0, 0.42, (255, 255, 255), 1)
        tiles.append(im)
    while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
    grid = np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])
    head = np.zeros((40, grid.shape[1], 3), np.uint8)
    cv2.putText(head, title, (8, 28), 0, 0.8, (255, 255, 255), 2)
    legend = "  ".join(NAMES)
    cv2.putText(head, legend, (grid.shape[1] - 640, 28), 0, 0.55, (200, 200, 200), 1)
    cv2.imwrite(str(out), np.vstack([head, grid]), [cv2.IMWRITE_JPEG_QUALITY, 88])


def label_checks(dirs):
    rep = collections.Counter(); ex = collections.defaultdict(list)
    for d in dirs:
        for p in images(d):
            labs = read_labels(p); seen = set()
            if not labs: rep["image_without_label"] += 1; ex["image_without_label"].append(p.name)
            for k, pts in labs:
                rep["objects"] += 1
                key = (k, tuple(np.round(pts.ravel(), 4)))
                if key in seen: rep["duplicate_polygon"] += 1; ex["duplicate_polygon"].append(p.name)
                seen.add(key)
                if not 0 <= k < 7: rep["bad_class"] += 1; ex["bad_class"].append(p.name)
                if len(pts) < 3: rep["under_3_points"] += 1; ex["under_3_points"].append(p.name)
                if (pts < -0.01).any() or (pts > 1.01).any(): rep["outside_image"] += 1; ex["outside_image"].append(p.name)
                if poly_area_px(pts) < 16: rep["tiny_under_16px"] += 1; ex["tiny_under_16px"].append(p.name)
            # one object labelled twice (masks overlapping with IoU > 0.6), same or conflicting class
            if len(labs) > 1 and not p.name.startswith("cp_"):
                ms = []
                for _, pts in labs:
                    m = np.zeros((640, 640), np.uint8)
                    cv2.fillPoly(m, [np.round(pts * 640).astype(np.int32)], 1); ms.append(m.astype(bool))
                for i in range(len(labs)):
                    for j in range(i + 1, len(labs)):
                        inter = (ms[i] & ms[j]).sum()
                        if inter and inter / (ms[i] | ms[j]).sum() > 0.6:
                            k = "double_label_same_class" if labs[i][0] == labs[j][0] else "double_label_conflicting_class"
                            rep[k] += 1; ex[k].append(f"{Path(d).name}/{p.name}")
    return dict(rep), {k: v[:20] for k, v in ex.items()}


def main():
    OFF, D, R = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); R.mkdir(parents=True, exist_ok=True)
    rng = np.random.RandomState(0)
    st = {}
    sets = {"official_train": OFF / "train", "official_valid": OFF / "valid", "official_test": OFF / "test",
            "clean_val": D / "val", "clean_test": D / "test"}
    for k, d in sets.items():
        n, c, s = count(images(d)); st[k] = dict(images=n, objects=int(c.sum()), per_class=dict(zip(NAMES, c.tolist())),
                                                   sizes_small_medium_large=dict(zip(NAMES, s.tolist())))
    tr = images(D / "train")
    n, c, s = count(tr, drop_cp=True)
    st["clean_train_before_balancing"] = dict(images=n, objects=int(c.sum()), per_class=dict(zip(NAMES, c.tolist())),
                                              sizes_small_medium_large=dict(zip(NAMES, s.tolist())))
    n, c, s = count(tr)
    st["clean_train_balanced"] = dict(images=n, objects=int(c.sum()), per_class=dict(zip(NAMES, c.tolist())),
                                      sizes_small_medium_large=dict(zip(NAMES, s.tolist())))
    for k in st:
        v = np.array(list(st[k]["per_class"].values())); st[k]["max_over_min"] = round(float(v.max() / max(v.min(), 1)), 2)

    # --- figures
    x = np.arange(7); w = 0.27
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for i, (k, lab, col) in enumerate([("official_train", "official train (leaky split)", "#9aa5b1"),
                                       ("clean_train_before_balancing", "clean train, before balancing", "#3b82f6"),
                                       ("clean_train_balanced", "clean train, balanced (copy-paste)", "#16a34a")]):
        v = list(st[k]["per_class"].values())
        b = ax.bar(x + (i - 1) * w, v, w, label=f"{lab} — max/min {st[k]['max_over_min']}", color=col)
        ax.bar_label(b, fontsize=7, padding=1)
    ax.set_xticks(x, NAMES); ax.set_ylabel("objects"); ax.set_title("Objects per class, before and after balancing (train only)")
    ax.legend(fontsize=8, frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(R / "class_counts.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4))
    for i, (k, col) in enumerate([("clean_val", "#f59e0b"), ("clean_test", "#dc2626"), ("official_test", "#9aa5b1")]):
        v = np.array(list(st[k]["per_class"].values())); b = ax.bar(x + (i - 1) * w, v / v.sum() * 100, w, color=col,
                                                                   label=f"{k} ({st[k]['images']} img, {st[k]['objects']} obj)")
    ax.set_xticks(x, NAMES); ax.set_ylabel("% of objects"); ax.set_title("Class mix of the evaluation sets (left unbalanced on purpose)")
    ax.legend(fontsize=8, frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(R / "splits.png", dpi=150); plt.close(fig)

    s = np.array(list(st["clean_train_before_balancing"]["sizes_small_medium_large"].values()), float)
    s = s / s.sum(1, keepdims=True) * 100
    fig, ax = plt.subplots(figsize=(10, 3.8)); left = np.zeros(7)
    for j, (lab, col) in enumerate([("small < 32² px", "#dc2626"), ("medium 32²–96² px", "#f59e0b"), ("large > 96² px", "#16a34a")]):
        ax.barh(NAMES, s[:, j], left=left, color=col, label=lab); left += s[:, j]
    ax.set_xlabel("% of objects (clean train, 640x640 tiles)"); ax.set_title("Object sizes per class (COCO definition)")
    ax.legend(fontsize=8, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.38)); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(R / "object_sizes.png", dpi=150); plt.close(fig)

    # --- mask quality
    rep, ex = label_checks([D / "train", D / "val", D / "test", D / "test_official"])
    json.dump(dict(counts=rep, examples=ex), open(R / "label_checks.json", "w"), indent=1)
    real = [p for p in tr if not p.name.startswith("cp_")]
    for i, (imgs, name) in enumerate([(real, "train"), (real, "train"), (images(D / "val"), "val"), (images(D / "test"), "test")]):
        sheet(imgs, R / f"mask_check_{i + 1}_{name}.jpg", f"Mask check {i + 1}: random {name} images", rng)
    sheet([p for p in tr if p.name.startswith("cp_")], R / "copy_paste_check.jpg", "Copy-paste balanced images (train only)", rng)
    json.dump(st, open(R / "stats.json", "w"), indent=1)
    print(json.dumps({k: (v["images"], v["objects"], v["max_over_min"]) for k, v in st.items()}, indent=0))
    print("label checks:", rep)


if __name__ == "__main__":
    main()
