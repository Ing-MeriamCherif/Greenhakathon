"""Ablation table from the Kaggle summaries: no balancing -> + balancing (P2) -> + SAM 2 labels (P3).

Each Kaggle run writes <TAG>_summary.json (one row per seed + mean/std). This script puts them side by side
and gives the P3 - P2 gain.
Usage: python p3/compare.py results/abl/abl_no_balancing_summary.json results/p2/p2_baseline_summary.json \
                            results/p3/p3_sam_summary.json [--out reports/p3/ablation.md]
The files are read in the order given; the gain is last minus second-to-last.
"""
import argparse, json
from pathlib import Path

import numpy as np

LABELS = {"abl_no_balancing": "Baseline, no balancing", "p2_baseline": "+ copy-paste balancing (P2)",
          "p3_sam": "+ SAM 2 refined labels (P3)"}
METRICS = [("test_mask_mAP50", "Mask mAP50"), ("test_mask_mAP50_95", "Mask mAP50-95"),
           ("test_box_mAP50_95", "Box mAP50-95"), ("test_mIoU", "mIoU"),
           ("test_official_mask_mAP50_95", "Official test mask mAP50-95")]


def values(summary, key):
    return np.array([r[key] for r in summary["runs"]], float)


def fmt(v):
    return f"{v.mean():.3f} ± {v.std(ddof=1):.3f}" if len(v) > 1 else f"{v.mean():.3f}"


def main_table(runs):
    head = "| Setting | Seeds | " + " | ".join(n for _, n in METRICS) + " |"
    lines = [head, "|" + "---|" * (len(METRICS) + 2)]
    for s in runs:
        lines.append(f"| {LABELS.get(s['tag'], s['tag'])} | {len(s['runs'])} | "
                     + " | ".join(fmt(values(s, k)) for k, _ in METRICS) + " |")
    a, b = runs[-2], runs[-1]
    gain = []
    for k, _ in METRICS:
        va, vb = values(a, k), values(b, k)
        sd = np.sqrt(va.var(ddof=1) / len(va) + vb.var(ddof=1) / len(vb)) if min(len(va), len(vb)) > 1 else None
        gain.append(f"{vb.mean() - va.mean():+.3f}" + (f" (± {sd:.3f})" if sd is not None else ""))
    lines.append(f"| **Gain** ({b['tag']} − {a['tag']}) | | " + " | ".join(gain) + " |")
    return lines


def per_class_table(a, b):
    """Mask mAP50-95 per class on the clean test: where the refined labels help or hurt."""
    names = list(a["runs"][0]["test_mask_mAP50_95_per_class"])
    mean = lambda s, c: np.mean([r["test_mask_mAP50_95_per_class"][c] for r in s["runs"]])
    lines = [f"| Class | {LABELS.get(a['tag'], a['tag'])} | {LABELS.get(b['tag'], b['tag'])} | Gain |", "|---|---|---|---|"]
    for c in names:
        lines.append(f"| {c} | {mean(a, c):.3f} | {mean(b, c):.3f} | {mean(b, c) - mean(a, c):+.3f} |")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("summaries", nargs="+"); ap.add_argument("--out", default="reports/p3/ablation.md")
    a = ap.parse_args()
    runs = [json.load(open(p)) for p in a.summaries]
    assert len(runs) >= 2, "give at least two summaries"
    md = ["# Ablation (clean test set, mean ± std over seeds)", ""] + main_table(runs) + [
        "", "Gain: difference of the means; in brackets the standard error of that difference.",
        "", "## Mask mAP50-95 per class (clean test, mean over seeds)", ""] + per_class_table(runs[-2], runs[-1])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text("\n".join(md) + "\n")
    print("\n".join(md)); print("\nwritten:", a.out)


if __name__ == "__main__":
    main()
