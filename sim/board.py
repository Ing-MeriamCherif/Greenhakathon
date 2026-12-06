"""Link between the ground station and the board that runs the litter model.

Protocol (WebSocket /ws/board):
  board  -> station  {"type": "hello", "device": {...}, "backend": "...", "model_sha256": "..."}
  station -> board   binary: 4-byte big-endian header length, header JSON {"type": "tile", "id", "conf"}, JPEG bytes
  board  -> station  {"type": "result", "id", "dets": [{"c", "s", "b": [x0, y0, x1, y1], "m": mask}], "ms": {...}}
  station -> board   {"type": "ping", "t"}  ->  board  {"type": "pong", "t"}
A mask is {"x", "y", "w", "h", "bits"}: the box region of the 640 x 640 mask, packed bits (row-major, MSB first), base64.

Boards: RemoteBoard (the phone's browser page /board, or sim/board_worker.py on any device) and ReferenceBoard
(the same model on the ground station's CPU, only for development; every result it gives is marked as such).
"""
import asyncio, hashlib, json, platform, struct, time, uuid
from collections import deque
from pathlib import Path

import cv2
import numpy as np

from .geo import encode_mask


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack_tile(header: dict, jpeg: bytes) -> bytes:
    h = json.dumps(header).encode()
    return struct.pack(">I", len(h)) + h + jpeg


def unpack_tile(buf: bytes) -> tuple[dict, bytes]:
    n = struct.unpack(">I", buf[:4])[0]
    return json.loads(buf[4:4 + n]), buf[4 + n:]


def run_litterseg(seg, jpeg: bytes, conf: float) -> dict:
    """Run p5/litter_infer.LitterSeg on one JPEG tile; answer in the protocol's result format."""
    t0 = time.perf_counter()
    img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    t1 = time.perf_counter()
    seg.conf = conf
    out = seg(img)
    dets = []
    for b, s, c, m in zip(out["boxes"], out["scores"], out["classes"], out["masks"]):
        x0, y0 = int(np.floor(b[0])), int(np.floor(b[1]))
        x1, y1 = int(np.ceil(b[2])), int(np.ceil(b[3]))
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(max(x1, x0 + 1), m.shape[1]), min(max(y1, y0 + 1), m.shape[0])
        dets.append({"c": int(c), "s": round(float(s), 4), "b": [round(float(v), 1) for v in b],
                     "m": encode_mask(m[y0:y1, x0:x1], x0, y0)})
    ms = {k: round(v, 2) for k, v in out["ms"].items()}
    ms["decode"] = round((t1 - t0) * 1e3, 2)
    ms["total"] = round((time.perf_counter() - t0) * 1e3, 2)
    return {"dets": dets, "ms": ms}


class BoardError(RuntimeError):
    pass


class Board:
    """Common interface: `await infer(jpeg, conf)` -> result dict; `info()` for the UI."""
    kind = "board"

    def __init__(self):
        self.id = uuid.uuid4().hex[:8]
        self.connected_at = time.time()
        self.lat = deque(maxlen=300)          # board compute time per tile (ms), as the board reports it
        self.rtt = deque(maxlen=300)          # round trip seen by the station (ms)
        self.n_done = 0
        self.alive = True

    def _record(self, res: dict, rtt_ms: float):
        self.n_done += 1
        self.rtt.append(rtt_ms)
        if "total" in res.get("ms", {}):
            self.lat.append(float(res["ms"]["total"]))

    def stats(self) -> dict:
        def pct(v, q):
            return round(float(np.percentile(list(v), q)), 1) if v else None
        return {"tiles": self.n_done, "lat_p50_ms": pct(self.lat, 50), "lat_p95_ms": pct(self.lat, 95),
                "rtt_p50_ms": pct(self.rtt, 50), "rtt_p95_ms": pct(self.rtt, 95),
                "fps": round(1000 / float(np.median(list(self.lat))), 2) if self.lat else None}


