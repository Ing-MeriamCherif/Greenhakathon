"""P1 step 3: balance the TRAIN split by copy-paste of rare-class objects, and write the final YOLO dataset.

Why copy-paste: the imbalance is per object (Plastic 6.4k vs Wood 0.7k in train) and plastic appears in most images,
so repeating whole images would repeat plastic too. Instead we cut each rare object out along its polygon and paste it,
randomly rotated / scaled / flipped / re-lit, onto other train images that hold few objects and no plastic, without
covering any labelled object. Each class is brought up to >= max_count / RATIO. Only train objects and train
backgrounds are used: val and test are never touched, so the gate still holds.

Usage: python p1/balance.py <split_dir> <official_dir> <out_dataset_dir> [--ratio 3] [--seed 0]
Output: <out>/{train,val,test,test_official}/{images,labels}, data.yaml, lists/train_original.txt (ablation without
copy-paste), balance_manifest.json (every pasted object: source, class, transform, position).
"""
import argparse, json, os, shutil, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import NAMES, read_labels, label_path  # noqa: E402

W = H = 640


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        try: os.link(src, dst)
        except OSError: shutil.copy2(src, dst)


def poly_mask(pts, shape=(H, W)):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(pts * [W, H]).astype(np.int32)], 1)
    return m


def cut(img, pts):
    """RGBA crop of one object along its polygon (feathered 1 px edge)."""
    m = poly_mask(pts)
    ys, xs = np.where(m)
    if len(xs) < 60: return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgba = np.dstack([img[y0:y1, x0:x1], m[y0:y1, x0:x1] * 255]).astype(np.uint8)
    return rgba


