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
        # sysfs current/voltage: readable on some phones only (Android 13 Redmi: permission denied -> no software power)
        out = sh(f"echo '#CUR'; cat {self.PS}/current_now 2>/dev/null; echo '#VOLT'; cat {self.PS}/voltage_now 2>/dev/null; "
                 "echo '#BAT'; dumpsys battery 2>/dev/null; echo '#THERMAL'; dumpsys thermalservice 2>/dev/null")
        sec, cur_sec = {}, None
        for l in out.splitlines():
            if l.startswith("#") and l[1:].isupper(): cur_sec = l[1:]; sec[cur_sec] = []; continue
            if cur_sec: sec[cur_sec].append(l)
        row = {"t": time.time()}
        cur, volt = first_int("\n".join(sec.get("CUR", []))), first_int("\n".join(sec.get("VOLT", [])))
        if cur is not None and volt:
            cur_a = abs(cur) / (1e6 if abs(cur) > 10000 else 1e3)   # vendors report uA (most) or mA
            row["power_w"] = cur_a * volt / 1e6
        for l in sec.get("BAT", []):
            k, _, v = l.strip().partition(":")
            if k == "temperature": row["battery_c"] = first_int(v) / 10
            elif k == "voltage": row["battery_v"] = first_int(v) / 1000
            elif k == "Charge counter": row["charge_uah"] = first_int(v)           # remaining charge, uAh
            elif k == "status": row["charging"] = first_int(v) in (2, 5)          # 2 charging, 5 full
            elif k in ("USB powered", "AC powered") and v.strip() == "true": row["plugged"] = True
        in_hal = False
        for l in sec.get("THERMAL", []):
            if "Thermal Status" in l: row["thermal_status"] = first_int(l)        # 0 none ... 6 shutdown
            if "Current temperatures from HAL" in l: in_hal = True; continue
            if in_hal and "Temperature{" in l:
                m = re.search(r"mValue=([\d.]+), mType=(\d+), mName=(\w+)", l)
                if m:
                    key = {"CPU": "cpu_c", "GPU": "gpu_c", "SKIN": "skin_c"}.get(m.group(3))
                    if key: row[key] = max(row.get(key, 0), float(m.group(1)))
            elif in_hal and l.strip() and not l.startswith(("\t", " ")): in_hal = False
        return row

    def run(self):
        while not self.stop.is_set():
            self.rows.append(self.read()); time.sleep(0.5)


