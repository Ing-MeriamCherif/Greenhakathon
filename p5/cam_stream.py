"""Live webcam view from the Pi, in the laptop's browser: http://<pi-ip>:8000
  /        raw camera (MJPEG)
  /seg     same camera with the litter model's masks (slower: one frame per inference, ~1-2 s)
The camera is reopened automatically when a start fails (weak power makes the first starts fail).
Usage: python cam_stream.py [--model models/ncnn_fp16] [--port 8000]
"""
import argparse, os, sys, threading, time

import cv2
from flask import Flask, Response

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="models/ncnn_fp16"); ap.add_argument("--port", type=int, default=8000)
ap.add_argument("--dev", default="/dev/video0")
a = ap.parse_args()

latest, lock = None, threading.Lock()


def grabber():
    global latest
    while True:
        cap = cv2.VideoCapture(a.dev, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        fails = 0
        while fails < 20:
            ok, f = cap.read()
            if ok:
                fails = 0
                with lock: latest = f
            else:
                fails += 1; time.sleep(0.05)
        cap.release(); print("camera start failed, retrying", flush=True); time.sleep(1)


app = Flask(__name__)
_model = None


def frames(seg):
    global _model
    if seg and _model is None:
        from litter_infer import LitterSeg
        _model = LitterSeg(a.model)
    while True:
        with lock: f = None if latest is None else latest.copy()
        if f is None:
            time.sleep(0.2); continue
        if seg:
            from litter_infer import draw
            d = _model(f); f = draw(f, d)
            cv2.putText(f, f"{len(d['boxes'])} items  {d['ms']['total']:.0f} ms", (10, 25), 0, 0.7, (0, 255, 255), 2)
        else:
            time.sleep(0.06)
        ok, jpg = cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 75])
        yield b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + jpg.tobytes() + b"\r\n"


@app.route("/")
def raw(): return Response(frames(False), mimetype="multipart/x-mixed-replace; boundary=f")


@app.route("/seg")
def seg(): return Response(frames(True), mimetype="multipart/x-mixed-replace; boundary=f")


if __name__ == "__main__":
    threading.Thread(target=grabber, daemon=True).start()
    app.run(host="0.0.0.0", port=a.port, threaded=True)
