"""P1 step 2: leakage gate. Run it before any training; it exits with code 1 if anything leaks.

Checks between train and each evaluation set (val, test):
  1. no source (video frame / drone photo / single image) appears on both sides;
  2. no source on one side is a close neighbour (within GAP) of a source on the other side;
  3. no image is a near-duplicate of a train image: plain copy (32x32 thumbnail) or rotated/flipped copy
     (rotation-invariant polar fingerprint), thresholds calibrated on the dataset's own rotated copies.
Writes gate_report.json and a contact sheet of the closest cross-split pairs, to show the jury.

Usage: python p1/gate.py <split_dir>   (expects train.txt, val.txt, test.txt; train may include copy-paste images)
"""
import json, os, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import source, fingerprints, max_sim  # noqa: E402
from make_split import GAP, LINK_POLAR, LINK_THUMB  # noqa: E402


def read_list(p):
    return [Path(x) for x in Path(p).read_text().split("\n") if x.strip()]


def main():
    D = Path(sys.argv[1])
    L = {s: read_list(D / f"{s}.txt") for s in ["train", "val", "test"]}
    # copy-paste images (cp_*) are built from train only; check them by their fingerprints, not by name
    real_train = [p for p in L["train"] if not p.name.startswith("cp_")]
    fp = {s: list(map(np.stack, zip(*(fingerprints(p) for p in v)))) for s, v in L.items()}
    rep, ok = {}, True
    train_src = {source(p)[:2] for p in real_train}
    for ev in ["val", "test"]:
        r = {}
        ev_src = {source(p)[:2] for p in L[ev]}
        r["shared_sources"] = sorted(f"{f}_{n}" for f, n in ev_src & train_src)
        near = set()
        for f, n in ev_src:
            for d in range(-GAP.get(f, 0), GAP.get(f, 0) + 1):
                if d and (f, n + d) in train_src: near.add(f"{f}_{n}~{f}_{n + d}")
        r["neighbour_sources"] = sorted(near)
        bt, at = max_sim(fp[ev][0], fp["train"][0]); bp, apo = max_sim(fp[ev][1], fp["train"][1])
        dup = np.where((bt > LINK_THUMB) | (bp > LINK_POLAR))[0]
        r["near_duplicates"] = [(L[ev][i].name, L["train"][at[i] if bt[i] > LINK_THUMB else apo[i]].name,
                                 round(float(max(bt[i], bp[i])), 3)) for i in dup]
        r["closest_thumb_sim"] = round(float(bt.max()), 3); r["closest_polar_sim"] = round(float(bp.max()), 3)
        r["images"] = len(L[ev])
        r["pass"] = not (r["shared_sources"] or r["neighbour_sources"] or r["near_duplicates"])
        ok &= r["pass"]; rep[ev] = r
        print(f"[{ev:4s}] {len(L[ev])} img | shared sources {len(r['shared_sources'])} | neighbours {len(near)} | "
              f"near-duplicates {len(dup)} | closest thumb {r['closest_thumb_sim']} polar {r['closest_polar_sim']} "
              f"-> {'PASS' if r['pass'] else 'FAIL'}")
        if ev == "test":   # contact sheet: the 6 test images closest to train, next to their closest train image
            score = np.maximum(bt, bp); top = np.argsort(-score)[:6]; rows = []
            for i in top:
                j = at[i] if bt[i] >= bp[i] else apo[i]
                a = cv2.resize(cv2.imread(str(L[ev][i])), (256, 256)); b = cv2.resize(cv2.imread(str(L["train"][j])), (256, 256))
                bar = np.full((256, 8, 3), 255, np.uint8); row = np.hstack([a, bar, b])
                cv2.putText(row, f"test vs closest train: {score[i]:.3f}", (6, 22), 0, 0.55, (0, 0, 255), 2); rows.append(row)
            cv2.imwrite(str(D / "gate_closest_pairs.jpg"), np.vstack(rows))
    rep["thresholds"] = {"thumb": LINK_THUMB, "polar": LINK_POLAR, "gap": GAP}
    rep["PASS"] = bool(ok)
    json.dump(rep, open(D / "gate_report.json", "w"), indent=1)
    print("GATE:", "PASS" if ok else "FAIL -- do not train on this split")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
