"""Bonus "Comparatif multi-architectures": one table of several of the 8 families, trained in the same conditions.

Reads the Kaggle summaries (<TAG>_summary.json from kaggle/p2_run.py) and, if present, the phone benchmarks
(phone/results/<model>_<precision>_<backend>.json). Compares every network on seed 0 (the seed all of them have),
and adds the 3-seed mean +- std where a network has it (YOLO26n-seg from P2).

Usage:
  python multiarch/compare_arch.py p2/results/p2_baseline_results/p2_baseline_summary.json \
         multiarch/results/multiarch_results/multiarch_summary.json [--phone phone/results] [--out reports/multiarch]
"""
import argparse, json
from pathlib import Path

FAMILY = {"yolo11n-seg": "1 · CNN / light YOLO", "yolo26n-seg": "2 · YOLO new generation (NMS-free)",
          "yolo12n-seg": "3 · YOLO with attention (Area Attention)"}
NAMES = ["Cardboard", "Fabrics", "Glass", "Metal", "Other", "Plastic", "Wood"]

ap = argparse.ArgumentParser()
ap.add_argument("summaries", nargs="+")
ap.add_argument("--phone", default="phone/results", help="folder of phone_bench.py JSON files")
ap.add_argument("--backend", default="gpu", help="phone backend to report (gpu, cpu4t, nnapi)")
ap.add_argument("--precision", default="fp32", help="phone model precision to report (fp32, int8, w8a32)")
ap.add_argument("--out", default="reports/multiarch")
a = ap.parse_args()

runs, multi = {}, {}                     # model -> seed-0 row ; model -> list of all rows
for f in a.summaries:
    s = json.load(open(f))
    for r in s["runs"]:
        m = r.get("model") or r["run"].rsplit("_seed", 1)[0]
        multi.setdefault(m, []).append(r)
        if r["run"].endswith("_seed0"): runs[m] = r
order = [m for m in ["yolo11n-seg", "yolo26n-seg", "yolo12n-seg"] if m in runs] + sorted(set(runs) - set(FAMILY))


def phone(m):
    p = Path(a.phone) / f"{m}_{a.precision}_{a.backend}.json"
    return json.load(open(p)) if p.exists() else None


def ms(m, k):
    v = [r[k] for r in multi[m] if k in r]
    if len(v) < 2: return ""
    mean = sum(v) / len(v); sd = (sum((x - mean) ** 2 for x in v) / (len(v) - 1)) ** .5
    return f"{mean:.3f} ± {sd:.3f} ({len(v)} seeds)"


th = lambda r: f"{r['train_hours']:.2f}" if r.get("train_hours") is not None else ""
L = ["# Multi-architecture comparison (bonus)", "",
     "Same conditions for every network: P1 balanced, leakage-free dataset; Ultralytics defaults; 40 epochs; 640 px; "
     "batch 32; patience 20; seed 0; Kaggle 2 × T4; the same evaluation code (`kaggle/p2_run.py`). "
     "Main metric: mask mAP50-95 on the clean test (803 tiles never seen in training).", "",
     "| Network | Family | Params (M) | GFLOPs @640 | Weights (MB) | Val mask mAP50-95 | **Clean test mask mAP50-95** "
     "| Clean test mask mAP50 | Clean test mIoU | Official test mAP50-95 (leaky) | Train time (h) | Best epoch "
     f"| Phone p50 (ms, {a.precision} {a.backend}) | Phone FPS |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
best = max(order, key=lambda m: runs[m]["test_mask_mAP50_95"])
for m in order:
    r, p = runs[m], phone(m)
    t = f"{r['test_mask_mAP50_95']:.3f}"
    L.append(f"| {'**' + m + '**' if m == best else m} | {FAMILY.get(m, '?')} | {r['params_M']:.2f} | {r['GFLOPs_640']:.1f} "
             f"| {r['model_MB']:.1f} | {r['val_mask_mAP50_95']:.3f} | {'**' + t + '**' if m == best else t} "
             f"| {r['test_mask_mAP50']:.3f} | {r['test_mIoU']:.3f} | {r['test_official_mask_mAP50_95']:.3f} "
             f"| {th(r)} "
             f"| {r.get('best_epoch', '')} | {'' if not p else p['latency_p50_ms']} | {'' if not p else p['fps']} |")
L += ["", "Seed 0 for every network, so the rows are compared on the same seed. "
      "For reference, the P2 seed spread is about 0.007 mAP50-95, so differences under about 0.015 are within the noise.", ""]
extra = [m for m in order if len(multi[m]) > 1]
if extra:
    L += ["**Networks with several seeds (mean ± std, clean test mask mAP50-95):** "
          + "; ".join(f"{m}: {ms(m, 'test_mask_mAP50_95')}" for m in extra), ""]
L += ["## Per class (clean test, mask mAP50-95, seed 0)", "",
      "| Network | " + " | ".join(NAMES) + " |", "|---|" + "---|" * len(NAMES)]
for m in order:
    pc = runs[m]["test_mask_mAP50_95_per_class"]
    L.append(f"| {m} | " + " | ".join(f"{pc[n]:.3f}" for n in NAMES) + " |")
L += ["", "## Notes", "",
      "- YOLO12: Ultralytics publishes no COCO-segmentation checkpoint for YOLO12, so `yolo12n-seg.yaml` is built and "
      "the public COCO detection weights `yolo12n.pt` are loaded (691 of 753 tensors; the mask head starts from scratch). "
      "YOLO11n-seg and YOLO26n-seg start from COCO-segmentation weights. This favours them slightly, and is stated as a limit.",
      "- Families 5–8 (RT-DETRv2, D-FINE, DEIM, RF-DETR) have no segmentation head in Ultralytics; adding one and "
      "training it in the same conditions did not fit in the challenge time.",
      "- Train time comes from Ultralytics' `results.csv` and includes validation after each epoch; both networks shared "
      "the notebook's CPU cores, so it compares them with each other, not with the P2 run."]
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
(out / "comparison.md").write_text("\n".join(L) + "\n"); print("\n".join(L))

try:                                     # accuracy vs cost chart
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ph = {m: phone(m) for m in order}
    use_phone = all(ph.values())
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=150)
    for m in order:
        x = ph[m]["latency_p50_ms"] if use_phone else runs[m]["GFLOPs_640"]
        y = runs[m]["test_mask_mAP50_95"]
        ax.scatter(x, y, s=70, color="#ff6b4a" if m == best else "#0b3d5c", zorder=3)
        ax.annotate(m, (x, y), textcoords="offset points", xytext=(8, 6), fontsize=10)
    ax.set_xlabel(f"Phone latency p50, ms ({a.precision}, {a.backend})" if use_phone else "GFLOPs at 640 × 640")
    ax.set_ylabel("Clean test mask mAP50-95 (seed 0)")
    ax.set_title("Accuracy vs cost, same training conditions", fontsize=11)
    ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(out / "comparison.png"); print("chart:", out / "comparison.png")
except ImportError:
    print("matplotlib not installed: no chart")
