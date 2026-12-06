"""One mission: fly the plan, capture by distance, run every tile on the board, build and score the litter map.

Two loops share the onboard buffer:
- flight: advances the drone in simulated time, paced to the wall clock (time_scale), renders each capture;
- processing: sends the oldest buffered capture's tiles to the board (2 in flight, so the link overlaps the compute),
  geo-references the masks and merges them into the map.
Board policy when it cannot keep up: "drop" flies at the planned speed and drops the oldest buffered capture;
"adaptive" slows the drone to what the board sustains and holds in the air while the buffer is full.
After landing the board finishes the buffered captures (post-flight processing, reported separately).
"""
import asyncio, base64, json, threading, time, uuid
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from . import camera as camlib
from .board import Board, BoardError
from .config import NAMES, Camera, Drone, MissionParams
from .flight import Flight, Trigger
from .geo import MapBuilder
from .plan import make_plan
from .register import Registrar
from .score import Coverage, score

POST_FLIGHT_LIMIT_S = 180.0          # wall seconds the board gets after landing to finish the buffer
INFLIGHT = 2                         # tiles in flight to the board


@dataclass
class FieldData:
    dir: Path
    meta: dict
    img: np.ndarray

    @classmethod
    def load(cls, d: Path) -> "FieldData":
        meta = json.loads((d / "field.json").read_text())
        img = cv2.imread(str(d / "field.jpg"), cv2.IMREAD_COLOR)
        assert img is not None and img.shape[:2] == (meta["height_px"], meta["width_px"]), "field.jpg does not match field.json"
        return cls(d, meta, img)


@dataclass
class Capture:
    seq: int
    line: int
    index: int
    t: float
    true_pose: dict
    est_pose: dict
    reg_pose: dict                   # estimated pose corrected by co-registration (used for mapping)
    reg: dict = field(default_factory=dict)
    tiles: list = field(default_factory=list, repr=False)
    thumb: bytes = field(default=b"", repr=False)
    status: str = "rendering"        # rendering, queued, processing, done, partial, dropped
    tiles_done: int = 0
    tiles_failed: int = 0
    n_dets: int = 0
    t_queued: float | None = None    # wall clock
    t_start: float | None = None
    t_end: float | None = None
    post_flight: bool = False
    tile_ms: list = field(default_factory=list)

    def public(self, gsd: float, cam: Camera) -> dict:
        q = camlib.footprint(self.true_pose, cam) * gsd
        qe = camlib.footprint(self.reg_pose, cam) * gsd
        return {"seq": self.seq, "line": self.line, "index": self.index, "t": round(self.t, 2), "status": self.status,
                "true_pose": {k: round(v, 3) for k, v in self.true_pose.items()},
                "est_pose": {k: round(v, 3) for k, v in self.est_pose.items()},
                "reg_pose": {k: round(v, 3) for k, v in self.reg_pose.items()}, "registration": self.reg,
                "footprint_m": np.round(q, 3).tolist(), "footprint_est_m": np.round(qe, 3).tolist(),
                "tiles": len(self.tiles) if self.tiles else None, "tiles_done": self.tiles_done,
                "tiles_failed": self.tiles_failed, "n_dets": self.n_dets, "post_flight": self.post_flight,
                "wait_s": round(self.t_start - self.t_queued, 3) if self.t_start and self.t_queued else None,
                "proc_s": round(self.t_end - self.t_start, 3) if self.t_end and self.t_start else None}


