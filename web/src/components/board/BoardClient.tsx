"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { LitterSegWeb, type Ort } from "./litterseg";

// The phone opens this page and becomes the drone's onboard computer: it downloads the station's model, runs every
// tile it receives and answers with masks. Everything runs on the phone; the station only sends tiles and reads answers.

declare global { interface Window { ort?: Ort } }

type Phase = "idle" | "loading" | "ready" | "connected" | "error";

function stationBase(): string {
  const q = new URLSearchParams(window.location.search).get("station");
  if (q) return q.replace(/\/$/, "");
  if (window.location.port === "3000") return `${window.location.protocol}//${window.location.hostname}:8765`;
  return window.location.origin;
}

function loadOrt(): Promise<Ort> {
  if (window.ort) return Promise.resolve(window.ort);
  return new Promise((res, rej) => {
    const s = document.createElement("script");
    s.src = "/ort/ort.all.min.js"; s.async = true;
    s.onload = () => (window.ort ? res(window.ort) : rej(new Error("onnxruntime-web did not load")));
    s.onerror = () => rej(new Error("cannot load /ort/ort.all.min.js"));
    document.head.appendChild(s);
  });
}

async function sha256(buf: ArrayBuffer): Promise<string | null> {
  if (!crypto?.subtle) return null;                         // only in secure contexts (localhost, HTTPS)
  const h = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(h)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function deviceName(): string {
  const ua = navigator.userAgent;
  const m = ua.match(/Android [\d.]+; ([^;)]+?)(?: Build|\))/);
  if (m) return m[1].trim();
  if (/iPhone|iPad/.test(ua)) return "Apple " + (/iPad/.test(ua) ? "iPad" : "iPhone");
  return navigator.platform || "Browser";
}

