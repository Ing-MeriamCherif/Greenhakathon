"""Deterministic actions of the agent. The LLM decides which to call; these do the work.

  read_training_results()       P2 / ablation / P3 / P3 final / control summaries (Kaggle, 3 seeds)
  list_model_formats()          exported versions of the final model and their sizes
  predict(fmt, n)               numpy pipeline (no torch) on the first n clean-test images -> COCO detections
  score(dets, n)                COCO mask / box mAP of those detections (pycocotools, as the jury)
  run_latency(fmt, t, n)        p50 / p95 latency of the whole pipeline, one format and thread count
  build_ablation_table()        ablation table (Markdown + CSV) from the summaries
  make_pareto(rows, watts)      accuracy-latency(-energy) chart with its Pareto front
  log_experiment(...)           every experiment's parameters and results -> experiments.jsonl
"""
import contextlib, io, json, os, sys, time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "p5"))
from litter_infer import LitterSeg  # noqa: E402

EXPORT = ROOT / "data/deploy/p3final_seed0"
GT_TEST = ROOT / "data/p4/gt_test.json"
IMAGES = ROOT / "data/litter_p1/test/images"
CACHE = ROOT / "p6/cache"; CACHE.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "p6/runs/_scratch"                      # set per run by set_out()
FORMATS = {"onnx_fp32": "model.onnx", "onnx_int8": "model_int8.onnx", "ncnn_fp32": "ncnn_fp32", "ncnn_fp16": "ncnn_fp16"}
_LAT = {}                                            # latency results of this run, per (format, threads, n)

SUMMARIES = [  # (row, summary file, what changes)
    ("No balancing (ablation)", "p3/ablation-results/unzipped/results/abl_no_balancing_results/abl_no_balancing_summary.json", "train without the copy-paste tiles"),
    ("P2 baseline", "p2/results/p2_baseline_results/p2_baseline_summary.json", "+ copy-paste balancing"),
    ("Control: P2 + 20 epochs", "p2/results_ft_control/p2_ft_control_summary.json", "+ 20 epochs, no SAM 2"),
    ("P3: SAM 2 labels only", "p3/results/p3_sam_summary.json", "train masks refined by SAM 2"),
    ("P3 final: SAM 2 + fine-tune", "p3/results_ft/p3_sam_ft_summary.json", "SAM 2 pre-training + 20 epochs on annotator masks"),
]


def set_out(path):
    global OUT
    OUT = Path(path); OUT.mkdir(parents=True, exist_ok=True)


def _size_mb(p):
    p = Path(p)
    return round((sum(f.stat().st_size for f in p.iterdir()) if p.is_dir() else p.stat().st_size) / 2**20, 2)


def log_experiment(kind, params, metrics):
    rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "params": params, "metrics": metrics}
    with open(OUT / "experiments.jsonl", "a") as f: f.write(json.dumps(rec, default=str) + "\n")
    return rec


# ------------------------------------------------------------------ reading
def read_training_results():
    rows = []
    for name, path, change in SUMMARIES:
        p = ROOT / path
        if not p.exists(): continue
        d = json.load(open(p)); m = d["mean_std"]
        g = lambda k: (round(m[k]["mean"], 4), round(m[k]["std"], 4)) if k in m else (None, None)
        rows.append({"experiment": name, "change": change, "seeds": d["n_seeds"],
                     "test_mask_mAP50_95": g("test_mask_mAP50_95"), "test_mask_mAP50": g("test_mask_mAP50"),
                     "test_mIoU": g("test_mIoU"), "official_mask_mAP50_95": g("test_official_mask_mAP50_95")})
    return rows


def list_model_formats():
    return [{"format": k, "size_MB": _size_mb(EXPORT / v)} for k, v in FORMATS.items() if (EXPORT / v).exists()]


