"""P1 step 1: leakage-free split of the official TUN-MED-MAR-UAV-LITTER dataset.

The official Roboflow split leaks: 1,423 of its 1,440 test tiles come from a photo or video frame that also has tiles
in train/valid. So we pool official train + valid and re-split them by *source*:
  1. every tile gets its source: video frame (frame_N), drone photo (DJI_N) or single image (N);
  2. neighbouring sources are put in the same block (frames are sampled 3 apart and look alike);
  3. blocks linked by a near-duplicate image (plain or rotated copy, found by fingerprints) are merged;
  4. whole blocks go to train / val / test (~80/10/10), choosing among many random draws the one whose val and test
     class mix is closest to the whole dataset;
  5. train/val tiles whose source is within GAP of a test (or val) source are dropped.
The official test split is never used for training: it is kept apart as `test_official` (for the P4 submission format).
Then gate.py must pass before any training.

Usage: python p1/make_split.py <official_dir> <out_dir> [--seed 0]
"""
import argparse, collections, json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import NAMES, source, read_labels, fingerprints  # noqa: E402

BLOCK = {"frame": 60, "dji": 10, "num": 10}   # source numbers per block (frames step 3 -> 20 frames per block)
GAP = {"frame": 9, "dji": 4, "num": 2}        # neighbours dropped around a val/test source
LINK_POLAR, LINK_THUMB = 0.95, 0.95           # near-duplicate thresholds (calibrated: rotated copies 0.95-0.99, unrelated <= 0.92 at q99)
SHARE = {"test": 0.10, "val": 0.10}


class DSU:
    def __init__(self, n): self.p = list(range(n))
    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]; a = self.p[a]
        return a
    def union(self, a, b): self.p[self.find(a)] = self.find(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("official"); ap.add_argument("out"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--draws", type=int, default=3000)
    a = ap.parse_args()
    R, OUT = Path(a.official), Path(a.out); OUT.mkdir(parents=True, exist_ok=True)

    pool = sorted(p for s in ["train", "valid"] for p in (R / s / "images").iterdir())
    src = [source(p) for p in pool]
    labels = [read_labels(p) for p in pool]
    cls = np.zeros((len(pool), 7), int)
    for i, lab in enumerate(labels):
        for c, _ in lab: cls[i, c] += 1

    # --- blocks of neighbouring sources
    block_of = []
    for f, n, _ in src:
        block_of.append((f, n // BLOCK[f]) if f in BLOCK else (f, n))
    blocks = sorted(set(block_of)); bid = {b: k for k, b in enumerate(blocks)}
    dsu = DSU(len(blocks))

    # --- merge blocks that share a near-duplicate image (plain or rotated copy across sources)
    print(f"fingerprinting {len(pool)} images ...")
    T, P = map(np.stack, zip(*(fingerprints(p) for p in pool)))
    links = 0
    for i in range(0, len(pool), 1024):
        sp, st = P[i:i + 1024] @ P.T, T[i:i + 1024] @ T.T
        for r, c in zip(*np.where((sp > LINK_POLAR) | (st > LINK_THUMB))):
            bi, bj = bid[block_of[i + r]], bid[block_of[c]]
            if bi != bj and dsu.find(bi) != dsu.find(bj): dsu.union(bi, bj); links += 1
    unit_of = np.array([dsu.find(bid[b]) for b in block_of])
    units = sorted(set(unit_of))
    u_img = {u: np.where(unit_of == u)[0] for u in units}
    sizes = sorted((len(v) for v in u_img.values()), reverse=True)
    print(f"{len(blocks)} blocks, {links} merges by near-duplicates -> {len(units)} units; largest units: {sizes[:5]}")

    # --- choose the assignment of units whose val/test class mix best matches the whole pool
    total = cls.sum(0); prop = total / total.sum(); N = len(pool)
    fam_all = collections.Counter(f for f, _, _ in src)
    rng = np.random.RandomState(a.seed); best = None
    for _ in range(a.draws):
        order = rng.permutation(len(units)); assign = {}; n_img = {"test": 0, "val": 0}
        for k in order:
            u = units[k]; m = len(u_img[u])
            for s in ["test", "val"]:
                if n_img[s] + m <= SHARE[s] * N * 1.05 and n_img[s] < SHARE[s] * N * 0.97:
                    assign[u] = s; n_img[s] += m; break
            else:
                assign[u] = "train"
        score = 0.0
        for s in ["test", "val"]:
            idx = np.concatenate([u_img[u] for u in units if assign[u] == s])
            c = cls[idx].sum(0)
            score += np.abs(c / c.sum() - prop).sum() + 0.5 * abs(len(idx) / N - SHARE[s]) / SHARE[s]
            fam = collections.Counter(src[i][0] for i in idx)
            score += 0.3 * sum(abs(fam[f] / len(idx) - fam_all[f] / N) for f in fam_all)
            score += 2.0 * (c < 0.5 * prop * c.sum()).sum()   # a class far below its share is costly
        if best is None or score < best[0]: best = (score, assign)
    assign = best[1]
    split = np.array([assign[u] for u in unit_of], dtype=object)

    # --- gap: drop train/val tiles whose source is a close neighbour of a source in a "stricter" split
    rank = {"test": 0, "val": 1, "train": 2}
    by_fam = collections.defaultdict(dict)   # family -> number -> strictest split holding that source
    for i, (f, n, _) in enumerate(src):
        cur = by_fam[f].get(n)
        if cur is None or rank[split[i]] < rank[cur]: by_fam[f][n] = split[i]
    dropped = []
    for i, (f, n, _) in enumerate(src):
        g = GAP.get(f, 0)
        for d in range(-g, g + 1):
            s2 = by_fam[f].get(n + d)
            if s2 is not None and rank[s2] < rank[split[i]]:
                dropped.append(i); break
    keep = np.ones(N, bool); keep[dropped] = False

    # --- write file lists (+ the untouched official test) and a summary
    lists = {s: [str(pool[i]) for i in range(N) if keep[i] and split[i] == s] for s in ["train", "val", "test"]}
    lists["test_official"] = [str(p) for p in sorted((R / "test" / "images").iterdir())]
    for s, v in lists.items():
        (OUT / f"{s}.txt").write_text("\n".join(v) + "\n")
    (OUT / "dropped_gap.txt").write_text("\n".join(str(pool[i]) for i in dropped) + "\n")

    def counts(idx):
        c = cls[idx].sum(0)
        return {"images": int(len(idx)), "objects": int(c.sum()), **{NAMES[k]: int(c[k]) for k in range(7)},
                "families": dict(collections.Counter(src[i][0] for i in idx))}
    summary = {"pool": "official train + valid", "pool_images": N, "seed": a.seed, "draws": a.draws,
               "block": BLOCK, "gap": GAP, "link_polar": LINK_POLAR, "link_thumb": LINK_THUMB,
               "blocks": len(blocks), "near_duplicate_merges": links, "units": len(units), "largest_units": sizes[:5],
               "dropped_by_gap": len(dropped),
               "splits": {s: counts(np.where(keep & (split == s))[0]) for s in ["train", "val", "test"]}}
    json.dump(summary, open(OUT / "split_summary.json", "w"), indent=1)
    for s, c in summary["splits"].items():
        print(f"{s:5s} {c['images']:5d} img {c['objects']:6d} obj | " + " ".join(f"{NAMES[k][:5]}={c[NAMES[k]]}" for k in range(7)))
    print(f"dropped by gap: {len(dropped)}  ({len(dropped) / N:.1%} of the pool)")


if __name__ == "__main__":
    main()