class RemoteBoard(Board):
    kind = "remote"

    def __init__(self, ws, hello: dict, expected_sha: str | None):
        super().__init__()
        self.ws = ws
        self.hello = hello
        self.model_ok = expected_sha is None or hello.get("model_sha256") in (None, "", expected_sha)
        self.model_verified = bool(expected_sha and hello.get("model_sha256") == expected_sha)
        self.pending: dict[str, asyncio.Future] = {}
        self.sent_at: dict[str, float] = {}
        self.last_seen = time.time()
        self.extra: dict = {}
        self.send_lock = asyncio.Lock()
        self.ip = ws.client.host if getattr(ws, "client", None) else None   # lets the console tell which phone this is

    def info(self) -> dict:
        d = self.hello.get("device", {})
        return {"id": self.id, "kind": self.kind, "device": d, "backend": self.hello.get("backend"),
                "model_ok": self.model_ok, "model_verified": self.model_verified, "alive": self.alive,
                "is_reference": False, "ip": self.ip, "connected_at": self.connected_at, "last_seen": self.last_seen,
                "extra": self.extra, **self.stats()}

    async def infer(self, jpeg: bytes, conf: float, timeout: float = 20.0) -> dict:
        if not self.alive:
            raise BoardError("board disconnected")
        rid = uuid.uuid4().hex[:12]
        fut = asyncio.get_running_loop().create_future()
        self.pending[rid] = fut
        self.sent_at[rid] = time.perf_counter()
        try:
            async with self.send_lock:
                await self.ws.send_bytes(pack_tile({"type": "tile", "id": rid, "conf": conf}, jpeg))
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError as e:
            raise BoardError(f"no answer from the board in {timeout:.0f} s") from e
        except Exception as e:
            if isinstance(e, BoardError):
                raise
            raise BoardError(str(e)) from e
        finally:
            self.pending.pop(rid, None); self.sent_at.pop(rid, None)

    def on_message(self, msg: dict):
        self.last_seen = time.time()
        t = msg.get("type")
        if t == "result":
            rid = msg.get("id")
            fut = self.pending.get(rid)
            if fut and not fut.done():
                rtt = (time.perf_counter() - self.sent_at.get(rid, time.perf_counter())) * 1e3
                self._record(msg, rtt)
                fut.set_result(msg)
        elif t == "error":
            rid = msg.get("id")
            fut = self.pending.get(rid)
            if fut and not fut.done():
                fut.set_exception(BoardError(msg.get("message", "board error")))
        elif t == "stats":
            self.extra = {k: v for k, v in msg.items() if k != "type"}

    def close(self):
        self.alive = False
        for fut in self.pending.values():
            if not fut.done():
                fut.set_exception(BoardError("board disconnected"))


class ReferenceBoard(Board):
    """The model on the ground station's own CPU (development and fallback). Never presented as the board."""
    kind = "reference"

    def __init__(self, model: Path, threads: int = 4):
        super().__init__()
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p5"))
        from litter_infer import LitterSeg
        self.seg = LitterSeg(str(model), threads=threads)
        self.model = model
        self.lock = asyncio.Lock()

    def info(self) -> dict:
        return {"id": self.id, "kind": self.kind, "alive": True, "is_reference": True, "model_ok": True,
                "model_verified": True, "backend": f"onnxruntime (CPU) on the ground station",
                "device": {"name": f"Ground station reference ({platform.node()}), NOT the board",
                           "platform": platform.platform(), "cores": __import__("os").cpu_count()},
                "connected_at": self.connected_at, **self.stats()}

    async def infer(self, jpeg: bytes, conf: float, timeout: float = 20.0) -> dict:
        async with self.lock:
            t0 = time.perf_counter()
            res = await asyncio.get_running_loop().run_in_executor(None, run_litterseg, self.seg, jpeg, conf)
            self._record(res, (time.perf_counter() - t0) * 1e3)
            return res


def compare_results(a: dict, b: dict, box_iou: float = 0.5) -> dict:
    """Detections of two boards on the same tile: matched one to one by class and box IoU; mask IoU on the matches."""
    from .geo import decode_mask

    def full(d):
        m = np.zeros((640, 640), bool); r = decode_mask(d["m"]); x, y = d["m"]["x"], d["m"]["y"]
        m[y:y + r.shape[0], x:x + r.shape[1]] = r
        return m

    def biou(p, q):
        x0, y0 = max(p[0], q[0]), max(p[1], q[1]); x1, y1 = min(p[2], q[2]), min(p[3], q[3])
        inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
        u = (p[2] - p[0]) * (p[3] - p[1]) + (q[2] - q[0]) * (q[3] - q[1]) - inter
        return inter / u if u > 0 else 0.0

    da, db = a.get("dets", []), b.get("dets", [])
    used, pairs = set(), []
    for i, p in enumerate(da):
        best, bj = box_iou, None
        for j, q in enumerate(db):
            if j in used or q["c"] != p["c"]:
                continue
            v = biou(p["b"], q["b"])
            if v >= best:
                best, bj = v, j
        if bj is not None:
            used.add(bj)
            ma, mb = full(p), full(db[bj])
            u = (ma | mb).sum()
            pairs.append({"box_iou": best, "mask_iou": float((ma & mb).sum() / u) if u else 1.0,
                          "score_diff": abs(p["s"] - db[bj]["s"])})
    return {"a": len(da), "b": len(db), "matched": len(pairs),
            "mask_iou": [round(x["mask_iou"], 4) for x in pairs], "score_diff_max": max((x["score_diff"] for x in pairs), default=0.0)}
