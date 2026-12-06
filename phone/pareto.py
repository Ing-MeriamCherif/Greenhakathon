#!/usr/bin/env python3
"""Accuracy - latency - energy trade-off of the phone variants (deliverable "courbe précision-latence-énergie").

Inputs (all produced by the other scripts in this folder):
  results/pareto/<model>_<cpu|gpu>.log   LiteRT benchmark logs on the phone (run_pareto in README)
  results/quant_loss*.json               mask mAP50-95 of each .tflite on the clean test split (quant_loss.py)
  results/energy_*.json                  measured phone power (energy_long.py, battery method, or wattmeter)
Outputs: results/pareto_<prefix>.csv, results/pareto_<prefix>.png

Energy per image = phone power x latency. Power was measured once, INT8 on the CPU (base COCO model, same network);
every variant reuses that power (an assumption, written in the table) until each one is measured with the USB wattmeter.

  .venv/bin/python pareto.py               # final model (models/final_*.tflite)
  .venv/bin/python pareto.py --prefix abl  # ablation model
"""
import argparse, csv, glob, json, re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
R = HERE / "results"
ap = argparse.ArgumentParser()
ap.add_argument("--prefix", default="final", help="model files to plot: <prefix>_<precision>.tflite (final, abl)")
PREFIX = ap.parse_args().prefix

acc = {}
for f in sorted(glob.glob(str(R / "quant_loss*.json"))):
    for row in json.load(open(f)):
        acc[Path(row["model"]).stem] = row

power_w, power_src = None, "none"
# prefer the power measured on this model (energy_<prefix>_int8_cpu*.json), else any INT8 CPU measurement
_ef = sorted(glob.glob(str(R / "energy_*int8*cpu*.json")))
_ef = [f for f in _ef if f not in glob.glob(str(R / f"energy_{PREFIX}_*"))] + sorted(glob.glob(str(R / f"energy_{PREFIX}_int8*cpu*.json")))
for f in _ef:
    e = json.load(open(f))
    if e.get("power_w_learned_capacity") and e.get("asleep_samples", 1) == 0:
        power_w, power_src = e["power_w_learned_capacity"], f"{Path(f).name} (battery %, screen on)"

rows = []
for log in sorted(glob.glob(str(R / "pareto" / f"{PREFIX}_*.log"))):
    stem = Path(log).stem                       # e.g. abl_int8_cpu
    model, backend = stem.rsplit("_", 1)
    txt = open(log).read()
    m = re.findall(r"count=(\d+) .*?avg=([\d.e+]+) .*?median=([\d.e+]+) .*?p95=([\d.e+]+)", txt)
    if not m:
        print("no timings in", log); continue
    n, avg, med, p95 = m[-1]
    mem = re.search(r"Overall peak memory footprint \(MB\) via periodic monitoring: ([\d.]+)", txt)
    lat = float(avg) / 1000
    a = acc.get(model, {})
    r = {"model": model, "backend": backend, "precision": model.split("_")[-1],
         "size_mb": a.get("size_mb", round((HERE / "models" / f"{model}.tflite").stat().st_size / 1e6, 2)),
         "mask_mAP50_95": a.get("mask_mAP50_95"), "latency_avg_ms": round(lat, 1),
         "latency_p50_ms": round(float(med) / 1000, 1), "latency_p95_ms": round(float(p95) / 1000, 1),
         "fps": round(1000 / lat, 2), "peak_ram_mb": float(mem.group(1)) if mem else None, "runs": int(n)}
    if power_w:
        r["j_per_image"] = round(power_w * lat / 1000, 3)
        r["energy_note"] = "power measured on this setup" if (r["precision"] == "int8" and backend == "cpu") else f"est. {power_w} W x latency"
    rows.append(r)

if not rows:
    raise SystemExit("No benchmark logs in results/pareto/")

# Pareto front: no other variant is both more accurate and faster
for r in rows:
    r["pareto"] = r["mask_mAP50_95"] is not None and not any(
        o is not r and o["mask_mAP50_95"] is not None and o["mask_mAP50_95"] >= r["mask_mAP50_95"]
        and o["latency_avg_ms"] <= r["latency_avg_ms"]
        and (o["mask_mAP50_95"] > r["mask_mAP50_95"] or o["latency_avg_ms"] < r["latency_avg_ms"]) for o in rows)