# ------------------------------------------------------------------ experiments
def gt_subset(n):
    from pycocotools.coco import COCO
    g = json.load(open(GT_TEST)); imgs = sorted(g["images"], key=lambda i: i["file_name"])[:n]
    ids = {i["id"] for i in imgs}
    c = COCO(); c.dataset = {"images": imgs, "categories": g["categories"],
                             "annotations": [a for a in g["annotations"] if a["image_id"] in ids]}
    with contextlib.redirect_stdout(io.StringIO()): c.createIndex()
    return c, imgs


def cached_accuracy(fmt, n):
    p = CACHE / f"acc_{fmt}_{n}.json"
    return json.load(open(p)) if p.exists() else None


def predict(fmt, n):
    from pycocotools import mask as mu
    _, imgs = gt_subset(n)
    m = LitterSeg(str(EXPORT / FORMATS[fmt]), conf=0.001, max_det=100, threads=2)
    dets = []
    for im in imgs:
        d = m(cv2.imread(str(IMAGES / im["file_name"])))
        if not len(d["boxes"]): continue
        rles = mu.encode(np.asfortranarray(d["masks"].transpose(1, 2, 0).astype(np.uint8)))
        for k in range(len(d["boxes"])):
            r = rles[k]; r["counts"] = r["counts"].decode("ascii"); x0, y0, x1, y1 = d["boxes"][k]
            dets.append({"image_id": im["id"], "category_id": int(d["classes"][k]) + 1, "segmentation": r,
                         "bbox": [float(x0), float(y0), float(x1 - x0), float(y1 - y0)], "score": float(d["scores"][k])})
    return dets


def score(fmt, dets, n):
    from pycocotools.cocoeval import COCOeval
    gt, _ = gt_subset(n); res = {"format": fmt, "images": n, "objects": len(dets)}
    for t in ["segm", "bbox"]:
        if not dets: res[t] = {"mAP50_95": 0.0, "mAP50": 0.0}; continue
        with contextlib.redirect_stdout(io.StringIO()):
            ev = COCOeval(gt, gt.loadRes(dets), t); ev.evaluate(); ev.accumulate(); ev.summarize()
        res[t] = {"mAP50_95": round(float(ev.stats[0]), 4), "mAP50": round(float(ev.stats[1]), 4)}
    json.dump(res, open(CACHE / f"acc_{fmt}_{n}.json", "w"), indent=1)
    return res


def run_latency(fmt, threads=4, n=100, warmup=3):
    if (fmt, threads, n) in _LAT: return _LAT[(fmt, threads, n)]
    _, imgs = gt_subset(n)
    frames = [cv2.imread(str(IMAGES / im["file_name"])) for im in imgs]
    m = LitterSeg(str(EXPORT / FORMATS[fmt]), conf=0.25, threads=threads)
    for k in range(warmup): m(frames[k % len(frames)])
    tot = [m(f)["ms"]["total"] for f in frames]
    res = {"format": fmt, "threads": threads, "runs": len(tot), "p50_ms": round(float(np.percentile(tot, 50)), 1),
           "p95_ms": round(float(np.percentile(tot, 95)), 1), "fps": round(1000 / float(np.mean(tot)), 2),
           "size_MB": _size_mb(EXPORT / FORMATS[fmt]), "device": f"laptop CPU ({os.cpu_count()} logical cores)"}
    log_experiment("latency", {"format": fmt, "threads": threads, "images": n, "imgsz": 640}, res)
    _LAT[(fmt, threads, n)] = res
    return res