export default function BoardClient() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [msg, setMsg] = useState("Tap Start to load the model and connect to the ground station.");
  const [backend, setBackend] = useState("");
  const [prefer, setPrefer] = useState<"wasm" | "webgpu">("wasm");
  const [stats, setStats] = useState({ tiles: 0, last: 0, p50: 0, dets: 0, sha: "" as string | null });
  const [log, setLog] = useState<string[]>([]);
  const seg = useRef<LitterSegWeb | null>(null);
  const ws = useRef<WebSocket | null>(null);
  const lat = useRef<number[]>([]);
  const want = useRef(false);
  const wake = useRef<WakeLockSentinel | null>(null);
  const add = useCallback((s: string) => setLog((l) => [`${new Date().toLocaleTimeString()} ${s}`, ...l].slice(0, 60)), []);
  const isolated = typeof window !== "undefined" && window.crossOriginIsolated;
  const cores = typeof navigator !== "undefined" ? navigator.hardwareConcurrency : 0;

  const last = useRef<[string | null, string] | null>(null);
  const connect = useCallback((sha: string | null, be: string) => {
    last.current = [sha, be];
    const base = stationBase().replace(/^http/, "ws");
    const sock = new WebSocket(`${base}/ws/board`);
    sock.binaryType = "arraybuffer";
    ws.current = sock;
    sock.onopen = () => {
      const nav = navigator as Navigator & { deviceMemory?: number };
      sock.send(JSON.stringify({ type: "hello", backend: be, model_sha256: sha,
        device: { name: deviceName(), ua: navigator.userAgent, cores: navigator.hardwareConcurrency, memory_gb: nav.deviceMemory,
          platform: navigator.platform, runtime: "browser page", isolated: window.crossOriginIsolated } }));
      setPhase("connected"); setMsg("Connected. This phone is the drone's onboard computer: keep the screen on."); add("connected to the station");
    };
    sock.onmessage = async (e) => {
      if (typeof e.data === "string") {
        const m = JSON.parse(e.data);
        if (m.type === "ping") sock.send(JSON.stringify({ type: "pong", t: m.t }));
        if (m.type === "welcome" && !m.model_ok) add("WARNING: the station has a different model");
        return;
      }
      const buf = e.data as ArrayBuffer;
      const n = new DataView(buf).getUint32(0);
      const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
      try {
        const r = await seg.current!.run(buf.slice(4 + n), Number(head.conf ?? 0.25));
        sock.send(JSON.stringify({ type: "result", id: head.id, dets: r.dets, ms: r.ms }));
        lat.current = [...lat.current.slice(-199), r.ms.total];
        const s = [...lat.current].sort((a, b) => a - b);
        setStats((o) => ({ ...o, tiles: o.tiles + 1, last: r.ms.total, p50: s[Math.floor(s.length / 2)], dets: o.dets + r.dets.length }));
      } catch (err) {
        sock.send(JSON.stringify({ type: "error", id: head.id, message: String(err) }));
        add(`error: ${String(err)}`);
      }
    };
    sock.onclose = () => {
      ws.current = null;
      if (want.current) { setPhase("ready"); setMsg("Station unreachable, retrying…"); setTimeout(() => want.current && connect(sha, be), 1500); }
    };
  }, [add]);

  const start = async () => {
    try {
      want.current = true;
      setPhase("loading"); setMsg("Loading the runtime…");
      const ort = await loadOrt();
      ort.env.wasm.wasmPaths = "/ort/";
      ort.env.wasm.numThreads = window.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1;
      setMsg("Downloading the model from the station…");
      const r = await fetch(`${stationBase()}/api/model.onnx`, { cache: "no-store" });
      if (!r.ok) throw new Error(`model download failed: ${r.status}`);
      const model = await r.arrayBuffer();
      const sha = await sha256(model);
      const want256 = r.headers.get("X-Model-SHA256");
      if (sha && want256 && sha !== want256) throw new Error("the downloaded model is corrupted (SHA-256 mismatch)");
      setStats((o) => ({ ...o, sha }));
      add(`model ${(model.byteLength / 2 ** 20).toFixed(1)} MB${sha ? `, sha256 ${sha.slice(0, 10)} verified` : " (not verified: not a secure origin)"}`);
      setMsg("Compiling the model on this phone…");
      seg.current = await LitterSegWeb.create(ort, model, prefer);
      setBackend(seg.current.backend); add(`runtime: ${seg.current.backend}`);
      try { wake.current = await navigator.wakeLock?.request("screen"); } catch { /* not allowed: fine */ }
      setPhase("ready"); connect(sha, seg.current.backend);
    } catch (e) {
      setPhase("error"); setMsg(String((e as Error).message ?? e)); add(`error: ${String(e)}`);
    }
  };

  const stop = () => { want.current = false; ws.current?.close(); wake.current?.release().catch(() => undefined); setPhase(seg.current ? "ready" : "idle"); setMsg("Disconnected."); };

  // ?auto=1 (the QR code in the console's Live · board and Mission tabs): start without a tap
  const auto = useRef(false);
  useEffect(() => {
    if (auto.current || !new URLSearchParams(window.location.search).has("auto")) return;
    auto.current = true;
    start();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, on load
  }, []);

  // back on screen (Android froze the tab while another app was in front): reconnect at once and keep the screen on
  useEffect(() => {
    const back = async () => {
      if (document.visibilityState !== "visible" || !want.current || !last.current) return;
      if (!ws.current || ws.current.readyState > WebSocket.OPEN) { add("back on screen: reconnecting"); connect(...last.current); }
      try { wake.current = await navigator.wakeLock?.request("screen"); } catch { /* not allowed: fine */ }
    };
    document.addEventListener("visibilitychange", back);
    return () => document.removeEventListener("visibilitychange", back);
  }, [add, connect]);

  // battery level for the station (when the browser exposes it)
  useEffect(() => {
    const id = setInterval(async () => {
      const nav = navigator as Navigator & { getBattery?: () => Promise<{ level: number; charging: boolean }> };
      if (ws.current?.readyState === WebSocket.OPEN && nav.getBattery) {
        const b = await nav.getBattery();
        ws.current.send(JSON.stringify({ type: "stats", battery: b.level, charging: b.charging }));
      }
    }, 10000);
    return () => clearInterval(id);
  }, []);

  const color = phase === "connected" ? "#3fd08a" : phase === "error" ? "#ff6b6b" : phase === "loading" ? "#ffb02e" : "#9fb8b6";
  return (
    <main className="mx-auto flex min-h-dvh max-w-xl flex-col gap-4 px-5 pb-8 pt-24">
      <div>
        <p className="hud text-shallow">CoastEye · onboard computer</p>
        <h1 className="mt-2 font-serif text-4xl">Board in the loop</h1>
      </div>
      <div className="glass rounded-2xl p-5">
        <div className="flex items-center gap-3">
          <span className={`h-3 w-3 rounded-full ${phase === "connected" ? "animate-pulse" : ""}`} style={{ background: color }} />
          <p className="text-lg">{phase === "connected" ? "Connected to the ground station" : phase === "loading" ? "Preparing…" : phase === "error" ? "Error" : phase === "ready" ? "Ready" : "Not started"}</p>
        </div>
        <p className="mt-2 text-sm text-mist">{msg}</p>
        <div className="mt-4 grid grid-cols-2 gap-2 text-center">
          {[["Tiles", String(stats.tiles)], ["Last tile", stats.last ? `${stats.last.toFixed(0)} ms` : "—"], ["Median", stats.p50 ? `${stats.p50.toFixed(0)} ms` : "—"], ["Detections", String(stats.dets)]].map(([k, v]) => (
            <div key={k} className="rounded-xl border hairline py-3"><p className="hud text-[9px] text-mist">{k}</p><p className="font-mono text-2xl">{v}</p></div>
          ))}
        </div>
        <div className="mt-4 flex gap-2">
          {phase === "connected" || (phase === "ready" && want.current) ? (
            <button onClick={stop} className="flex-1 rounded-full border hairline px-4 py-3 text-sm">Disconnect</button>
          ) : (
            <button onClick={start} disabled={phase === "loading"} className="flex-1 rounded-full bg-leaf px-4 py-3 text-sm font-medium text-abyss disabled:opacity-50">
              {phase === "loading" ? "Loading…" : "Start"}
            </button>
          )}
        </div>
        <div className="mt-3 flex items-center gap-2 text-xs text-mist">
          Runtime:
          {(["wasm", "webgpu"] as const).map((p) => (
            <button key={p} disabled={phase !== "idle" && phase !== "error"} onClick={() => setPrefer(p)}
              className={`rounded-full px-2.5 py-1 ${prefer === p ? "bg-foam text-abyss" : "border hairline"}`}>{p === "wasm" ? "CPU (WASM)" : "GPU (WebGPU)"}</button>
          ))}
        </div>
      </div>
      <div className="glass rounded-2xl p-5 text-sm">
        <p className="hud text-mist">This device</p>
        <p className="mt-2">{typeof navigator !== "undefined" ? deviceName() : ""} · {cores} cores</p>
        <p className="text-mist">{backend || "runtime not loaded"}</p>
        <p className={isolated ? "text-leaf" : "text-[#ffb02e]"}>
          {isolated ? "Multi-threaded WebAssembly available." : "Single-threaded: open this page as http://localhost:8765/board/ after `adb reverse tcp:8765 tcp:8765` for threads."}
        </p>
        {stats.sha && <p className="mt-1 font-mono text-xs text-mist">model sha256 {stats.sha.slice(0, 16)}…</p>}
      </div>
      <div className="glass rounded-2xl p-4">
        <p className="hud text-mist">Log</p>
        <div className="mt-2 max-h-48 overflow-y-auto font-mono text-[11px] leading-5 text-mist">{log.map((l, i) => <p key={i}>{l}</p>)}</div>
      </div>
    </main>
  );
}
