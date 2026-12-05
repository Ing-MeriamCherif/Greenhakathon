#!/usr/bin/env python3
"""CoastEye edge server: the whole pipeline (coast map + litter + PosidoniaGuard) running on the board itself.

Runs on a Raspberry Pi (or any Linux box) and feeds the web console's "Live · Pi" tab.

  python coasteye_edge.py --camera 0 --replay ../web/public/data/drone           # USB webcam + replay folder
  python coasteye_edge.py --camera picam --pi --display                          # Pi camera, Pi speed preset, HDMI view
  python coasteye_edge.py --replay demo.mp4 --site ../web/out                    # video replay, also serves the static site

HTTP API (CORS open, default port 8000):
  GET  /api/info        board, models, settings          GET  /api/status   CPU per core, RAM, temperature, throttle, speed
  GET  /api/events      Server-Sent Events: 'status' every second, 'result' after every analysed frame
  GET  /api/stream      raw camera, MJPEG                 GET  /api/annotated   overlay drawn on the board, MJPEG
  GET  /api/frame/N.jpg  the exact frame result N was computed on       GET /api/coast/N.png   its coast map
  POST /api/analyze     body = an image file -> full pipeline result (JSON, images inline)
  POST /api/mode        {"mode": "camera" | "replay" | "pause"}          POST /api/next   next replay image
  POST /api/snapshot    save the current frame + result to --captures
HDMI window keys (with --display): m = switch camera/replay, n = next replay image, s = snapshot, c = coast layer, q = quit
"""
import argparse, base64, glob, json, mimetypes, os, platform, queue, shutil, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'models'))

ACT_BGR = {'MACHINE': (255, 134, 76), 'HUMAN': (30, 138, 255), 'PROTECT': (138, 208, 63), 'RECOVER': (255, 123, 183)}


# ---------------------------------------------------------------- inputs
class Camera:
    """USB / V4L2 camera through OpenCV (index or /dev/videoN), or the Pi camera module through Picamera2 ('picam')."""
    def __init__(self, spec, w=640, h=480):
        self.label = f'camera {spec}'
        if spec == 'picam':
            from picamera2 import Picamera2
            self.cam = Picamera2()
            self.cam.configure(self.cam.create_video_configuration(main={'size': (w, h), 'format': 'RGB888'}))  # BGR in memory
            self.cam.start(); self.read = lambda: self.cam.capture_array()
        else:
            dev = int(spec) if str(spec).isdigit() else spec
            self.cap = cv2.VideoCapture(dev, cv2.CAP_V4L2) if sys.platform.startswith('linux') else cv2.VideoCapture(dev)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, w); self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            if not self.cap.isOpened(): raise RuntimeError(f'cannot open camera {spec}')
            self.read = lambda: (lambda ok_f: ok_f[1] if ok_f[0] else None)(self.cap.read())


class Replay:
    """A folder of images (one every `interval` s, or on 'next') or a video file (looped at its own speed)."""
    def __init__(self, path, interval=6.0):
        self.label = f'replay {os.path.basename(os.path.normpath(path))}'
        self.interval, self.t0, self.i = interval, time.time(), 0
        if os.path.isdir(path):
            self.files = sorted(f for f in glob.glob(os.path.join(path, '*')) if f.lower().endswith(('.jpg', '.jpeg', '.png'))
                                and not f.endswith('_coast.png'))
            if not self.files: raise RuntimeError(f'no images in {path}')
            self.cache = {}; self.video = None
        else:
            self.video = cv2.VideoCapture(path); self.fps = self.video.get(cv2.CAP_PROP_FPS) or 25
            if not self.video.isOpened(): raise RuntimeError(f'cannot open video {path}')

    def next(self):
        if self.video is None: self.i = (self.i + 1) % len(self.files); self.t0 = time.time()

    def read(self):
        if self.video is not None:
            time.sleep(1 / self.fps)
            ok, f = self.video.read()
            if not ok: self.video.set(cv2.CAP_PROP_POS_FRAMES, 0); ok, f = self.video.read()
            return f if ok else None
        if time.time() - self.t0 > self.interval: self.next()
        time.sleep(0.05)
        f = self.files[self.i]
        if f not in self.cache: self.cache = {f: cv2.imread(f)}
        return self.cache[f]

    @property
    def name(self):
        return os.path.basename(self.files[self.i]) if self.video is None else self.label


