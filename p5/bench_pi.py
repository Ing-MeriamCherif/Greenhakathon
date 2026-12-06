"""P5 measurement on the board (Raspberry Pi 3B+): speed, latency, memory, temperature, throttling, energy.

One model per process, so the memory reading belongs to that model only. Input: 640x640 test tiles (never seen).
Latency = whole pipeline per image (pre-processing + inference + post-processing incl. masks), plus inference alone.

Usage (on the Pi):
  python bench_pi.py <model (ncnn folder or .onnx)> <images_dir> [--runs 60] [--warmup 5] [--threads 4] [--watts W]
  --watts: the USB wattmeter's reading (W) while the benchmark runs -> J/image and FPS/W.
           Also note the idle reading (--idle-watts) to report the model's own share.
Writes bench_<model>.json next to the script and prints a summary.
"""
import argparse, json, os, platform, subprocess, sys, threading, time
from pathlib import Path

import cv2
import numpy as np
import psutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from litter_infer import LitterSeg  # noqa: E402


def vc(*args):
    try: return subprocess.run(["vcgencmd", *args], capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception: return ""


def temp_c():
    try: return int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
    except Exception: return float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("images")
    ap.add_argument("--runs", type=int, default=60); ap.add_argument("--warmup", type=int, default=5)
    ap.add_argument("--threads", type=int, default=4); ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--watts", type=float, default=None); ap.add_argument("--idle-watts", type=float, default=None)
    a = ap.parse_args()
    proc = psutil.Process()
    rss0 = proc.memory_info().rss
    imgs = [cv2.imread(str(p)) for p in sorted(Path(a.images).iterdir())[:40]]
    m = LitterSeg(a.model, conf=a.conf, threads=a.threads)
    rss_loaded = proc.memory_info().rss
    for k in range(a.warmup): m(imgs[k % len(imgs)])

    # sample temperature, clock and memory in the background while the benchmark runs
    samples, stop = [], threading.Event()
    def sampler():
        while not stop.is_set():
            samples.append({"t": time.time(), "temp": temp_c(), "rss": proc.memory_info().rss,
                            "arm_hz": vc("measure_clock", "arm").split("=")[-1]})
            stop.wait(1.0)
    th = threading.Thread(target=sampler, daemon=True); th.start()
    thr_before = vc("get_throttled")
    tot, inf, ndet = [], [], []
    t0 = time.time()
    for k in range(a.runs):
        d = m(imgs[k % len(imgs)]); tot.append(d["ms"]["total"]); inf.append(d["ms"]["infer"]); ndet.append(len(d["boxes"]))
    wall = time.time() - t0
    stop.set(); th.join()
    thr_after = vc("get_throttled")

    model_mb = (sum(f.stat().st_size for f in Path(a.model).iterdir()) if Path(a.model).is_dir() else Path(a.model).stat().st_size) / 2**20
    fps = a.runs / wall
    res = {
        "model": Path(a.model).name, "backend": m.backend, "imgsz": 640, "threads": a.threads, "runs": a.runs,
        "board": open("/proc/device-tree/model").read().strip("\x00") if os.path.exists("/proc/device-tree/model") else platform.node(),
        "cpu": platform.machine(), "ram_total_MB": round(psutil.virtual_memory().total / 2**20),
        "fps": round(fps, 3),
        "latency_ms_total": {"p50": round(float(np.percentile(tot, 50)), 1), "p95": round(float(np.percentile(tot, 95)), 1),
                             "mean": round(float(np.mean(tot)), 1)},
        "latency_ms_inference_only": {"p50": round(float(np.percentile(inf, 50)), 1), "p95": round(float(np.percentile(inf, 95)), 1)},
        "ram_MB": {"process_peak_rss": round(max([s["rss"] for s in samples] + [rss_loaded]) / 2**20, 1),
                   "model_and_runtime_added": round((rss_loaded - rss0) / 2**20, 1)},
        "model_size_MB": round(model_mb, 2),
        "temperature_C": {"start": samples[0]["temp"] if samples else None, "max": max(s["temp"] for s in samples) if samples else None,
                          "end": samples[-1]["temp"] if samples else None},
        "arm_clock_MHz": sorted({round(int(s["arm_hz"]) / 1e6) for s in samples if s["arm_hz"].isdigit()}),
        "throttled_before": thr_before, "throttled_after": thr_after,
        "throttled_note": "0x0 = never throttled/under-voltage; bit 0 = under-voltage now, bit 2 = throttled now, bit 16/18 = since boot",
        "mean_detections_per_image": round(float(np.mean(ndet)), 2),
    }
    if a.watts:
        res["energy"] = {"watts_during_benchmark": a.watts, "joules_per_image": round(a.watts / fps, 3),
                         "fps_per_watt": round(fps / a.watts, 4)}
        if a.idle_watts:
            res["energy"]["idle_watts"] = a.idle_watts
            res["energy"]["model_joules_per_image_above_idle"] = round((a.watts - a.idle_watts) / fps, 3)
    out = Path(__file__).with_name(f"bench_{Path(a.model).name.replace('.', '_')}.json")
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1)); print("saved", out)


if __name__ == "__main__":
    main()
