"""Ground station: HTTP API + WebSockets for the console and the board, and the static console itself.

    python -m sim.server [--field data/sim_field] [--model data/deploy/p3final_seed0/model.onnx] [--port 8765]

Console:  http://localhost:8765/console/   (tab « Mission · sim »)
Board:    on the phone, http://localhost:8765/board/ after `adb reverse tcp:8765 tcp:8765` (a secure origin, so the
          browser allows multi-threaded WebAssembly), or http://<station IP>:8765/board/ on the same Wi-Fi.
"""
import argparse, asyncio, json, logging, os, socket, time
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from .board import Board, BoardError, ReferenceBoard, RemoteBoard, compare_results, sha256
from .config import TILE, MissionParams, describe
from .mission import FieldData, Mission
from .plan import make_plan

ROOT = Path(__file__).resolve().parents[1]
log = logging.getLogger("coasteye.station")


class PagesStatic(StaticFiles):
    """Static site that also serves Next.js exports without trailing slashes: /console and /console/ -> console.html."""

    async def get_response(self, path: str, scope):
        alt = path.strip("/")
        if alt and alt != "." and not Path(alt).suffix:
            full, st = self.lookup_path(alt + ".html")
            if st is not None:                              # a page of the export: serve it directly
                return await super().get_response(alt + ".html", scope)
        return await super().get_response(path, scope)