# ---------------------------------------------------------------- board vitals
def read(path, default=''):
    try:
        with open(path) as fh: return fh.read()
    except OSError: return default

def board_name():
    m = read('/proc/device-tree/model').strip('\x00 \n')
    if m: return m
    for line in read('/proc/cpuinfo').splitlines():
        if line.lower().startswith(('model name', 'hardware')): return line.split(':', 1)[1].strip()
    return platform.processor() or platform.machine()

def cpu_name():
    info = read('/proc/cpuinfo'); parts = {}
    for line in info.splitlines():
        if ':' in line: k, v = line.split(':', 1); parts.setdefault(k.strip().lower(), v.strip())
    if 'model name' in parts: return parts['model name']
    impl = {'0xd03': 'Cortex-A53', '0xd08': 'Cortex-A72', '0xd0b': 'Cortex-A76'}.get(parts.get('cpu part', ''), 'ARM')
    return f'{os.cpu_count()}× {impl}'

class Vitals:
    def __init__(self):
        self.prev = self._times(); self.throttle = None; self.t_thr = 0
        self.has_vcgencmd = shutil.which('vcgencmd') is not None

    @staticmethod
    def _times():
        out = []
        for line in read('/proc/stat').splitlines():
            if line.startswith('cpu') and line[3:4].isdigit():
                v = list(map(int, line.split()[1:])); out.append((sum(v), v[3] + v[4]))
        return out

    def sample(self):
        now = self._times()
        cores = [round(100 * (1 - (i1 - i0) / max(1, t1 - t0)), 1) for (t0, i0), (t1, i1) in zip(self.prev, now)]
        self.prev = now
        mem = {l.split(':')[0]: int(l.split()[1]) for l in read('/proc/meminfo').splitlines() if l.split()}
        temps, cpu_t = [], None
        for z in glob.glob('/sys/class/thermal/thermal_zone*'):
            t = read(f'{z}/temp').strip()
            if t.lstrip('-').isdigit():
                temps.append(int(t) / 1000)
                if read(f'{z}/type').strip() in ('cpu-thermal', 'soc-thermal', 'x86_pkg_temp'): cpu_t = int(t) / 1000
        if cpu_t is not None: temps = [cpu_t]
        freq = read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq').strip()
        if self.has_vcgencmd and time.time() - self.t_thr > 5:
            try:
                o = subprocess.run(['vcgencmd', 'get_throttled'], capture_output=True, text=True, timeout=2).stdout
                self.throttle = o.strip().split('=')[-1]
            except Exception: pass
            self.t_thr = time.time()
        flags = int(self.throttle, 16) if self.throttle else 0
        rss = next((int(l.split()[1]) for l in read('/proc/self/status').splitlines() if l.startswith('VmRSS')), 0)
        return dict(cores=cores, cpu=round(sum(cores) / max(1, len(cores)), 1),
                    mem_total=mem.get('MemTotal', 0) // 1024, mem_used=(mem.get('MemTotal', 0) - mem.get('MemAvailable', 0)) // 1024,
                    swap_used=(mem.get('SwapTotal', 0) - mem.get('SwapFree', 0)) // 1024, rss=rss // 1024,
                    temp=round(max(temps), 1) if temps else None, mhz=int(freq) // 1000 if freq.isdigit() else None,
                    throttled=self.throttle, under_voltage=bool(flags & 0x1), throttling=bool(flags & 0x4),
                    under_voltage_since_boot=bool(flags & 0x10000))