def counter_power(rows):
    """Average power (W) from the battery charge counter over a window: dQ x V / dt. Phone must be UNPLUGGED."""
    pts = [r for r in rows if "charge_uah" in r and "battery_v" in r]
    if len(pts) < 2 or any(r.get("plugged") for r in rows): return None
    a, b = pts[0], pts[-1]
    dq_c = (a["charge_uah"] - b["charge_uah"]) * 3.6e-3                     # uAh -> coulombs
    dt = b["t"] - a["t"]
    if dt < 20 or dq_c <= 0: return None                                    # too short / counter did not move
    return round(dq_c * statistics.mean(r["battery_v"] for r in pts) / dt, 3)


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
    ap.add_argument("--nnapi", action="store_true", help="use Android NNAPI (vendor NPU/DSP/GPU drivers)")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--runs", type=int, default=300)
    ap.add_argument("--idle", type=float, default=15, help="seconds of idle baseline before each run")
    ap.add_argument("--min-secs", type=float, default=0, help="run at least this long (e.g. 120 to see thermal throttling)")
    ap.add_argument("--watts-idle", type=float, help="USB wattmeter reading at idle (W)")
    ap.add_argument("--watts-load", type=float, help="USB wattmeter reading while the benchmark runs (W)")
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
        backend = "gpu" if a.gpu else "nnapi" if a.nnapi else f"cpu{a.threads}t"
        print(f"\n== {model.name} on {backend}: idle baseline {a.idle:.0f} s ...")
        s = Sampler(); s.start(); time.sleep(a.idle); idle = list(s.rows)
        t0 = time.time()
        cmd = (f"{REMOTE}/benchmark_model --graph={REMOTE}/{model.name} --num_threads={a.threads} "
               f"--num_runs={a.runs} --warmup_runs=20 --min_secs={a.min_secs} --max_secs={max(150, a.min_secs * 2):.0f} --report_peak_memory_footprint=true "
               f"--use_gpu={'true' if a.gpu else 'false'} --use_nnapi={'true' if a.nnapi else 'false'}")
        out = sh(cmd, timeout=3600)
        t1 = time.time(); s.stop.set(); s.join()
        load = [r for r in s.rows if t0 + 2 <= r["t"] <= t1]
        (out_dir / f"{model.stem}_{backend}.log").write_text(out)
        b = parse_bench(out)
        if "avg" not in b: print(out[-3000:]); sys.exit("Could not read the benchmark output (log saved).")
        us = lambda k: b.get(k)
        p50 = us("median") or us("p50"); p95 = us("p95")
        fps = 1e6 / b["avg"]
        if a.watts_load is not None:                                   # USB wattmeter (what the jury asks for)
            p_idle, p_load, p_src = a.watts_idle, a.watts_load, "usb_wattmeter"
        elif mean(load, "power_w") is not None:                       # instantaneous battery current, if exposed
            p_idle, p_load, p_src = mean(idle, "power_w"), mean(load, "power_w"), "battery_gauge"
        else:                                                          # battery charge counter (phone unplugged)
            p_idle, p_load = counter_power(idle), counter_power(load)
            p_src = "charge_counter" if p_load is not None else None
            if p_load is None and any(x.get("plugged") for x in idle + load):
                print("No power reading: the phone is plugged in. Use wireless debugging with the cable OUT (README).")
        p_net = round(p_load - p_idle, 3) if p_idle is not None and p_load is not None else None
        r = {"model": model.name, "backend": backend, "imgsz": 640, "model_size_mb": round(model.stat().st_size / 2**20, 2),
             "fps": round(fps, 2), "latency_avg_ms": round(b["avg"] / 1000, 2),
             "latency_p50_ms": round(p50 / 1000, 2) if p50 else None, "latency_p95_ms": round(p95 / 1000, 2) if p95 else None,
             "peak_ram_mb": b.get("peak_mem_overall_mb"), "runs": int(b.get("count", a.runs)),
             "power_source": p_src, "power_idle_w": p_idle, "power_load_w": p_load, "power_inference_w": p_net,
             "energy_j_per_image": round(p_net / fps, 4) if p_net else None,
             "fps_per_w": round(fps / p_load, 2) if p_load else None,
             "cpu_c_start": next((x["cpu_c"] for x in idle if "cpu_c" in x), None),
             "cpu_c_max": max((x["cpu_c"] for x in load if "cpu_c" in x), default=None),
             "gpu_c_max": max((x["gpu_c"] for x in load if "gpu_c" in x), default=None),
             "skin_c_max": max((x["skin_c"] for x in load if "skin_c" in x), default=None),
             "battery_c_start": next((x["battery_c"] for x in idle if "battery_c" in x), None),
             "battery_c_end": next((x["battery_c"] for x in reversed(load) if "battery_c" in x), None),
             "thermal_status_max": max((x["thermal_status"] for x in load if "thermal_status" in x), default=None),
             "throttled": any(x.get("thermal_status", 0) > 0 for x in load),
             "plugged_during_run": any(x.get("plugged") for x in load), "phone": info}
        if p_src in ("battery_gauge", "charge_counter") and r["plugged_during_run"]:
            print("WARNING: the phone was plugged in: battery-gauge power is wrong. Use wireless debugging, cable out.")
        json.dump({**r, "samples_idle": idle, "samples_load": load}, open(out_dir / f"{model.stem}_{backend}.json", "w"), indent=1)
        table.append(r); print(json.dumps({k: v for k, v in r.items() if k != "phone"}, indent=1))

    print("\n| model | backend | MB | FPS | p50 ms | p95 ms | RAM MB | W (net) | J/img | FPS/W | CPU °C | throttled |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in table:
        print(f"| {r['model']} | {r['backend']} | {r['model_size_mb']} | {r['fps']} | {r['latency_p50_ms']} | {r['latency_p95_ms']} | "
              f"{r['peak_ram_mb']} | {r['power_inference_w']} | {r['energy_j_per_image']} | {r['fps_per_w']} | "
              f"{r['cpu_c_start']}→{r['cpu_c_max']} | {r['throttled']} |")


if __name__ == "__main__":
    main()
