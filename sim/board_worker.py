"""Board worker in Python: connects a device to the ground station and runs the litter model on every tile it gets.

Runs wherever p5/litter_infer.py runs: Termux on the Android phone, the Raspberry Pi, a laptop.
Needs numpy, opencv and onnxruntime (or ncnn) only.

    python -m sim.board_worker --station http://<station>:8765 [--model model.onnx | --download] [--threads 4]

--download fetches the station's model.onnx and checks its SHA-256, so the board runs exactly the station's model.
On a phone, prefer the browser page http://localhost:8765/board/ (nothing to install); this worker is the fallback.
"""
import argparse, asyncio, hashlib, json, os, platform, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "p5"))


def device_info(model: Path, backend: str) -> dict:
    mem = None
    try:
        with open("/proc/meminfo") as f:
            mem = round(int(f.readline().split()[1]) / 1024)
    except OSError:
        pass
    name = platform.node()
    try:                                                   # Android (Termux): the phone's model name
        import subprocess
        m = subprocess.run(["getprop", "ro.product.model"], capture_output=True, text=True, timeout=2).stdout.strip()
        if m:
            name = f"{subprocess.run(['getprop', 'ro.product.manufacturer'], capture_output=True, text=True, timeout=2).stdout.strip()} {m}"
    except (OSError, subprocess.SubprocessError):
        pass
    return {"name": name, "platform": platform.platform(), "machine": platform.machine(), "cores": os.cpu_count(),
            "ram_mb": mem, "python": platform.python_version(), "runtime": "python worker"}


def file_sha(p: Path) -> str:
    h = hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()


async def run(a):
    import cv2  # noqa: F401  (fail early if OpenCV is missing)
    import websockets
    from litter_infer import LitterSeg
    from sim.board import run_litterseg, unpack_tile

    model = Path(a.model) if a.model else None
    if a.download or model is None:
        model = Path(a.cache) / "model.onnx"; model.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{a.station}/api/model.onnx", timeout=60) as r:
            data = r.read(); want = r.headers.get("X-Model-SHA256")
        got = hashlib.sha256(data).hexdigest()
        if want and got != want:
            raise SystemExit(f"model download corrupted: {got} != {want}")
        model.write_bytes(data)
        print(f"model downloaded ({len(data) / 2**20:.1f} MB), sha256 {got[:12]} verified")
    seg = LitterSeg(str(model), threads=a.threads)
    backend = f"{seg.backend} (python, {a.threads} threads)"
    sha = file_sha(model) if model.is_file() else None
    ws_url = a.station.replace("http://", "ws://").replace("https://", "wss://") + "/ws/board"
    while True:
        try:
            async with websockets.connect(ws_url, max_size=16 * 2**20, ping_interval=20) as ws:
                await ws.send(json.dumps({"type": "hello", "device": device_info(model, backend), "backend": backend,
                                          "model_sha256": sha}))
                print(f"connected to {ws_url}")
                loop = asyncio.get_running_loop()
                async for msg in ws:
                    if isinstance(msg, bytes):
                        head, jpeg = unpack_tile(msg)
                        try:
                            res = await loop.run_in_executor(None, run_litterseg, seg, jpeg, float(head.get("conf", 0.25)))
                            await ws.send(json.dumps({"type": "result", "id": head["id"], **res}))
                        except Exception as e:                     # report, keep serving
                            await ws.send(json.dumps({"type": "error", "id": head.get("id"), "message": repr(e)}))
                    else:
                        m = json.loads(msg)
                        if m.get("type") == "ping":
                            await ws.send(json.dumps({"type": "pong", "t": m.get("t")}))
                        elif m.get("type") == "welcome" and not m.get("model_ok"):
                            print("WARNING: this model is not the station's model (sha256 differs)")
        except (OSError, websockets.exceptions.WebSocketException) as e:
            print(f"station unreachable ({e}); retrying in 2 s"); await asyncio.sleep(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--station", default="http://localhost:8765")
    ap.add_argument("--model", help="model.onnx, model_int8.onnx or an NCNN folder (default: download)")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--cache", default=str(Path.home() / ".cache" / "coasteye"))
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    a.station = a.station.rstrip("/")
    try:
        asyncio.run(run(a))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