# ---------------------------------------------------------------- the edge node
class Edge:
    def __init__(self, a):
        from pipeline import Pipeline, square, coast_png, to_web, COAST_RGB
        from posidonia_guard import analyze
        self.square, self.coast_png, self.to_web, self.COAST_RGB, self.analyze = square, coast_png, to_web, COAST_RGB, analyze
        self.a = a
        t = time.time()
        self.pipe = Pipeline(coast_weights=a.coast_weights, yolo_weights=a.yolo, device=a.device, coast_size=a.coast_size,
                             yolo_imgsz=a.imgsz, conf=a.conf, threads=a.threads)
        self.load_s = round(time.time() - t, 1)
        self.sources = {}
        if a.camera is not None:
            try: self.sources['camera'] = Camera(a.camera, a.width, a.height)
            except Exception as e: print('camera unavailable:', e, flush=True)
        if a.replay: self.sources['replay'] = Replay(a.replay, a.interval)
        self.mode = 'camera' if 'camera' in self.sources else ('replay' if 'replay' in self.sources else 'pause')
        self.lock, self.pipe_lock, self.new_frame = threading.Lock(), threading.Lock(), threading.Event()
        self.frame = None; self.frame_seq = 0; self.stream_jpg = None; self.stream_seq = 0
        self.result = None; self.seq = 0; self.store = {}; self.lab = None; self.lab_age = 0; self.hist = []
        self.subs = []; self.vit = Vitals(); self.status = {}; self.fps = 0.0; self.show_coast = True
        self.info = dict(hostname=socket.gethostname(), board=board_name(), cpu=cpu_name(), cores=os.cpu_count(),
                         arch=platform.machine(), python=platform.python_version(), device=self.pipe.device,
                         coast=dict(model='DINOv2-S/14 + head', input=self.pipe.coast.size, every=a.coast_every),
                         litter=dict(model=os.path.basename(os.path.normpath(a.yolo)), imgsz=a.imgsz, conf=a.conf),
                         sources={k: v.label for k, v in self.sources.items()}, load_s=self.load_s, started=time.time())
        import torch; self.info['torch'] = torch.__version__; self.info['threads'] = torch.get_num_threads()

    # -- pub/sub for Server-Sent Events
    def publish(self, kind, payload):
        msg = f'event: {kind}\ndata: {json.dumps(payload, separators=(",", ":"))}\n\n'.encode()
        for q in list(self.subs):
            try: q.put_nowait(msg)
            except queue.Full: pass

    # -- threads
    def capture_loop(self):
        last_enc = 0
        while True:
            src = self.sources.get(self.mode)
            if src is None: time.sleep(0.1); continue
            f = src.read()
            if f is None: time.sleep(0.05); continue
            with self.lock: self.frame = f; self.frame_seq += 1
            self.new_frame.set()
            if time.time() - last_enc >= 1 / self.a.stream_fps and self.subs_stream > 0:
                ok, b = cv2.imencode('.jpg', f, [cv2.IMWRITE_JPEG_QUALITY, 70])
                if ok: self.stream_jpg = b.tobytes(); self.stream_seq += 1
                last_enc = time.time()

    subs_stream = 0

    def keep(self, lit):
        """Live smoothing: show an item if it is very confident, or was also seen (same class, nearby) in one of the
        last 2 frames. Stops one-frame flickers from reaching the screen."""
        cen = [(c, np.mean([p[0] for p in poly]), np.mean([p[1] for p in poly])) for c, s, poly in lit]
        out = [t for t, (c, x, y) in zip(lit, cen)
               if t[1] >= self.a.sure or any(any(pc == c and abs(px - x) < 48 and abs(py - y) < 48 for pc, px, py in h) for h in self.hist)]
        self.hist = (self.hist + [cen])[-2:]
        return out if self.a.smooth else lit

    def infer_loop(self):
        last_seq, t_prev = 0, time.time()
        while True:
            self.new_frame.wait(0.5)
            if self.mode == 'pause': self.new_frame.clear(); continue
            with self.lock:
                if self.frame is None or self.frame_seq == last_seq: self.new_frame.clear(); continue
                f, last_seq = self.frame, self.frame_seq
            self.new_frame.clear()
            rgb = self.square(f[:, :, ::-1], 640)
            reuse = self.lab is not None and self.lab_age < self.a.coast_every - 1
            with self.pipe_lock:
                t0 = time.perf_counter()
                r = self.pipe.run(rgb, lab=self.lab if reuse else None, keep=self.keep)
                total = (time.perf_counter() - t0) * 1000
            self.lab = r['lab']; self.lab_age = self.lab_age + 1 if reuse else 0
            now = time.time(); self.fps = 0.7 * self.fps + 0.3 * (1 / max(1e-3, now - t_prev)) if self.fps else 1 / max(1e-3, now - t_prev); t_prev = now
            self.emit(rgb, r, total, reuse)

    def emit(self, rgb, r, total, reuse):
        self.seq += 1; s = self.seq
        ok, jpg = cv2.imencode('.jpg', np.ascontiguousarray(rgb[:, :, ::-1]), [cv2.IMWRITE_JPEG_QUALITY, 80])
        png = self.coast_png(r['lab']) if not reuse or s - 1 not in self.store else self.store[s - 1][1]
        self.store[s] = (jpg.tobytes(), png, rgb, r['lab']); self.store.pop(s - 6, None)
        w = self.to_web(r, poly_step=2); w['ms']['total'] = round(total, 1)
        src = self.sources.get(self.mode)
        self.result = dict(seq=s, t=int(time.time() * 1000), mode=self.mode, source=getattr(src, 'name', getattr(src, 'label', '')),
                           coast_reused=reuse, fps=round(self.fps, 2), frame=f'/api/frame/{s}.jpg', coastPng=f'/api/coast/{s}.png', **w)
        self.publish('result', self.result)

    def status_loop(self):
        while True:
            v = self.vit.sample()
            self.status = dict(**v, fps=round(self.fps, 2), mode=self.mode, seq=self.seq, clients=len(self.subs),
                               ms=(self.result or {}).get('ms'), uptime=int(time.time() - self.info['started']))
            self.publish('status', self.status)
            time.sleep(1)

    # -- one-shot analysis (gallery / uploads): full pipeline, no smoothing, never reuses the live coast map
    def analyze_bytes(self, data):
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None: raise ValueError('not an image')
        rgb = self.square(img[:, :, ::-1], 640)
        with self.pipe_lock:
            t0 = time.perf_counter(); r = self.pipe.run(rgb); total = (time.perf_counter() - t0) * 1000
        w = self.to_web(r); w['ms']['total'] = round(total, 1)
        ok, jpg = cv2.imencode('.jpg', np.ascontiguousarray(rgb[:, :, ::-1]), [cv2.IMWRITE_JPEG_QUALITY, 85])
        return dict(host=self.info['hostname'], board=self.info['board'], t=int(time.time() * 1000),
                    frame='data:image/jpeg;base64,' + base64.b64encode(jpg.tobytes()).decode(),
                    coastPng='data:image/png;base64,' + base64.b64encode(self.coast_png(r['lab'])).decode(), **w)

    def snapshot(self):
        if not self.result: return None
        s = self.result['seq']; os.makedirs(self.a.captures, exist_ok=True)
        stem = os.path.join(self.a.captures, time.strftime('%Y%m%d_%H%M%S') + f'_{s}')
        jpg, png, _, _ = self.store.get(s, (None, None, None, None))
        if jpg: open(stem + '.jpg', 'wb').write(jpg); open(stem + '_coast.png', 'wb').write(png)
        json.dump(self.result, open(stem + '.json', 'w'), indent=1)
        return os.path.basename(stem)

    # -- overlay drawn on the board (HDMI window and /api/annotated)
    def render(self, size=720):
        res = self.result
        if not res or res['seq'] not in self.store:
            img = np.zeros((size, size, 3), np.uint8); cv2.putText(img, 'CoastEye - waiting for the first frame', (30, size // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (230, 240, 235), 2)
            return img
        _, _, rgb, lab = self.store[res['seq']]
        out = np.ascontiguousarray(rgb[:, :, ::-1]).copy()
        if self.show_coast: out = cv2.addWeighted(out, 0.55, self.COAST_RGB[np.minimum(lab, 5)][:, :, ::-1], 0.45, 0)
        ov = out.copy(); W = out.shape[1]
        for c in res['cells']:
            if c['action'] in ACT_BGR:
                x0, y0, x1, y1 = [int(v * W) for v in c['box']]
                cv2.rectangle(ov, (x0, y0), (x1 - 1, y1 - 1), ACT_BGR[c['action']], -1)
        out = cv2.addWeighted(ov, 0.28, out, 0.72, 0)
        for c in res['cells']:
            if c['action'] in ACT_BGR:
                x0, y0, x1, y1 = [int(v * W) for v in c['box']]
                cv2.rectangle(out, (x0, y0), (x1 - 1, y1 - 1), ACT_BGR[c['action']], 2)
        for l in res['litter']:
            pts = (np.array(l['poly']) * W).astype(np.int32)
            cv2.polylines(out, [pts], True, (75, 75, 255), 2)
            x, y = pts[:, 0].min(), max(14, pts[:, 1].min() - 6)
            cv2.putText(out, f"{l['cls']} {l['conf']:.2f}", (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        out = cv2.resize(out, (size, size))
        st, ms = self.status, res['ms']
        bar = np.full((64, size, 3), (21, 16, 2), np.uint8)
        l1 = f"CoastEye edge  |  {self.info['hostname']}  |  {self.info['cpu']}  |  {res['mode']}"
        l2 = (f"coast {ms.get('coast', 0):.0f} ms{' (reused)' if res['coast_reused'] else ''}  litter {ms.get('litter', 0):.0f} ms  "
              f"guard {ms.get('guard', 0):.0f} ms  |  {res['fps']:.2f} fps  |  CPU {st.get('cpu', 0):.0f}%  RAM {st.get('mem_used', 0)}/{st.get('mem_total', 0)} MiB"
              + (f"  |  {st['temp']:.0f} C" if st.get('temp') else '') + (f"  |  throttled {st['throttled']}" if st.get('throttled') else ''))
        cv2.putText(bar, l1, (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (238, 242, 233), 1, cv2.LINE_AA)
        cv2.putText(bar, l2, (12, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (197, 209, 79), 1, cv2.LINE_AA)
        return np.vstack([bar, out])

    _annot = (None, None)
    def annotated_jpg(self):
        """(seq, jpeg) of the on-board overlay, rendered once per result however many viewers there are."""
        s = self.result['seq'] if self.result else 0
        if self._annot[0] != s:
            self._annot = (s, cv2.imencode('.jpg', self.render(720), [cv2.IMWRITE_JPEG_QUALITY, 75])[1].tobytes())
        return self._annot

    def display_loop(self):
        win = 'CoastEye'
        cv2.namedWindow(win, cv2.WINDOW_NORMAL); cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        while True:
            cv2.imshow(win, self.render(720))
            k = cv2.waitKey(100) & 0xFF
            if k == ord('q'): os._exit(0)
            elif k == ord('m'): self.switch()
            elif k == ord('n') and 'replay' in self.sources: self.sources['replay'].next()
            elif k == ord('s'): print('snapshot', self.snapshot(), flush=True)
            elif k == ord('c'): self.show_coast = not self.show_coast

    def switch(self, mode=None):
        order = [m for m in ('camera', 'replay') if m in self.sources] + ['pause']
        self.mode = mode if mode in order else order[(order.index(self.mode) + 1) % len(order)]
        self.lab = None; self.hist = []
        self.publish('mode', {'mode': self.mode})
        return self.mode


# ---------------------------------------------------------------- HTTP
def make_handler(edge, site):
    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass

        def cors(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')

        def send(self, code, body, ctype='application/json', cache='no-store'):
            if isinstance(body, (dict, list)): body = json.dumps(body, separators=(',', ':')).encode()
            elif isinstance(body, str): body = body.encode()
            self.send_response(code); self.cors()
            self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', cache); self.end_headers()
            if self.command != 'HEAD': self.wfile.write(body)

        def do_OPTIONS(self):
            self.send_response(204); self.cors(); self.send_header('Content-Length', '0'); self.end_headers()

        def body(self):
            n = int(self.headers.get('Content-Length', 0) or 0)
            if n > 25 * 1024 * 1024: raise ValueError('too large')
            return self.rfile.read(n) if n else b''

        def mjpeg(self, get):
            self.send_response(200); self.cors()
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
            self.send_header('Cache-Control', 'no-store'); self.send_header('Connection', 'close'); self.end_headers()
            self.close_connection = True
            last = None
            try:
                while True:
                    key, jpg = get()
                    if jpg is not None and key != last:
                        self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ' + str(len(jpg)).encode() + b'\r\n\r\n' + jpg + b'\r\n')
                        last = key
                    time.sleep(1 / edge.a.stream_fps)
            except (BrokenPipeError, ConnectionResetError, OSError): pass

        def do_HEAD(self):
            if urlparse(self.path).path in ('/api/events', '/api/stream', '/api/annotated'):
                self.send_response(200); self.cors(); self.send_header('Content-Length', '0'); self.end_headers(); return
            self.do_GET()

        def do_GET(self):
            path = urlparse(self.path).path
            try:
                if path == '/api/info': return self.send(200, edge.info)
                if path == '/api/status': return self.send(200, edge.status)
                if path == '/api/result': return self.send(200, edge.result or {})
                if path.startswith('/api/frame/') or path.startswith('/api/coast/'):
                    s = int(path.rsplit('/', 1)[1].split('.')[0]); item = edge.store.get(s)
                    if not item: return self.send(404, {'error': 'gone'})
                    return self.send(200, item[0] if 'frame' in path else item[1], 'image/jpeg' if 'frame' in path else 'image/png', 'public, max-age=60')
                if path == '/api/stream':
                    edge.subs_stream += 1
                    try: return self.mjpeg(lambda: (edge.stream_seq, edge.stream_jpg))
                    finally: edge.subs_stream -= 1
                if path == '/api/annotated':
                    return self.mjpeg(edge.annotated_jpg)
                if path == '/api/events': return self.events()
                if path.startswith('/api/'): return self.send(404, {'error': 'unknown endpoint'})
                return self.static(path)
            except (BrokenPipeError, ConnectionResetError): pass

        def events(self):
            q = queue.Queue(maxsize=8); edge.subs.append(q)
            self.send_response(200); self.cors()
            self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection', 'close'); self.send_header('X-Accel-Buffering', 'no'); self.end_headers()
            self.close_connection = True
            try:
                self.wfile.write(f'retry: 1500\nevent: info\ndata: {json.dumps(edge.info)}\n\n'.encode())
                if edge.status: self.wfile.write(f'event: status\ndata: {json.dumps(edge.status)}\n\n'.encode())
                if edge.result: self.wfile.write(f'event: result\ndata: {json.dumps(edge.result)}\n\n'.encode())
                self.wfile.flush()
                while True:
                    try: msg = q.get(timeout=10)
                    except queue.Empty: msg = b': ping\n\n'
                    self.wfile.write(msg); self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError): pass
            finally:
                if q in edge.subs: edge.subs.remove(q)

        def static(self, path):
            if not site: return self.send(200, {'coasteye_edge': edge.info['hostname'], 'api': '/api/info'})
            rel = path.lstrip('/') or 'index.html'
            cands = [rel, rel + '.html', os.path.join(rel, 'index.html')]
            for c in cands:
                f = os.path.realpath(os.path.join(site, c))
                if f.startswith(os.path.realpath(site) + os.sep) and os.path.isfile(f):
                    ctype = mimetypes.guess_type(f)[0] or 'application/octet-stream'
                    cache = 'public, max-age=31536000, immutable' if '/_next/static/' in f else 'no-cache'
                    return self.send(200, open(f, 'rb').read(), ctype, cache)
            f = os.path.join(site, '404.html')
            return self.send(404, open(f, 'rb').read() if os.path.isfile(f) else b'not found', 'text/html')

        def do_POST(self):
            path = urlparse(self.path).path
            try:
                if path == '/api/analyze': return self.send(200, edge.analyze_bytes(self.body()))
                if path == '/api/mode':
                    b = self.body(); m = json.loads(b or b'{}').get('mode')
                    return self.send(200, {'mode': edge.switch(m)})
                if path == '/api/next':
                    if 'replay' in edge.sources: edge.sources['replay'].next()
                    return self.send(200, {'ok': True})
                if path == '/api/snapshot': return self.send(200, {'saved': edge.snapshot()})
                return self.send(404, {'error': 'unknown endpoint'})
            except ValueError as e: return self.send(400, {'error': str(e)})
            except (BrokenPipeError, ConnectionResetError): pass
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    M = os.path.join(HERE, '..', 'models', 'weights')
    ap.add_argument('--camera', help="camera: index (0), /dev/videoN, or 'picam' for the Pi camera module")
    ap.add_argument('--replay', help='folder of drone frames or a video file (second demo mode)')
    ap.add_argument('--interval', type=float, default=6.0, help='seconds per replay image')
    ap.add_argument('--width', type=int, default=640); ap.add_argument('--height', type=int, default=480)
    ap.add_argument('--coast-weights', default=os.path.join(M, 'coast_head.pt'))
    ap.add_argument('--yolo', default=os.path.join(M, 'litter_yolo26s-seg.pt'), help='.pt, or an exported *_ncnn_model folder')
    ap.add_argument('--device', default='cpu', help="'cpu' (the board) or 'cuda'")
    ap.add_argument('--coast-size', type=int, default=644, help='DINOv2 input: 644 best, 448 / 364 faster')
    ap.add_argument('--coast-every', type=int, default=1, help='run the coast model every N frames, reuse its map in between')
    ap.add_argument('--imgsz', type=int, default=640, help='YOLO input size')
    ap.add_argument('--conf', type=float, default=0.55, help='litter confidence threshold (0.55: precision 0.89, recall 0.86 on the test set)')
    ap.add_argument('--sure', type=float, default=0.75, help='items above this confidence skip the 2-frame confirmation')
    ap.add_argument('--no-smooth', dest='smooth', action='store_false', help='disable the 2-frame confirmation')
    ap.add_argument('--threads', type=int, default=None)
    ap.add_argument('--pi', action='store_true', help='Raspberry Pi 3 preset: coast 364 px every 3rd frame, YOLO 416, 4 threads')
    ap.add_argument('--stream-fps', type=float, default=10)
    ap.add_argument('--display', action='store_true', help='fullscreen overlay on the HDMI screen')
    ap.add_argument('--site', help='also serve the static site (web/out) from this board')
    ap.add_argument('--captures', default=os.path.join(HERE, 'captures'))
    ap.add_argument('--host', default='0.0.0.0'); ap.add_argument('--port', type=int, default=8000)
    a = ap.parse_args()
    if a.pi:
        a.coast_size, a.coast_every, a.imgsz, a.threads = 364, max(a.coast_every, 3), 416, a.threads or 4
    if a.camera is None and not a.replay: ap.error('give --camera and/or --replay')
    n = str(a.threads or os.cpu_count())
    for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(k, n)  # before torch loads
    cv2.setNumThreads(int(n))
    print('loading models…', flush=True)
    edge = Edge(a)
    print(f"ready in {edge.load_s}s on {edge.info['board']} ({edge.info['cpu']}), device {edge.info['device']}, "
          f"sources {list(edge.sources)}, mode {edge.mode}", flush=True)
    for fn in (edge.capture_loop, edge.infer_loop, edge.status_loop):
        threading.Thread(target=fn, daemon=True).start()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(edge, a.site)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f'serving on http://{socket.gethostname()}.local:{a.port}  (API under /api/)', flush=True)
    try:
        if a.display: edge.display_loop()
        else:
            while True: time.sleep(3600)
    except KeyboardInterrupt: pass


if __name__ == '__main__':
    main()