# ------------------------------------------------------------------ aggregation
def build_ablation_table():
    rows = read_training_results()
    f = lambda v: "—" if v[0] is None else (f"{v[0]:.3f} ± {v[1]:.3f}" if v[1] else f"{v[0]:.3f} (1 seed)")
    md = ["| Experiment | What changes | Seeds | Clean test mask mAP50-95 | mAP50 | mIoU | Official test mAP50-95 |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {r['experiment']} | {r['change']} | {r['seeds']} | {f(r['test_mask_mAP50_95'])} | {f(r['test_mask_mAP50'])} | "
           f"{f(r['test_mIoU'])} | {f(r['official_mask_mAP50_95'])} |" for r in rows]
    (OUT / "ablation_table.md").write_text("\n".join(md) + "\n")
    with open(OUT / "ablation_table.csv", "w") as fh:
        fh.write("experiment,seeds,test_mask_mAP50_95,std,test_mask_mAP50,test_mIoU,official_mask_mAP50_95\n")
        for r in rows:
            fh.write(f"{r['experiment']},{r['seeds']},{r['test_mask_mAP50_95'][0]},{r['test_mask_mAP50_95'][1]},"
                     f"{r['test_mask_mAP50'][0]},{r['test_mIoU'][0]},{r['official_mask_mAP50_95'][0]}\n")
    return "\n".join(md)


def pareto_front(points):
    """Indices of the points no other point beats on both latency (lower) and accuracy (higher)."""
    return [i for i, (x, y) in enumerate(points)
            if not any(x2 <= x and y2 >= y and (x2 < x or y2 > y) for j, (x2, y2) in enumerate(points) if j != i)]


def make_pareto(rows, watts=None):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    for r in rows:
        w = (watts or {}).get(r["format"])
        r["joules_per_image"] = round(w * r["p50_ms"] / 1000, 3) if w else None
        r["fps_per_watt"] = round(r["fps"] / w, 3) if w else None
    pts = [(r["p50_ms"], r["mask_mAP50_95"]) for r in rows]; front = pareto_front(pts)
    fig, ax = plt.subplots(figsize=(8.4, 5.2), dpi=130)
    fig.patch.set_facecolor("#021015"); ax.set_facecolor("#06222b")
    for s in ax.spines.values(): s.set_color("#9fb8b6")
    ax.tick_params(colors="#e9f2ee"); ax.xaxis.label.set_color("#e9f2ee"); ax.yaxis.label.set_color("#e9f2ee")
    col = {"onnx_fp32": "#4c86ff", "onnx_int8": "#ff8a1e", "ncnn_fp32": "#4fd1c5", "ncnn_fp16": "#3fd08a"}
    for i, r in enumerate(rows):
        ax.scatter(r["p50_ms"], r["mask_mAP50_95"], s=70 + (r["joules_per_image"] or 0) * 300,
                   color=col.get(r["format"], "#e9d6a6"), edgecolor="#e9f2ee" if i in front else "none", lw=1.6, zorder=3)
        lab = f"{r['format']} · {r['threads']}t" + (f" · {r['joules_per_image']} J" if r["joules_per_image"] else "")
        ax.annotate(lab, (r["p50_ms"], r["mask_mAP50_95"]), textcoords="offset points",
                    xytext=(7, 6 if i % 2 == 0 else -12), color="#e9f2ee", fontsize=7.5)
    fr = sorted(pts[i] for i in front)
    ax.plot([p[0] for p in fr], [p[1] for p in fr], color="#e9d6a6", lw=1.2, ls="--", zorder=2, label="Pareto front")
    ax.set_xlabel("Latency p50 per image (ms) · whole pipeline incl. masks · 640×640")
    ax.set_ylabel("Mask mAP50-95 (COCO, clean test)")
    ax.set_title("Accuracy – latency" + (" – energy (marker size = J/image)" if watts else "  ·  energy: add wattmeter readings"),
                 color="#e9f2ee", fontsize=10.5)
    ax.legend(facecolor="#06222b", edgecolor="#9fb8b6", labelcolor="#e9f2ee", fontsize=8); ax.grid(color="#9fb8b6", alpha=.15)
    fig.tight_layout(); fig.savefig(OUT / "pareto.png", facecolor=fig.get_facecolor()); plt.close(fig)
    return {"front": [f"{rows[i]['format']}·{rows[i]['threads']}t" for i in front], "chart": str(OUT / "pareto.png")}