class Mission:
    def __init__(self, fd: FieldData, params: MissionParams, get_board: Callable[[], Board | None],
                 emit: Callable[[dict], None], runs_dir: Path, preflight: dict | None = None):
        self.id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
        self.fd, self.p = fd, params.clamp()
        self.cam, self.drone = Camera(), Drone()
        self.get_board, self._emit = get_board, emit
        self.dir = runs_dir / self.id
        m = fd.meta
        self.gsd = m["gsd_m"]
        self.plan = make_plan(m["width_m"], m["height_m"], self.p, self.cam, self.drone)
        self.flight = Flight(self.plan, self.p, self.drone)
        sig = self.p.sensors().gnss_sigma_m
        self.map = MapBuilder(self.cam, m["width_px"], m["height_px"], self.gsd,
                              shift_tol_m=min(max(3 * 1.414 * sig, 0.15), 1.0))
        self.cover = Coverage(m["width_px"], m["height_px"])
        self.reg = Registrar(m["width_px"], m["height_px"], self.cam, self.gsd)
        self.reg_lock = threading.Lock()
        self.rng = np.random.default_rng(self.p.seed + 1)
        self.captures: list[Capture] = []
        self.queue: deque[Capture] = deque()
        self.queue_event = asyncio.Event()
        self.rendering = 0
        self.status = "ready"
        self.error: str | None = None
        self.aborted = False
        self.cap_time_ema: float | None = None           # wall seconds per capture on the board
        self.preflight = preflight or {}
        if self.preflight.get("lat_p50_ms"):
            self.cap_time_ema = self.preflight["lat_p50_ms"] / 1000 * self.n_tiles   # board time for one capture
        self.t_wall0: float | None = None
        self.t_landed_wall: float | None = None
        self.telemetry_log: list[dict] = []
        self.events: list[dict] = []
        self.summary: dict | None = None
        self.board_seen: dict[str, dict] = {}
        self.board_offline_s = 0.0
        self.mosaic_jpeg = b""

    # ------------------------------------------------------------------ helpers
    @property
    def n_tiles(self) -> int:
        n = len(self.cam.tiles())
        return min(n, self.p.max_tiles) if self.p.max_tiles else n

    def emit(self, msg: dict):
        msg.setdefault("mission", self.id)
        if msg["type"] not in ("telemetry", "tile", "mosaic"):
            self.events.append({"wall": round(time.time(), 3), **{k: v for k, v in msg.items() if k != "thumb"}})
        self._emit(msg)

    def plan_dict(self) -> dict:
        return self.plan.to_dict(self.n_tiles)

    def snapshot(self) -> dict:
        b = self.get_board()
        return {"id": self.id, "status": self.status, "error": self.error, "params": asdict(self.p),
                "plan": self.plan_dict(), "telemetry": self.flight.telemetry(),
                "captures": [c.public(self.gsd, self.cam) for c in self.captures],
                "items": [self.map.item_dict(it, self.fd.meta["site"]) for it in self.map.items],
                "board": b.info() if b else None, "queue": len(self.queue), "summary": self.summary}

    def abort(self):
        self.aborted = True
        self.queue_event.set()

    # ------------------------------------------------------------------ run
    async def run(self):
        self.status = "flying"; self.t_wall0 = time.perf_counter()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.emit({"type": "mission", "status": self.status, "plan": self.plan_dict(), "params": asdict(self.p)})
        try:
            proc = asyncio.create_task(self._process_loop())
            await self._flight_loop()
            self.t_landed_wall = time.perf_counter()
            if not self.aborted:
                self.status = "processing"
                self.emit({"type": "mission", "status": self.status, "queue": len(self.queue)})
            self.queue_event.set()
            await proc
            self.status = "aborted" if self.aborted else "done"
        except Exception as e:                      # keep the station alive; report the failure
            self.status, self.error = "error", f"{type(e).__name__}: {e}"
            raise
        finally:
            self.summary = self._finalize()
            self.emit({"type": "mission", "status": self.status, "error": self.error, "summary": self.summary})

    async def _flight_loop(self):
        dt, last_emit, step = 0.05, 0.0, 0
        loop = asyncio.get_running_loop()
        while not self.flight.s.done and not self.aborted:
            self._apply_policy()
            for tr in self.flight.step(dt):
                self.rendering += 1
                loop.create_task(self._capture(tr))
            step += 1
            now = time.perf_counter()
            if now - last_emit >= 0.1:
                last_emit = now
                tel = self.flight.telemetry(); tel["queue"] = len(self.queue); tel["rendering"] = self.rendering
                b = self.get_board(); tel["board"] = bool(b and b.alive)
                self.emit({"type": "telemetry", **tel})
                if step % 10 == 0:
                    self.telemetry_log.append(tel)
                if not tel["board"]:
                    self.board_offline_s += 0.1
            target = self.t_wall0 + self.flight.s.t / self.p.time_scale
            await asyncio.sleep(max(0.0, target - time.perf_counter()))
        while self.rendering and not self.aborted:
            await asyncio.sleep(0.05)
        self.emit({"type": "telemetry", **self.flight.telemetry(), "queue": len(self.queue)})

    def _apply_policy(self):
        f = self.flight
        if self.p.policy != "adaptive":
            f.speed_cap = self.p.speed_ms; f.s.hold = False
            return
        if self.cap_time_ema:
            v = self.plan.max_speed_for(self.cap_time_ema * self.p.time_scale * 1.15)
            f.speed_cap = float(min(self.p.speed_ms, max(v, 0.5)))
        busy = len(self.queue) + self.rendering
        f.s.hold = busy >= self.p.queue_captures

    async def _capture(self, tr: Trigger):
        try:
            loop = asyncio.get_running_loop()
            frame_tiles, thumb, reg_pose, reg = await loop.run_in_executor(None, self._render, tr)
            cap = Capture(tr.seq, tr.line, tr.index, tr.t, tr.true_pose, tr.est_pose, reg_pose, reg, frame_tiles, thumb)
            self.captures.append(cap); self.captures.sort(key=lambda c: c.seq)
            self.cover.add(camlib.footprint(tr.true_pose, self.cam), processed=False)
            if self.p.policy == "drop" and len(self.queue) >= self.p.queue_captures:
                old = self.queue.popleft(); old.status = "dropped"; old.tiles = []
                self.emit({"type": "capture_status", "seq": old.seq, "status": "dropped"})
            cap.status = "queued"; cap.t_queued = time.perf_counter()
            self.queue.append(cap); self.queue_event.set()
            self.emit({"type": "capture", **cap.public(self.gsd, self.cam), "thumb": base64.b64encode(thumb).decode()})
            self.emit({"type": "mosaic", "seq": cap.seq, "jpeg": base64.b64encode(self.mosaic_jpeg).decode()})
        finally:
            self.rendering -= 1

    def _render(self, tr: Trigger):
        frame = camlib.capture(self.fd.img, tr.true_pose, self.cam, self.rng, self.p.camera_realism, self.gsd)
        thumb = camlib.thumbnail(frame)
        (self.dir / "thumbs").mkdir(parents=True, exist_ok=True)
        (self.dir / "thumbs" / f"{tr.seq:04d}.jpg").write_bytes(thumb)
        with self.reg_lock:
            reg_pose, reg = self.reg.register(frame, tr.est_pose)
            self.mosaic_jpeg = self.reg.preview()
        return camlib.tiles(frame, self.cam, limit=self.p.max_tiles), thumb, reg_pose, reg

    async def _process_loop(self):
        while True:
            if self.aborted:
                return
            if self.t_landed_wall and time.perf_counter() - self.t_landed_wall > POST_FLIGHT_LIMIT_S:
                for c in self.queue:
                    c.status = "dropped"; c.tiles = []
                    self.emit({"type": "capture_status", "seq": c.seq, "status": "dropped", "reason": "post-flight limit"})
                self.queue.clear()
                return
            if not self.queue:
                if self.flight.s.done and not self.rendering:
                    return
                self.queue_event.clear()
                try:
                    await asyncio.wait_for(self.queue_event.wait(), 0.25)
                except asyncio.TimeoutError:
                    pass
                continue
            board = self.get_board()
            if board is None or not board.alive:
                await asyncio.sleep(0.25)
                continue
            cap = self.queue.popleft()
            await self._process_capture(cap, board)

    async def _process_capture(self, cap: Capture, board: Board):
        cap.status = "processing"; cap.t_start = time.perf_counter(); cap.post_flight = self.flight.s.done
        self.board_seen[board.id] = board.info()
        self.emit({"type": "capture_status", "seq": cap.seq, "status": "processing", "post_flight": cap.post_flight,
                   "board": board.id})
        sem = asyncio.Semaphore(INFLIGHT)
        failed = []

        async def one(tile):
            async with sem:
                if self.aborted:
                    return
                try:
                    res = await board.infer(tile["jpeg"], self.p.conf)
                except BoardError as e:
                    failed.append(tile); self.emit({"type": "board_error", "seq": cap.seq, "tile": tile["i"], "message": str(e)})
                    return
                dets = self.map.tile_detections(res, cap.seq, tile, cap.reg_pose)
                items = self.map.add(dets)
                cap.tiles_done += 1; cap.n_dets += len(dets); cap.tile_ms.append(res.get("ms", {}))
                self.cover.add(self._tile_quad(cap, tile), processed=True)
                self.emit({"type": "tile", "seq": cap.seq, "tile": tile["i"], "u": tile["u"], "v": tile["v"],
                           "ms": res.get("ms", {}), "dets": [{"c": d["c"], "s": d["s"], "b": d["b"]} for d in res.get("dets", [])],
                           "polys": [{"c": d.cls, "s": round(d.score, 3), "p": np.round(d.poly * self.gsd, 3).tolist()} for d in dets]})
                if items:
                    site = self.fd.meta["site"]
                    self.emit({"type": "items", "items": [self.map.item_dict(it, site) for it in items], "total": len(self.map.items)})

        await asyncio.gather(*(one(t) for t in cap.tiles))
        cap.t_end = time.perf_counter()
        if failed and not self.aborted:
            # the board dropped out mid-capture: put the missing tiles back at the front of the buffer
            cap.tiles = failed; cap.tiles_failed = len(failed); cap.status = "queued"
            self.queue.appendleft(cap)
            self.emit({"type": "capture_status", "seq": cap.seq, "status": "queued", "retry_tiles": len(failed)})
            await asyncio.sleep(0.5)
            return
        cap.status = "done"; cap.tiles_failed = 0
        took = cap.t_end - cap.t_start
        self.cap_time_ema = took if self.cap_time_ema is None else 0.7 * self.cap_time_ema + 0.3 * took
        cap.tiles = []
        self.emit({"type": "capture_status", "seq": cap.seq, "status": "done", "proc_s": round(took, 3),
                   "n_dets": cap.n_dets, "board": board.info()})

    def _tile_quad(self, cap: Capture, tile: dict) -> np.ndarray:
        M = camlib.cam_to_field(cap.true_pose, self.cam, self.gsd)
        u, v, s = tile["u"], tile["v"], 640
        pts = np.array([[u, v, 1], [u + s, v, 1], [u + s, v + s, 1], [u, v + s, 1]], float)
        return pts @ M.T

    # ------------------------------------------------------------------ results
    def _finalize(self) -> dict:
        site = self.fd.meta["site"]
        items = [self.map.item_dict(it, site) for it in self.map.items]
        sc = score(items, self.fd.meta["objects"], self.cover, self.gsd, self.p.sensors().gnss_sigma_m)
        caps = self.captures
        by = lambda s: sum(c.status == s for c in caps)
        tile_ms = [m.get("total") for c in caps for m in c.tile_ms if m.get("total") is not None]
        infer_ms = [m.get("infer") for c in caps for m in c.tile_ms if m.get("infer") is not None]
        proc = [c.t_end - c.t_start for c in caps if c.status == "done" and c.t_end and c.t_start]
        tel = self.telemetry_log
        pct = lambda v, q: round(float(np.percentile(v, q)), 2) if v else None
        b = self.get_board()
        flight_t = self.flight.s.t
        summary = {
            "id": self.id, "status": self.status, "error": self.error, "params": asdict(self.p),
            "plan": {k: v for k, v in self.plan_dict().items() if k not in ("waypoints", "lines")},
            "flight": {"duration_s": round(flight_t, 1), "distance_m": round(self.flight.dist_m, 1),
                       "battery_used_pct": round(100 - self.flight.battery_pct, 2), "rth": self.flight.s.rth,
                       "max_cross_track_m": max((t["cross_track_m"] for t in tel), default=None),
                       "mean_gnss_err_m": round(float(np.mean([t["gnss_err_m"] for t in tel])), 3) if tel else None,
                       "board_offline_s": round(self.board_offline_s, 1),
                       "wall_s": round((self.t_landed_wall or time.perf_counter()) - (self.t_wall0 or time.perf_counter()), 1)},
            "captures": {"total": len(caps), "done": by("done"), "dropped": by("dropped"),
                         "unfinished": len(caps) - by("done") - by("dropped"),
                         "post_flight": sum(c.post_flight and c.status == "done" for c in caps),
                         "tiles_processed": sum(c.tiles_done for c in caps)},
            "board": {"used": list(self.board_seen.values()), "final": b.info() if b else None,
                      "tile_total_ms": {"p50": pct(tile_ms, 50), "p95": pct(tile_ms, 95)},
                      "tile_infer_ms": {"p50": pct(infer_ms, 50), "p95": pct(infer_ms, 95)},
                      "capture_s": {"p50": pct(proc, 50), "p95": pct(proc, 95)},
                      "sustainable_speed_ms": round(self.plan.max_speed_for(float(np.median(proc))), 2) if proc else None,   # real time
                      "reference_only": bool(self.board_seen) and all(v.get("is_reference") for v in self.board_seen.values())},
            "coverage": self.cover.share(),
            "registration": {"applied": sum(1 for c in caps if c.reg.get("applied")), "captures": len(caps),
                             "mean_shift_m": round(float(np.mean([np.hypot(c.reg["dx_m"], c.reg["dy_m"]) for c in caps if c.reg.get("applied")])), 3)
                             if any(c.reg.get("applied") for c in caps) else None},
            "map": {"items": len(items), "detections": self.map.n_det,
                    "by_class": {n: sum(i["cls"] == c for i in items) for c, n in enumerate(NAMES)}},
            "score": sc,
        }
        try:
            self._write(summary, items)
        except OSError as e:
            summary["write_error"] = str(e)
        return summary

    def _write(self, summary: dict, items: list[dict]):
        d = self.dir; d.mkdir(parents=True, exist_ok=True)
        site = self.fd.meta["site"]
        (d / "summary.json").write_text(json.dumps(summary, indent=1))
        (d / "items.json").write_text(json.dumps(items))
        (d / "items.geojson").write_text(json.dumps(self.map.geojson(site)))
        (d / "items.csv").write_text(self.map.csv(site))
        (d / "captures.json").write_text(json.dumps([c.public(self.gsd, self.cam) for c in self.captures]))
        (d / "telemetry.jsonl").write_text("".join(json.dumps(t) + "\n" for t in self.telemetry_log))
        (d / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in self.events))
        (d / "plan.json").write_text(json.dumps(self.plan_dict()))
        if self.mosaic_jpeg:
            (d / "mosaic.jpg").write_bytes(self.mosaic_jpeg)
