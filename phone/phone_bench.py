#!/usr/bin/env python3
"""P5 on an Android phone: run the LiteRT model ON THE PHONE and measure what the jury scores.

Runs Google's official LiteRT benchmark tool on the phone through adb, at 640x640, and records
FPS, latency p50/p95, peak RAM, model size, temperature, thermal throttling status and power.

  python3 phone_bench.py model_fp32.tflite model_fp16.tflite [--gpu] [--threads 4] [--runs 300]

Power: the phone's own battery gauge (current x voltage), sampled during an idle baseline and
during the run. adb over USB charges the phone and spoils that reading, so use WIRELESS debugging
(Developer options > Wireless debugging > `adb pair` / `adb connect`) and unplug the cable.
For the USB wattmeter (what the jury asks for), see README.md: phone at 100 %, wattmeter between
charger and phone, read idle W then load W while this script runs.

Results: results/<model>_<backend>.json + a table on screen.
"""
import argparse, json, os, re, statistics, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADB = str(HERE / "tools" / "platform-tools" / "adb")
BENCH = HERE / "tools" / "android_aarch64_benchmark_model"
REMOTE = "/data/local/tmp/coasteye"


def adb(*args, check=True, timeout=None):
    r = subprocess.run([ADB, *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        sys.exit(f"adb {' '.join(args)} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout.strip()


def sh(cmd, timeout=30):
    return adb("shell", cmd, check=False, timeout=timeout)


def first_int(text):
    m = re.search(r"-?\d+", text or "")
    return int(m.group()) if m else None


def device_info():
    p = lambda k: sh(f"getprop {k}")
    mem_kb = first_int(sh("grep MemTotal /proc/meminfo"))
    return {"model": f"{p('ro.product.manufacturer')} {p('ro.product.model')}",
            "soc": p("ro.soc.model") or p("ro.board.platform") or p("ro.hardware"),
            "android": p("ro.build.version.release"), "abi": p("ro.product.cpu.abi"),
            "cpu_cores": first_int(sh("nproc")), "ram_total_mb": round(mem_kb / 1024) if mem_kb else None}


class Sampler(threading.Thread):
    """Battery current/voltage/temperature + thermal status, every ~0.5 s, through adb."""
    PS = "/sys/class/power_supply/battery"

    def __init__(self):
        super().__init__(daemon=True); self.rows = []; self.stop = threading.Event()

    def read(self):
        out = sh(f"cat {self.PS}/current_now {self.PS}/voltage_now {self.PS}/temp {self.PS}/status 2>/dev/null; "
                 "dumpsys thermalservice 2>/dev/null | grep -m1 'Thermal Status'; "
                 "cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -n | tail -1")
        lines = out.splitlines()
        nums = [first_int(l) for l in lines]
        row = {"t": time.time()}
        try:
            cur, volt, temp = nums[0], nums[1], nums[2]
            if cur is not None and volt:
                cur_a = abs(cur) / (1e6 if abs(cur) > 10000 else 1e3)   # vendors report uA (most) or mA
                row["power_w"] = cur_a * volt / 1e6
            if temp is not None: row["battery_c"] = temp / 10
            row["charging"] = any(l.strip() in ("Charging", "Full") for l in lines)
        except (IndexError, TypeError):
            pass
        for l in lines:
            if "Thermal Status" in l: row["thermal_status"] = first_int(l)   # 0 = none ... 6 = shutdown
        soc = nums[-1] if nums else None
        if soc and soc > 1000: row["soc_c"] = soc / 1000
        return row

    def run(self):
        while not self.stop.is_set():
            self.rows.append(self.read()); time.sleep(0.5)


def mean(rows, key):
    v = [r[key] for r in rows if key in r]
    return round(statistics.mean(v), 3) if v else None


def parse_bench(out):
    res = {}
    # the line with the steady-state inference runs, e.g. "count=300 first=.. curr=.. min=.. max=.. avg=.. std=.. p5=.. median=.. p95=.."
    stat_lines = [l for l in out.splitlines() if "count=" in l and "avg=" in l]
    if stat_lines:
        l = stat_lines[-1]
        for k in ["count", "min", "max", "avg", "std", "p5", "median", "p50", "p95"]:
            m = re.search(rf"\b{k}=([\d.e+]+)", l)
            if m: res[k] = float(m.group(1))
    m = re.search(r"Inference \(avg\):\s*([\d.e+]+)", out)
    if m and "avg" not in res: res["avg"] = float(m.group(1))
    m = re.search(r"Overall peak memory footprint \(MB\) via periodic monitoring:\s*([\d.]+)", out)
    if m: res["peak_mem_overall_mb"] = float(m.group(1))
    m = re.search(r"Memory footprint delta from the start of the tool \(MB\):\s*init=([\d.]+)\s+overall=([\d.]+)", out)
    if m:
        res["mem_delta_init_mb"] = float(m.group(1))
        res.setdefault("peak_mem_overall_mb", float(m.group(2)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="+", help=".tflite files")
    ap.add_argument("--gpu", action="store_true", help="use the phone GPU delegate (else CPU/XNNPACK)")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--runs", type=int, default=300)
    ap.add_argument("--idle", type=float, default=15, help="seconds of idle power baseline")
    a = ap.parse_args()

    devs = [l for l in adb("devices").splitlines()[1:] if l.strip().endswith("device")]
    if not devs: sys.exit("No phone visible to adb. See README.md (USB debugging / wireless debugging).")
    info = device_info(); print("Phone:", json.dumps(info))
    sh(f"mkdir -p {REMOTE}")
    adb("push", str(BENCH), f"{REMOTE}/benchmark_model"); sh(f"chmod 755 {REMOTE}/benchmark_model")
    out_dir = HERE / "results"; out_dir.mkdir(exist_ok=True)
    table = []
    for model in map(Path, a.models):
        adb("push", str(model), f"{REMOTE}/{model.name}")
        backend = "gpu" if a.gpu else f"cpu{a.threads}t"
        print(f"\n== {model.name} on {backend}: idle baseline {a.idle:.0f} s ...")
        s = Sampler(); s.start(); time.sleep(a.idle); idle = list(s.rows)
        t0 = time.time()
        cmd = (f"{REMOTE}/benchmark_model --graph={REMOTE}/{model.name} --num_threads={a.threads} "
               f"--num_runs={a.runs} --warmup_runs=20 --min_secs=0 --report_peak_memory_footprint=true "
               f"--use_gpu={'true' if a.gpu else 'false'}")
        out = sh(cmd, timeout=3600)
        t1 = time.time(); s.stop.set(); s.join()
        load = [r for r in s.rows if t0 + 2 <= r["t"] <= t1]
        (out_dir / f"{model.stem}_{backend}.log").write_text(out)
        b = parse_bench(out)
        if "avg" not in b: print(out[-3000:]); sys.exit("Could not read the benchmark output (log saved).")
        us = lambda k: b.get(k)
        p50 = us("median") or us("p50"); p95 = us("p95")
        fps = 1e6 / b["avg"]
        p_idle, p_load = mean(idle, "power_w"), mean(load, "power_w")
        p_net = round(p_load - p_idle, 3) if p_idle is not None and p_load is not None else None
        r = {"model": model.name, "backend": backend, "imgsz": 640, "model_size_mb": round(model.stat().st_size / 2**20, 2),
             "fps": round(fps, 2), "latency_avg_ms": round(b["avg"] / 1000, 2),
             "latency_p50_ms": round(p50 / 1000, 2) if p50 else None, "latency_p95_ms": round(p95 / 1000, 2) if p95 else None,
             "peak_ram_mb": b.get("peak_mem_overall_mb"), "runs": int(b.get("count", a.runs)),
             "power_idle_w": p_idle, "power_load_w": p_load, "power_inference_w": p_net,
             "energy_j_per_image": round(p_net / fps, 4) if p_net else None,
             "fps_per_w": round(fps / p_load, 2) if p_load else None,
             "battery_c_start": next((r["battery_c"] for r in idle if "battery_c" in r), None),
             "battery_c_end": next((r["battery_c"] for r in reversed(load) if "battery_c" in r), None),
             "soc_max_c": max((r["soc_c"] for r in load if "soc_c" in r), default=None),
             "thermal_status_max": max((r["thermal_status"] for r in load if "thermal_status" in r), default=None),
             "charging_during_run": any(r.get("charging") for r in load), "phone": info}
        if r["charging_during_run"]:
            print("WARNING: the phone was charging: battery-gauge power is wrong. Use wireless debugging, cable out.")
        json.dump({**r, "samples_idle": idle, "samples_load": load}, open(out_dir / f"{model.stem}_{backend}.json", "w"), indent=1)
        table.append(r); print(json.dumps({k: v for k, v in r.items() if k != "phone"}, indent=1))

    print("\n| model | backend | MB | FPS | p50 ms | p95 ms | RAM MB | W (net) | J/img | FPS/W | temp °C | throttle |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in table:
        print(f"| {r['model']} | {r['backend']} | {r['model_size_mb']} | {r['fps']} | {r['latency_p50_ms']} | {r['latency_p95_ms']} | "
              f"{r['peak_ram_mb']} | {r['power_inference_w']} | {r['energy_j_per_image']} | {r['fps_per_w']} | "
              f"{r['battery_c_start']}→{r['battery_c_end']} | {r['thermal_status_max']} |")


if __name__ == "__main__":
    main()
