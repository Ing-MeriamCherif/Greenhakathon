#!/usr/bin/env python3
"""Energy WITHOUT a wattmeter, for phones that hide the battery current (Redmi Note 10 5G, Android 13).

The battery level only moves in 1 % steps, so: run the model non-stop for a long time (phone UNPLUGGED,
adb over Wi-Fi), timestamp each 1 % step, and take the energy between the first and the last step:
    E = N_percent x (capacity_mAh / 100) x 3.6 C/mAh x mean voltage        P = E / time
Then J/image = P / FPS and FPS/W = FPS / P (total phone power: screen ON at the user's brightness, Wi-Fi on,
model running). The screen stays on because a phone with the screen off goes to sleep and pauses the run.
MIUI blocks adb from changing settings or pressing keys: set Sleep = Never by hand and leave the phone unlocked.
This is an ESTIMATE (about +/-15-25 %); the brief asks for a USB wattmeter.

  python3 energy_long.py models/yolo26n-seg_int8.tflite --serial 172.20.10.6:5555 --runs 15000
"""
import argparse, json, re, statistics, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADB = str(HERE / "tools" / "platform-tools" / "adb")
REMOTE = "/data/local/tmp/coasteye"

ap = argparse.ArgumentParser()
ap.add_argument("model")
ap.add_argument("--serial", required=True, help="adb serial, e.g. 172.20.10.6:5555 (Wi-Fi, cable OUT)")
ap.add_argument("--runs", type=int, default=15000, help="fixed number of images (about 23 min at 11 FPS)")
ap.add_argument("--threads", type=int, default=4)
ap.add_argument("--gpu", action="store_true")
a = ap.parse_args()


def sh(cmd, timeout=30):
    for _ in range(5):                                        # Wi-Fi adb can hiccup: retry, reconnect
        try:
            r = subprocess.run([ADB, "-s", a.serial, "shell", cmd], capture_output=True, text=True, timeout=timeout)
            if r.returncode == 0: return r.stdout
        except subprocess.TimeoutExpired:
            pass
        subprocess.run([ADB, "connect", a.serial], capture_output=True, timeout=15); time.sleep(2)
    return ""


def battery():
    d = {}
    for l in sh("dumpsys battery").splitlines():
        k, _, v = l.strip().partition(":")
        if k in ("level", "voltage", "temperature", "status", "Charge counter"): d[k] = int(v)
        if k in ("USB powered", "AC powered") and v.strip() == "true": d["plugged"] = True
    return d


model = Path(a.model)
b0 = battery()
if not b0: sys.exit(f"No answer from {a.serial}: adb connect it first.")
if b0.get("plugged"): sys.exit("The phone is plugged in: unplug the cable (adb stays on Wi-Fi).")
st = sh("dumpsys batterystats | grep -m1 'Last learned battery capacity'")
learned = int(re.search(r"(\d+)", st).group(1)) if re.search(r"\d+", st) else None
est = round(b0["Charge counter"] / b0["level"] / 10) if b0.get("Charge counter") and b0.get("level") else None
print(f"start: level {b0['level']} %, {b0['voltage']} mV | capacity learned {learned} mAh, counter-based {est} mAh")

saved = {k: sh(f"settings get system {k}").strip() for k in ("screen_brightness", "screen_brightness_mode", "screen_off_timeout")}
print("phone settings (unchanged):", saved)


def restore():
    pass                                                      # nothing was changed


def wake():
    if "mWakefulness=Awake" not in sh("dumpsys power | grep mWakefulness"): sh("input keyevent 224")


subprocess.run([ADB, "-s", a.serial, "push", str(model), f"{REMOTE}/{model.name}"], capture_output=True)
log = f"{REMOTE}/energy_long.log"
t0 = time.time(); samples = []; steps = []; last = b0["level"]
try:
    # MIUI refuses "settings put" (WRITE_SETTINGS) and "input keyevent" (INJECT_EVENTS) from adb, so the screen
    # must be kept on BY HAND: Settings > Lock screen > Sleep = Never, phone unlocked on the home screen.
    if "mWakefulness=Awake" not in sh("dumpsys power | grep mWakefulness"):
        sys.exit("The screen is off: set Sleep = Never in the phone settings, unlock it, and rerun.")
    sh(f"rm -f {log}; nohup {REMOTE}/benchmark_model --graph={REMOTE}/{model.name} --num_threads={a.threads} "
       f"--use_gpu={'true' if a.gpu else 'false'} --num_runs={a.runs} --warmup_runs=10 --min_secs=0 "
       f"--max_secs=100000 > {log} 2>&1 &")
    time.sleep(3)
    time.sleep(2)
    print(f"running {a.runs} images, screen must stay on. Do not touch or plug the phone.")
    while True:
        d = battery(); d["t"] = round(time.time() - t0, 1)
        d["awake"] = "mWakefulness=Awake" in sh("dumpsys power | grep mWakefulness")
        samples.append(d)
        if d.get("plugged"): sys.exit("The phone was plugged in during the run: measurement void.")
        if not d["awake"]: print(f"  {d['t']:7.0f} s  WARNING: screen is off, the phone may sleep (Sleep = Never?)")
        if "level" in d and d["level"] < last:
            steps.append((d["t"], d["level"])); last = d["level"]
            print(f"  {d['t']:7.0f} s  level {d['level']} %  {d.get('voltage')} mV  {d.get('temperature', 0) / 10:.1f} °C")
        if len(samples) % 10 == 0 and not sh("pidof benchmark_model").strip(): break
        time.sleep(3)
finally:
    sh("kill $(pidof benchmark_model) 2>/dev/null; true")
    restore()
time.sleep(2)
out = sh(f"cat {log}")
m = re.findall(r"count=(\d+).*?avg=([\d.e+]+)", out)
if not m: sys.exit("Benchmark output not found:\n" + out[-2000:])
count, avg_us = int(m[-1][0]), float(m[-1][1])
fps = 1e6 / avg_us

res = {"model": model.name, "backend": "gpu" if a.gpu else f"cpu{a.threads}t", "runs": a.runs, "seconds": round(time.time() - t0), "screen": f"on, brightness {saved.get('screen_brightness')}",
       "asleep_samples": sum(not s_["awake"] for s_ in samples),
       "images": count, "fps": round(fps, 2), "level_start": b0["level"], "level_end": samples[-1].get("level"),
       "steps": steps, "capacity_learned_mah": learned, "capacity_counter_mah": est, "method": "battery % steps (estimate)"}
if len(steps) >= 2:
    (ta, la), (tb, lb) = steps[0], steps[-1]
    v = statistics.mean(s["voltage"] for s in samples if ta <= s["t"] <= tb and "voltage" in s) / 1000
    for name, cap in (("learned", learned), ("counter", est)):
        if not cap: continue
        e_j = (la - lb) * cap / 100 * 3.6 * v
        p = e_j / (tb - ta)
        res[f"power_w_{name}_capacity"] = round(p, 3)
        res[f"j_per_image_{name}_capacity"] = round(p / fps, 4)
        res[f"fps_per_w_{name}_capacity"] = round(fps / p, 2)
    res["window_s"] = round(tb - ta); res["percent_used"] = la - lb; res["mean_voltage_v"] = round(v, 3)
else:
    res["note"] = "fewer than 2 battery steps: run longer"
(HERE / "results").mkdir(exist_ok=True)
json.dump({**res, "samples": samples}, open(HERE / "results" / f"energy_{model.stem}_{res['backend']}.json", "w"), indent=1)
print(json.dumps(res, indent=1))