class Station:
    def __init__(self, field_dir: Path, model: Path, runs: Path, site: Path | None):
        self.fd = FieldData.load(field_dir)
        self._hd: dict[tuple[int, int], bytes] = {}
        self.model = model
        self.model_sha = sha256(model)
        self.model_info = json.loads((model.parent / "export_info.json").read_text()) if (model.parent / "export_info.json").exists() else {}
        self.runs = runs; runs.mkdir(parents=True, exist_ok=True)
        self.site = site
        self.boards: dict[str, RemoteBoard] = {}
        self.reference: ReferenceBoard | None = None
        self.selected: str | None = None              # board id, "reference", or None = newest remote board
        self.ui: set[asyncio.Queue] = set()
        self.mission: Mission | None = None
        self.task: asyncio.Task | None = None
        self.last_preflight: dict | None = None

    # ------------------------------------------------------------------ boards
    def board(self) -> Board | None:
        if self.selected == "reference":
            return self.reference
        if self.selected and self.selected in self.boards and self.boards[self.selected].alive:
            return self.boards[self.selected]
        alive = [b for b in self.boards.values() if b.alive]
        return max(alive, key=lambda b: b.connected_at) if alive else None

    def boards_info(self) -> dict:
        cur = self.board()
        lst = [b.info() for b in self.boards.values()]
        if self.reference:
            lst.append(self.reference.info())
        return {"boards": lst, "active": cur.id if cur else None, "selected": self.selected}

    # ------------------------------------------------------------------ UI fan-out
    def broadcast(self, msg: dict):
        for q in list(self.ui):
            if q.qsize() > 400 and msg.get("type") in ("telemetry", "mosaic"):
                continue                               # slow client: skip the high-rate messages, keep the rest
            try:
                q.put_nowait(msg)
            except asyncio.QueueFull:
                pass

    HD_TILE = 2240                                            # full-resolution texture tiles for the 3D view

    def hd_grid(self) -> dict:
        h, w = self.fd.img.shape[:2]
        return {"tile_px": self.HD_TILE, "cols": -(-w // self.HD_TILE), "rows": -(-h // self.HD_TILE)}

    def hd_tile(self, row: int, col: int) -> bytes | None:
        """Full-resolution JPEG of one block of the field (encoded once, then kept in memory)."""
        g = self.hd_grid()
        if not (0 <= row < g["rows"] and 0 <= col < g["cols"]):
            return None
        key = (row, col)
        if key not in self._hd:
            t = self.HD_TILE
            ok, buf = cv2.imencode(".jpg", self.fd.img[row * t:(row + 1) * t, col * t:(col + 1) * t], [cv2.IMWRITE_JPEG_QUALITY, 90])
            self._hd[key] = buf.tobytes() if ok else b""
        return self._hd[key] or None

    def config(self, request: Request) -> dict:
        m = self.fd.meta
        return {**describe(), "field": {k: m[k] for k in ("width_px", "height_px", "gsd_m", "width_m", "height_m", "cols", "rows",
                                                           "site", "names", "counts", "texture", "source")},
                "hd": self.hd_grid(),
                "gt": [{"id": o["id"], "cls": o["cls"], "poly": o["poly"], "cx": o["cx"], "cy": o["cy"]} for o in m["objects"]],
                "model": {"file": self.model.name, "sha256": self.model_sha, "size_mb": round(self.model.stat().st_size / 2**20, 2),
                          **{k: self.model_info.get(k) for k in ("params_M", "GFLOPs_640", "imgsz")}},
                "station": {"host": socket.gethostname(), "lan": lan_ips(), "port": request.url.port}}


def lan_ips() -> list[str]:
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("10.255.255.255", 1)); ips.add(s.getsockname()[0]); s.close()
    except OSError:
        pass
    return sorted(ips)


PHONE_PORT = 8080


def _private(host: str) -> bool:
    import ipaddress
    if host == "localhost" or host.endswith(".local"):
        return True
    try:
        ip = ipaddress.IPv4Address(host)
    except ValueError:
        return False
    return ip.is_private and not ip.is_link_local


def _phone_base(u: str | None) -> str | None:
    from urllib.parse import urlsplit
    if not u:
        return None
    p = urlsplit(u if "://" in u else f"http://{u}")
    if p.scheme != "http" or not p.hostname or not _private(p.hostname):
        return None
    return f"http://{p.hostname}:{p.port or PHONE_PORT}"


def _phone_candidates() -> list[str]:
    """Every host of this computer's IPv4 networks no larger than /24 (Docker bridges and big LANs are skipped)."""
    import ipaddress, psutil
    out = []
    for addrs in psutil.net_if_addrs().values():
        for a in addrs:
            if a.family != socket.AF_INET or not a.netmask or a.address.startswith("127."):
                continue
            net = ipaddress.IPv4Network(f"{a.address}/{a.netmask}", strict=False)
            if net.prefixlen >= 24 and net.is_private:
                out += [str(h) for h in net.hosts() if str(h) != a.address]
    return out


async def _phone_probe(c, host: str) -> dict | None:
    try:
        r = await c.get(f"http://{host}:{PHONE_PORT}/stats")
        s = r.json()
        return {"url": f"http://{host}:{PHONE_PORT}", "model": str(s.get("model"))} if "counts" in s and "model" in s else None
    except Exception:
        return None


def bench_tiles(fd: FieldData, n: int, seed: int = 7) -> list[bytes]:
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        x = int(rng.integers(0, fd.meta["width_px"] - TILE)); y = int(rng.integers(0, fd.meta["height_px"] - TILE))
        ok, buf = cv2.imencode(".jpg", fd.img[y:y + TILE, x:x + TILE], [cv2.IMWRITE_JPEG_QUALITY, 90])
        out.append(buf.tobytes())
    return out


def create_app(st: Station) -> FastAPI:
    app = FastAPI(title="CoastEye ground station", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
                       allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Model-SHA256"])

    @app.middleware("http")
    async def isolation(request: Request, call_next):
        # cross-origin isolation: lets the board page use multi-threaded WebAssembly (SharedArrayBuffer)
        resp = await call_next(request)
        resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        resp.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        resp.headers["Cross-Origin-Resource-Policy"] = "cross-origin"
        if request.url.path.startswith("/api/"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    # ------------------------------------------------------------------ static data
    @app.get("/api/config")
    async def config(request: Request):
        return st.config(request)

    @app.get("/api/field/texture.jpg")
    async def texture():
        return FileResponse(st.fd.dir / st.fd.meta["texture"]["file"], media_type="image/jpeg",
                            headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/api/field/hd/{row}/{col}.jpg")
    async def hd_tile(row: int, col: int):
        data = await asyncio.get_running_loop().run_in_executor(None, st.hd_tile, row, col)
        if data is None:
            raise HTTPException(404, "no such texture tile")
        return Response(data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/api/model.onnx")
    async def model():
        return FileResponse(st.model, media_type="application/octet-stream",
                            headers={"X-Model-SHA256": st.model_sha, "Cache-Control": "public, max-age=3600"})

    @app.get("/api/health")
    async def health():
        m = st.mission
        return {"ok": True, "mission": m.status if m else None, **st.boards_info()}

    # ------------------------------------------------------------------ planning
    @app.post("/api/plan")
    async def plan(params: dict):
        p = params_from(params)
        m = st.fd.meta
        from .config import Camera
        n = len(Camera().tiles())
        pl = make_plan(m["width_m"], m["height_m"], p)
        d = pl.to_dict(min(n, p.max_tiles) if p.max_tiles else n)
        b = st.board()
        if b and b.stats().get("lat_p50_ms"):
            cap_s = b.stats()["lat_p50_ms"] / 1000 * d["tiles_per_capture"]
            d["board_capture_s"] = round(cap_s, 2)
            d["board_max_speed_ms"] = round(pl.max_speed_for(cap_s * p.time_scale), 2)
        return {"params": asdict(p), "plan": d}

    @app.post("/api/preflight")
    async def preflight(body: dict | None = None):
        """Benchmark the active board on real field tiles: warm-up + n timed tiles."""
        b = st.board()
        if b is None:
            raise HTTPException(409, "no board connected")
        n = int((body or {}).get("n", 8))
        tiles = bench_tiles(st.fd, n + 2)
        lat, rtt, err = [], [], None
        for i, t in enumerate(tiles):
            t0 = time.perf_counter()
            try:
                r = await b.infer(t, 0.25, timeout=60)
            except BoardError as e:
                err = str(e); break
            if i >= 2:
                lat.append(r.get("ms", {}).get("total")); rtt.append((time.perf_counter() - t0) * 1e3)
        lat = [v for v in lat if v is not None]
        res = {"board": b.info(), "tiles": len(lat), "error": err,
               "lat_p50_ms": round(float(np.median(lat)), 1) if lat else None,
               "lat_p95_ms": round(float(np.percentile(lat, 95)), 1) if lat else None,
               "rtt_p50_ms": round(float(np.median(rtt)), 1) if rtt else None}
        st.last_preflight = res
        st.broadcast({"type": "preflight", **res})
        return res

    @app.post("/api/parity")
    async def parity(body: dict | None = None):
        """Same tiles on the board and on the station's reference model: are the outputs the same?"""
        b = st.board()
        if b is None or b.kind == "reference":
            raise HTTPException(409, "connect a board first (the reference cannot be compared with itself)")
        if st.reference is None:
            st.reference = await asyncio.get_running_loop().run_in_executor(None, ReferenceBoard, st.model)
        n = int((body or {}).get("n", 12))
        per = []
        for t in bench_tiles(st.fd, n, seed=11):
            ra = await st.reference.infer(t, 0.25)
            rb = await b.infer(t, 0.25, timeout=60)
            per.append(compare_results(ra, rb))
        ious = [v for p in per for v in p["mask_iou"]]
        res = {"board": b.info(), "tiles": n, "reference_dets": sum(p["a"] for p in per), "board_dets": sum(p["b"] for p in per),
               "matched": sum(p["matched"] for p in per),
               "mask_iou_mean": round(float(np.mean(ious)), 4) if ious else None,
               "mask_iou_min": round(float(np.min(ious)), 4) if ious else None,
               "score_diff_max": round(max(p["score_diff_max"] for p in per), 4)}
        res["pass"] = bool(res["matched"] == res["reference_dets"] == res["board_dets"] and (res["mask_iou_min"] or 1) >= 0.9)
        st.broadcast({"type": "parity", **{k: v for k, v in res.items() if k != "board"}})
        return res

    # ------------------------------------------------------------------ mission
    @app.post("/api/mission")
    async def start(params: dict):
        if st.task and not st.task.done():
            raise HTTPException(409, "a mission is already running")
        p = params_from(params)
        pf = st.last_preflight if st.last_preflight and st.board() and st.last_preflight["board"]["id"] == st.board().id else None
        st.mission = Mission(st.fd, p, st.board, st.broadcast, st.runs, preflight=pf)
        st.task = asyncio.create_task(run_mission(st.mission))
        return st.mission.snapshot()

    @app.post("/api/mission/abort")
    async def abort():
        if not st.mission or not st.task or st.task.done():
            raise HTTPException(409, "no mission running")
        st.mission.abort()
        return {"ok": True}

    @app.get("/api/mission")
    async def mission_state():
        return st.mission.snapshot() if st.mission else {"status": "idle"}

    @app.get("/api/mission/mosaic.jpg")
    async def mosaic():
        if not st.mission or not st.mission.mosaic_jpeg:
            raise HTTPException(404, "no mosaic yet")
        return Response(st.mission.mosaic_jpeg, media_type="image/jpeg")

    # ------------------------------------------------------------------ boards
    @app.get("/api/boards")
    async def boards():
        return st.boards_info()

    @app.post("/api/boards/select")
    async def select(body: dict):
        sel = body.get("id")
        if sel == "reference" and st.reference is None:
            st.reference = await asyncio.get_running_loop().run_in_executor(None, ReferenceBoard, st.model)
        if sel not in (None, "reference") and sel not in st.boards:
            raise HTTPException(404, "unknown board")
        st.selected = sel
        st.broadcast({"type": "boards", **st.boards_info()})
        return st.boards_info()

    # ------------------------------------------------------------------ past runs
    @app.get("/api/runs")
    async def runs():
        out = []
        for d in sorted(st.runs.iterdir(), reverse=True):
            f = d / "summary.json"
            if f.exists():
                s = json.loads(f.read_text())
                out.append({"id": s["id"], "status": s["status"], "score": {k: s["score"].get(k) for k in ("precision", "recall", "f1")},
                            "board": (s["board"]["used"][0]["device"].get("name") if s["board"]["used"] else None),
                            "reference_only": s["board"].get("reference_only"), "params": s["params"]})
        return out[:50]

    @app.get("/api/runs/{run_id}/{name:path}")
    async def run_file(run_id: str, name: str):
        base = st.runs.resolve()
        f = (base / run_id / name).resolve()
        if base not in f.parents or not f.is_file():
            raise HTTPException(404, "not found")
        return FileResponse(f)

    # ------------------------------------------------------------------ websockets
    @app.websocket("/ws/ui")
    async def ws_ui(ws: WebSocket):
        await ws.accept()
        q: asyncio.Queue = asyncio.Queue(maxsize=2000)
        st.ui.add(q)
        try:
            await ws.send_json({"type": "hello", "boards": st.boards_info(),
                                "mission": st.mission.snapshot() if st.mission else None, "preflight": st.last_preflight})
            sender = asyncio.create_task(_pump(ws, q))
            while True:
                await ws.receive_text()                # the console only listens; keeps the socket alive
        except WebSocketDisconnect:
            pass
        finally:
            st.ui.discard(q)
            if "sender" in locals():
                sender.cancel()

    @app.websocket("/ws/board")
    async def ws_board(ws: WebSocket):
        await ws.accept()
        board = None
        try:
            hello = json.loads(await asyncio.wait_for(ws.receive_text(), 15))
            if hello.get("type") != "hello":
                await ws.close(code=4000); return
            board = RemoteBoard(ws, hello, st.model_sha)
            st.boards[board.id] = board
            await ws.send_json({"type": "welcome", "id": board.id, "model_sha256": st.model_sha, "model_ok": board.model_ok})
            log.info("board connected: %s (%s) from %s", hello.get("device", {}).get("name"), hello.get("backend"), board.ip)
            st.broadcast({"type": "boards", **st.boards_info()})
            pinger = asyncio.create_task(_ping(ws))
            while True:
                msg = await ws.receive()
                if msg["type"] == "websocket.disconnect":
                    log.info("board %s closed the link (code %s)", board.id, msg.get("code"))
                    break
                if msg.get("text"):
                    board.on_message(json.loads(msg["text"]))
                    if json.loads(msg["text"]).get("type") == "stats":
                        st.broadcast({"type": "boards", **st.boards_info()})
        except (WebSocketDisconnect, asyncio.TimeoutError, json.JSONDecodeError):
            pass
        finally:
            if "pinger" in locals():
                pinger.cancel()
            if board:
                board.close()
                st.boards.pop(board.id, None)
                log.info("board disconnected: %s from %s after %.0f s", board.id, board.ip, time.time() - board.connected_at)
                st.broadcast({"type": "boards", **st.boards_info()})

    # ------------------------------------------------------------------ bridge to the CoastEye phone app (phone/app, port 8080)
    # Same API as web/src/app/api/phone/route.server.ts: the app sends no CORS/CORP headers, and this site is
    # cross-origin isolated, so the console reads the phone's /stats and /frame.jpg through here.
    @app.get("/api/phone")
    async def phone(op: str, u: str | None = None):
        import httpx
        if op == "discover":
            hosts = _phone_candidates()
            async with httpx.AsyncClient(timeout=0.9) as c:
                found = [f for f in await asyncio.gather(*(_phone_probe(c, h) for h in hosts)) if f]
            return {"found": found}
        base = _phone_base(u)
        if base is None:
            return JSONResponse({"error": "give u=http://<phone private IP>:8080"}, status_code=400)
        try:
            async with httpx.AsyncClient(timeout=3.0) as c:
                if op == "stats":
                    r = await c.get(f"{base}/stats")
                    return Response(r.content, status_code=r.status_code, media_type="application/json")
                if op == "frame":
                    r = await c.get(f"{base}/frame.jpg", params={"t": time.time()})
                    return Response(r.content, status_code=r.status_code, media_type="image/jpeg")
        except httpx.HTTPError:
            return JSONResponse({"error": "phone unreachable"}, status_code=504)
        return JSONResponse({"error": "op must be stats, frame or discover"}, status_code=400)

    # ------------------------------------------------------------------ the console (static export of web/)
    if st.site and st.site.is_dir():
        app.mount("/", PagesStatic(directory=st.site, html=True), name="site")
    else:
        @app.get("/")
        async def no_site():
            return PlainTextResponse("CoastEye ground station API. Build the console: cd web && npm run build:static")
    return app


async def _pump(ws: WebSocket, q: asyncio.Queue):
    while True:
        msg = await q.get()
        await ws.send_text(json.dumps(msg, separators=(",", ":")))


async def _ping(ws: WebSocket):
    while True:
        await asyncio.sleep(5)
        await ws.send_json({"type": "ping", "t": time.time()})


async def run_mission(m: Mission):
    try:
        await m.run()
    except Exception:
        log.exception("mission %s failed", m.id)


def params_from(d: dict) -> MissionParams:
    fields = MissionParams.__dataclass_fields__
    kw = {}
    for k, v in (d or {}).items():
        if k in fields:
            typ = type(getattr(MissionParams(), k))
            try:
                kw[k] = typ(v) if typ is not bool else (v in (True, "true", "1", 1))
            except (TypeError, ValueError):
                raise HTTPException(422, f"bad value for {k}: {v!r}")
    return MissionParams(**kw).clamp()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--field", type=Path, default=ROOT / "data" / "sim_field")
    ap.add_argument("--model", type=Path, default=ROOT / "data" / "deploy" / "p3final_seed0" / "model.onnx")
    ap.add_argument("--runs", type=Path, default=ROOT / "sim" / "runs")
    ap.add_argument("--site", type=Path, default=ROOT / "web" / "out")
    ap.add_argument("--host", default="0.0.0.0"); ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for p, what in [(a.field / "field.json", "field (python -m sim.field data/litter_p1 data/sim_field)"), (a.model, "model (p5/export.py)")]:
        if not p.exists():
            raise SystemExit(f"missing {what}: {p}")
    import uvicorn
    st = Station(a.field, a.model, a.runs, a.site)
    print(f"CoastEye ground station: console http://localhost:{a.port}/console/ (tab Mission · sim)  board http://localhost:{a.port}/board/"
          f"  (LAN: {', '.join(f'http://{ip}:{a.port}/board/' for ip in lan_ips()) or 'none'})")
    uvicorn.run(create_app(st), host=a.host, port=a.port, log_level="warning", ws_max_size=16 * 2**20)


if __name__ == "__main__":
    main()