def transform(rgba, rng):
    s = rng.uniform(0.8, 1.2); ang = rng.uniform(0, 360); flip = bool(rng.rand() < 0.5); gain = rng.uniform(0.9, 1.1)
    if flip: rgba = rgba[:, ::-1]
    h, w = rgba.shape[:2]
    big = max(h, w) * s
    if big > 300: s *= 300 / big                      # keep pasted objects at most ~half a tile
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, s)
    c, si = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(h * si + w * c) + 2, int(h * c + w * si) + 2
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    out = cv2.warpAffine(rgba, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    out[..., :3] = np.clip(out[..., :3].astype(np.float32) * gain, 0, 255).astype(np.uint8)
    return out, dict(scale=round(float(s), 3), angle=round(float(ang), 1), flip=flip, gain=round(float(gain), 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("split"); ap.add_argument("official"); ap.add_argument("out")
    ap.add_argument("--ratio", type=float, default=3.0); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--per-image", type=int, default=4); ap.add_argument("--bg-reuse", type=int, default=3)
    a = ap.parse_args()
    S, OUT = Path(a.split), Path(a.out); rng = np.random.RandomState(a.seed)
    lists = {s: [Path(x) for x in (S / f"{s}.txt").read_text().split("\n") if x.strip()]
             for s in ["train", "val", "test", "test_official"]}

    # --- 1. originals (hard links, no copy) for every split
    for s, v in lists.items():
        for p in v:
            link(p, OUT / s / "images" / p.name); link(label_path(p), OUT / s / "labels" / (p.stem + ".txt"))
    (OUT / "lists").mkdir(parents=True, exist_ok=True)
    (OUT / "lists" / "train_original.txt").write_text("\n".join(f"./train/images/{p.name}" for p in lists["train"]) + "\n")

    # --- 2. object bank (train only) and current counts
    train = lists["train"]; labs = [read_labels(p) for p in train]
    counts = np.zeros(7, int)
    bank = {c: [] for c in range(7)}
    for i, lab in enumerate(labs):
        for j, (c, pts) in enumerate(lab):
            counts[c] += 1; bank[c].append((i, j))
    before = counts.copy()
    target = int(np.ceil(counts.max() / a.ratio))
    print("train objects before:", dict(zip(NAMES, before.tolist())), "| target per class >=", target)
    for c in bank: rng.shuffle(bank[c])
    used = {c: 0 for c in range(7)}

    # backgrounds: few objects, no plastic (pasting must not add plastic)
    bgs = [i for i, lab in enumerate(labs) if len(lab) <= 2 and all(c != 5 for c, _ in lab)]
    bg_use = {i: 0 for i in bgs}
    print(f"{len(bgs)} background images (<=2 objects, no plastic)")
    manifest, n_syn, img_cache = [], 0, {}

    def load(i):
        if i not in img_cache:
            if len(img_cache) > 400: img_cache.clear()
            img_cache[i] = cv2.imread(str(train[i]))
        return img_cache[i]

    while (counts < target).any() and n_syn < 6000:
        free = [i for i in bgs if bg_use[i] < a.bg_reuse]
        if not free: print("backgrounds exhausted"); break
        b = free[rng.randint(len(free))]; bg_use[b] += 1
        canvas = load(b).copy(); occ = np.zeros((H, W), np.uint8)
        lines = [l for l in label_path(train[b]).read_text().split("\n") if l.strip()]
        for c, pts in labs[b]: occ |= poly_mask(pts)
        added_bg = np.bincount([c for c, _ in labs[b]], minlength=7)
        pasted = []
        for _ in range(a.per_image):
            deficit = np.clip(target - counts - added_bg, 0, None).astype(float)
            if deficit.sum() == 0: break
            c = rng.choice(7, p=deficit / deficit.sum())
            i, j = bank[c][used[c] % len(bank[c])]; used[c] += 1
            rgba = cut(load(i), labs[i][j][1])
            if rgba is None: continue
            obj, tf = transform(rgba, rng)
            oh, ow = obj.shape[:2]
            if oh >= H - 4 or ow >= W - 4: continue
            alpha = (obj[..., 3] > 127).astype(np.uint8)
            if alpha.sum() < 60: continue
            for _try in range(30):
                x, y = rng.randint(0, W - ow), rng.randint(0, H - oh)
                if (occ[y:y + oh, x:x + ow] & alpha).sum() <= 0.02 * alpha.sum(): break
            else:
                continue
            al = cv2.GaussianBlur(obj[..., 3].astype(np.float32) / 255, (3, 3), 0)[..., None]
            roi = canvas[y:y + oh, x:x + ow].astype(np.float32)
            canvas[y:y + oh, x:x + ow] = (al * obj[..., :3] + (1 - al) * roi).astype(np.uint8)
            full = np.zeros((H, W), np.uint8); full[y:y + oh, x:x + ow] = alpha
            occ |= full
            cs, _ = cv2.findContours(full, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            poly = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 1.0, True).reshape(-1, 2)
            if len(poly) < 3: continue
            lines.append(f"{c} " + " ".join(f"{px / W:.5f} {py / H:.5f}" for px, py in poly))
            counts[c] += 1
            pasted.append(dict(cls=NAMES[c], source=train[i].name, object=j, x=int(x), y=int(y), **tf))
        if not pasted: continue
        counts += added_bg
        name = f"cp_{n_syn:05d}"
        (OUT / "train" / "images").mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(OUT / "train" / "images" / f"{name}.jpg"), canvas, [cv2.IMWRITE_JPEG_QUALITY, 95])
        (OUT / "train" / "labels" / f"{name}.txt").write_text("\n".join(lines) + "\n")
        manifest.append(dict(image=f"{name}.jpg", background=train[b].name, pasted=pasted)); n_syn += 1

    after = counts
    print(f"{n_syn} copy-paste images | train objects after:", dict(zip(NAMES, after.tolist())))
    print(f"max/min ratio: before {before.max() / before.min():.1f} -> after {after.max() / after.min():.1f}")
    (OUT / "data.yaml").write_text(
        "# TUN-MED-MAR-UAV-LITTER, leakage-free split (p1/make_split.py + gate.py) + copy-paste balanced train (p1/balance.py)\n"
        "path: .\ntrain: train/images\nval: val/images\ntest: test/images\n"
        "# official Roboflow test, kept apart (leaks with official train): test_official/images\n"
        "names:\n" + "".join(f"  {k}: {n}\n" for k, n in enumerate(NAMES)))
    json.dump(dict(seed=a.seed, ratio=a.ratio, target=target, per_image=a.per_image, bg_reuse=a.bg_reuse,
                   backgrounds=len(bgs), synthetic_images=n_syn,
                   before=dict(zip(NAMES, before.tolist())), after=dict(zip(NAMES, after.tolist())),
                   source_objects_used=dict(zip(NAMES, [used[c] for c in range(7)])), images=manifest),
              open(OUT / "balance_manifest.json", "w"), indent=1)


if __name__ == "__main__":
    main()