keys = list(dict.fromkeys(k for r in rows for k in r))
with open(R / f"pareto_{PREFIX}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)

fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
mk = {"cpu": "o", "gpu": "s"}
col = {"fp32": "#1f77b4", "w8a32": "#ff7f0e", "int8": "#2ca02c"}
for r in sorted((r for r in rows if r["mask_mAP50_95"] is not None), key=lambda r: r["latency_avg_ms"]):
    lab = f'{r["precision"].upper()} {r["backend"].upper()} · {r["fps"]:.1f} FPS · {r["size_mb"]:.1f} MB'
    kw = dict(marker=mk[r["backend"]], c=col.get(r["precision"], "k"), zorder=3,
              edgecolors="k" if r["pareto"] else "none", linewidths=1.5)
    ax[0].scatter(r["latency_avg_ms"], r["mask_mAP50_95"], s=70, label=lab, **kw)
    if "j_per_image" in r:
        ax[1].scatter(r["j_per_image"], r["mask_mAP50_95"], s=70,
                      label=f'{r["precision"].upper()} {r["backend"].upper()} · {r["j_per_image"]:.2f} J', **kw)
front = sorted((r for r in rows if r["pareto"]), key=lambda r: r["latency_avg_ms"])
ax[0].plot([r["latency_avg_ms"] for r in front], [r["mask_mAP50_95"] for r in front], "k--", lw=1, zorder=2, label="Pareto front")
ax[0].axvline(100, color="grey", ls=":", lw=1)
ax[0].set_xlabel("latency per image on the phone (ms, 640x640)"); ax[0].set_ylabel("mask mAP50-95 (clean test)")
ax[0].set_title("Accuracy vs latency - Redmi Note 10 5G"); ax[0].legend(loc="lower right", fontsize=7.5); ax[0].grid(alpha=.3)
ax[1].set_xlabel("energy per image (J)"); ax[1].set_ylabel("mask mAP50-95 (clean test)")
ax[1].set_title(f"Accuracy vs energy (power: {power_w} W, {power_src.split(' ')[0] if power_w else 'not measured'})", fontsize=9)
ax[1].grid(alpha=.3); ax[1].legend(loc="lower right", fontsize=7.5, title="black edge: Pareto", title_fontsize=7.5)
ys = [r["mask_mAP50_95"] for r in rows if r["mask_mAP50_95"] is not None]
pt = next((v["mask_mAP50_95"] for k, v in acc.items() if k == f"{PREFIX}_best"), None) \
    or (acc.get("best", {}).get("mask_mAP50_95") if PREFIX == "abl" else None)
lo, hi = min(ys + ([pt] if pt else [])) - 0.03, max(ys) + 0.015
for a_ in ax:
    a_.set_ylim(lo, hi)
    if pt: a_.axhline(pt, color="purple", ls="--", lw=1); a_.text(a_.get_xlim()[0], pt, " PyTorch .pt (GPU, reference)", color="purple", fontsize=8, va="bottom")
ax[0].text(101, lo + 0.002, " 10 FPS = top FPS level", fontsize=8, va="bottom")
fig.suptitle(f"YOLO26n-seg, {'final model (P3 final, seed 0)' if PREFIX == 'final' else 'ablation model'}", fontsize=10)
fig.tight_layout(); fig.savefig(R / f"pareto_{PREFIX}.png", dpi=150)

print("| variant | MB | mask mAP50-95 | avg ms | p95 ms | FPS | RAM MB | J/image | Pareto |")
print("|---|---|---|---|---|---|---|---|---|")
for r in sorted(rows, key=lambda r: r["latency_avg_ms"]):
    print(f'| {r["precision"].upper()} {r["backend"].upper()} | {r["size_mb"]} | {r["mask_mAP50_95"]} | {r["latency_avg_ms"]} | '
          f'{r["latency_p95_ms"]} | {r["fps"]} | {r["peak_ram_mb"]} | {r.get("j_per_image", "-")} ({r.get("energy_note", "")}) | '
          f'{"yes" if r["pareto"] else ""} |')
print("power source:", power_src)
print("written:", R / f"pareto_{PREFIX}.csv", R / f"pareto_{PREFIX}.png")
