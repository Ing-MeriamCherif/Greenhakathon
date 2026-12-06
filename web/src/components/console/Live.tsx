"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { Cell, CoastClass, DroneFrame, Litter } from "@/lib/types";
import { ACTIONS, COAST, KIND_NAMES } from "@/lib/data";
import { download, pickCsv, picks, zonesGeojson } from "@/lib/exports";
import { CellInspector, DroneViewer, type Layers } from "../viewer/DroneViewer";

/* ------------------------------------------------------------------ types of the edge API (edge/coasteye_edge.py) */
type Ms = { coast?: number; litter: number; guard: number; total: number };
interface Info {
  hostname: string; board: string; cpu: string; cores: number; arch: string; python: string; torch: string; threads: number;
  device: string; load_s: number; sources: Record<string, string>;
  coast: { model: string; input: number; every: number }; litter: { model: string; imgsz: number; conf: number };
}
interface Status {
  cores: number[]; cpu: number; mem_total: number; mem_used: number; swap_used: number; rss: number;
  temp: number | null; mhz: number | null; throttled: string | null; under_voltage: boolean; throttling: boolean;
  under_voltage_since_boot: boolean; fps: number; mode: string; seq: number; uptime: number;
}
interface Analysed { w: number; h: number; coast: Record<CoastClass, number>; litter: Litter[]; cells: Cell[]; ms: Ms }
interface LiveResult extends Analysed { seq: number; t: number; mode: string; source: string; coast_reused: boolean; fps: number; frame: string; coastPng: string }
interface Shot extends Analysed { host: string; board: string; t: number; frame: string; coastPng: string; id?: string; gt?: Litter[]; wall: number }
type View = { kind: "live"; r: LiveResult; src: string; coast: string } | { kind: "shot"; r: Shot; src: string; coast: string };
type Conn = "idle" | "connecting" | "live" | "offline";

const STORE = "ce-pi-url";
const initialUrl = () => {
  if (typeof window === "undefined") return "";
  const q = new URLSearchParams(window.location.search).get("pi");
  return q || window.localStorage.getItem(STORE) || `${window.location.protocol}//${window.location.hostname}:8000`;
};
const clean = (u: string) => u.trim().replace(/\/+$/, "").replace(/^(?!https?:\/\/)/, "http://");
/** wall clock, kept out of the component body (the React compiler treats time as impure during render) */
const clock = () => performance.now();
const stamp = () => Date.now();
const hhmmss = (t: number) => new Date(t).toLocaleTimeString("en-GB");

function preload(urls: string[]) {
  return Promise.all(urls.map((u) => new Promise<void>((res) => { const i = new Image(); i.onload = i.onerror = () => res(); i.src = u; })));
}

export function Live({ frames }: { frames: DroneFrame[] }) {
  const [url, setUrl] = useState(initialUrl);
  const [draft, setDraft] = useState(url);
  const [conn, setConn] = useState<Conn>("connecting");
  const [info, setInfo] = useState<Info | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [liveView, setLiveView] = useState<Extract<View, { kind: "live" }> | null>(null);
  const [shotView, setShotView] = useState<Extract<View, { kind: "shot" }> | null>(null);
  const view: View | null = shotView ?? liveView;   // a gallery result sits on top; the last live frame stays underneath
  const [lastSeen, setLastSeen] = useState(0);
  const [session, setSession] = useState({ frames: 0, items: 0, since: 0 });
  const [log, setLog] = useState<{ t: number; seq: number; first: number; n: number; key: string; items: Litter[]; acts: Record<string, number> }[]>([]);
  const [layers, setLayers] = useState<Layers>({ coast: true, cells: true, litter: true, gt: true });
  const [hover, setHover] = useState<number | null>(null);
  const [pip, setPip] = useState(true);
  const [busy, setBusy] = useState<{ id: string; t0: number } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [flash, setFlash] = useState<string | null>(null);
  const latest = useRef(0);

  // ---- Server-Sent Events from the board
  useEffect(() => {
    if (!url) return;
    const es = new EventSource(`${url}/api/events`);
    let seen = 0;
    const alive = () => { seen = Date.now(); setLastSeen(seen); setConn("live"); };
    es.addEventListener("info", (e) => { alive(); setInfo(JSON.parse((e as MessageEvent).data)); setSession({ frames: 0, items: 0, since: Date.now() }); });
    es.addEventListener("status", (e) => { alive(); setStatus(JSON.parse((e as MessageEvent).data)); });
    es.addEventListener("result", (e) => {
      alive();
      const r: LiveResult = JSON.parse((e as MessageEvent).data);
      if (r.seq <= latest.current) return;
      latest.current = r.seq;
      setSession((s) => ({ ...s, frames: s.frames + 1, items: s.items + r.litter.length }));
      if (r.litter.length) {
        const acts = picks(r).reduce<Record<string, number>>((a, p) => ((a[p.action] = (a[p.action] || 0) + 1), a), {});
        const key = `${summarise(r.litter)}|${JSON.stringify(acts)}`;
        // same scene as the last entry (within 15 s): count it instead of adding a line
        setLog((l) => l[0] && l[0].key === key && r.t - l[0].t < 15000
          ? [{ ...l[0], t: r.t, n: l[0].n + 1 }, ...l.slice(1)]
          : [{ t: r.t, seq: r.seq, first: r.seq, n: 1, key, items: r.litter, acts }, ...l].slice(0, 30));
      }
      const src = `${url}${r.frame}`, coast = `${url}${r.coastPng}`;
      preload([src, coast]).then(() => { if (latest.current === r.seq) setLiveView({ kind: "live", r, src, coast }); });
    });
    es.onerror = () => setConn((c) => (c === "live" ? "offline" : c === "connecting" ? "offline" : c));
    const dog = setInterval(() => { if (seen && Date.now() - seen > 3500) setConn("offline"); }, 1000);
    return () => { es.close(); clearInterval(dog); };
  }, [url]);

  const connect = () => {
    const u = clean(draft);
    window.localStorage.setItem(STORE, u);
    latest.current = 0;
    setConn("connecting"); setInfo(null); setStatus(null); setLiveView(null); setShotView(null); setLog([]); setUrl(u); setDraft(u);
  };

  const post = async (path: string, body?: BodyInit, json = true) => {
    const r = await fetch(`${url}${path}`, { method: "POST", body, headers: json && body ? { "Content-Type": "application/json" } : undefined });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
    return r.json();
  };
  const setMode = (mode: string) => { setShotView(null); post("/api/mode", JSON.stringify({ mode })).catch((e) => setErr(String(e))); };
  const snapshot = () => post("/api/snapshot").then((r) => { setFlash(`Saved on the board · ${r.saved}`); setTimeout(() => setFlash(null), 2600); }).catch((e) => setErr(String(e)));

  const analyse = async (id: string, blob: Blob, gt?: Litter[]) => {
    setErr(null); setBusy({ id, t0: stamp() });
    const t0 = clock();
    try {
      const r = await post("/api/analyze", blob, false);
      const shot: Shot = { ...r, id, gt, wall: clock() - t0 };
      await preload([shot.frame, shot.coastPng]);
      setShotView({ kind: "shot", r: shot, src: shot.frame, coast: shot.coastPng });
    } catch (e) { setErr(`The board did not answer: ${String(e)}`); }
    setBusy(null);
  };
  const analyseFrame = async (f: DroneFrame) => analyse(f.id, await (await fetch(`/data/drone/${f.id}.jpg`)).blob(), f.gt);
  const backToLive = () => setShotView(null);

  const frame: DroneFrame | null = useMemo(() => view && ({
    id: view.kind === "shot" ? view.r.id ?? "upload" : `live-${view.r.t}`, kind: "live", w: view.r.w, h: view.r.h,
    coast: view.r.coast, litter: view.r.litter, cells: view.r.cells, gt: view.kind === "shot" ? view.r.gt : undefined,
  }), [view]);
  const counts = useMemo(() => (frame ? frame.cells.reduce<Record<string, number>>((a, c) => ((a[c.action] = (a[c.action] || 0) + 1), a), {}) : {}), [frame]);
  const list = useMemo(() => (frame ? picks(frame) : []), [frame]);
  const offline = conn === "offline";
  const layerKeys: (keyof Layers)[] = view?.kind === "shot" && view.r.gt ? ["coast", "litter", "gt", "cells"] : ["coast", "litter", "cells"];
  const ms = view?.r.ms;

  return (
    <div className="mt-6 grid gap-6 xl:grid-cols-[300px_1fr_360px]">
      {/* ------------------------------------------------ board */}
      <aside className="flex min-w-0 flex-col gap-4">
        <div className="glass rounded-3xl p-4">
          <p className="hud text-mist">Edge board</p>
          <div className="mt-3 flex gap-2">
            <input value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => e.key === "Enter" && connect()} spellCheck={false}
              className="min-w-0 flex-1 rounded-full border hairline bg-abyss/60 px-3 py-2 font-mono text-xs outline-none focus:border-leaf" aria-label="Board address" />
            <button onClick={connect} className="rounded-full bg-foam px-3 py-2 text-xs font-medium text-abyss hover:bg-leaf">Connect</button>
          </div>
          <ConnBadge conn={conn} lastSeen={lastSeen} />
        </div>

        <div className="glass rounded-3xl p-4">
          <p className="hud text-mist">Hardware · reported by the board</p>
          {info ? (
            <div className="mt-3 space-y-1.5 text-sm">
              <p className="font-serif text-2xl leading-tight">{info.hostname}</p>
              <p className="text-foam/80">{info.board}</p>
              <p className="font-mono text-[11px] text-mist">{info.cpu} · {info.cores} cores · {info.arch}</p>
              <p className="font-mono text-[11px] text-mist">compute: {info.device.toUpperCase()} · torch {info.torch.split("+")[0]} · {info.threads} threads</p>
              <p className="font-mono text-[11px] text-mist">coast {info.coast.input}px{info.coast.every > 1 ? ` · every ${info.coast.every} frames` : ""} · litter {info.litter.imgsz}px @ {info.litter.conf}</p>
            </div>
          ) : <p className="mt-3 text-sm text-mist">{conn === "offline" ? "No board at this address." : "Waiting for the board…"}</p>}
        </div>

        <div className={`glass rounded-3xl p-4 transition-opacity duration-500 ${offline ? "opacity-40" : ""}`}>
          <div className="flex items-center justify-between"><p className="hud text-mist">Vitals{offline ? " · stale" : ""}</p>{status && <p className="font-mono text-[10px] text-mist">up {Math.floor(status.uptime / 60)}m{status.uptime % 60}s</p>}</div>
          {status ? <Vitals s={status} /> : <p className="mt-3 text-sm text-mist">—</p>}
        </div>
      </aside>

      {/* ------------------------------------------------ viewer */}
      <section className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          {info && (["camera", "replay"] as const).filter((m) => info.sources[m]).map((m) => (
            <button key={m} onClick={() => setMode(m)} className={`hud rounded-full border px-4 py-2 transition-colors ${status?.mode === m && view?.kind !== "shot" ? "border-leaf bg-leaf text-abyss" : "hairline text-mist hover:text-foam"}`}>
              {m === "camera" ? "● Camera" : "▶ Drone replay"}
            </button>
          ))}
          {info && <button onClick={() => setMode(status?.mode === "pause" ? Object.keys(info.sources)[0] : "pause")} className="hud rounded-full border hairline px-4 py-2 text-mist hover:text-foam">{status?.mode === "pause" ? "Resume" : "Pause"}</button>}
          {info?.sources.replay && status?.mode === "replay" && <button onClick={() => post("/api/next")} className="hud rounded-full border hairline px-4 py-2 text-mist hover:text-foam">Next frame →</button>}
          <span className="ml-auto flex gap-2">
            {view?.kind === "shot" && <button onClick={backToLive} className="hud rounded-full bg-foam px-4 py-2 text-abyss hover:bg-leaf">← Back to live</button>}
            {info && <button onClick={snapshot} className="hud rounded-full border hairline px-4 py-2 text-mist hover:text-foam">Snapshot</button>}
          </span>
        </div>

        <div className="relative">
          {frame && view ? (
            <>
              <DroneViewer frame={frame} layers={layers} hover={hover} onHover={setHover} live src={view.src} coastSrc={view.coast}
                className={`transition-[filter] duration-700 ${offline && view.kind === "live" ? "grayscale-[0.7] brightness-75" : ""}`} />
              <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-[22px]">
              <div className="absolute inset-x-4 top-4 flex">
                {view.kind === "live" ? (
                  <span className={`hud flex min-w-0 items-center gap-2 rounded-full px-3 py-1.5 backdrop-blur ${offline ? "bg-abyss/90 text-human" : "bg-abyss/70 text-foam"}`}>
                    <span className={`h-2 w-2 shrink-0 rounded-full ${offline ? "bg-human" : "animate-pulse bg-leaf"}`} />
                    <span className="truncate">{offline ? `Board offline · last frame ${hhmmss(view.r.t)}` : `Live · ${info?.hostname ?? "board"} · ${view.r.source} · #${view.r.seq}`}</span>
                  </span>
                ) : (
                  <span className="hud truncate rounded-full bg-abyss/70 px-3 py-1.5 text-foam backdrop-blur">Computed on {view.r.host} · {(view.r.ms.total / 1000).toFixed(2)} s on board · {(view.r.wall / 1000).toFixed(2)} s round trip</span>
                )}
              </div>
              {ms && <TimingBar ms={ms} reused={view.kind === "live" && view.r.coast_reused} fps={view.kind === "live" ? view.r.fps : undefined} />}
              {pip && conn === "live" && view.kind === "live" && status?.mode !== "pause" && (
                <div className="absolute bottom-20 right-4 hidden w-[26%] overflow-hidden sm:block rounded-xl border border-foam/20 bg-abyss shadow-2xl">
                  <img src={`${url}/api/stream`} alt="Raw camera" className="block aspect-[4/3] w-full object-cover" />
                  <p className="hud absolute left-2 top-1.5 text-[8px] text-foam/80">raw feed</p>
                </div>
              )}
                <AnimatePresence>
                  {offline && view.kind === "live" && (
                    <motion.div initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                      className="absolute inset-0 grid place-items-center">
                      <div className="rounded-3xl border border-human/40 bg-abyss/85 px-8 py-6 text-center backdrop-blur-md">
                        <p className="hud flex items-center justify-center gap-2 text-human"><span className="h-2 w-2 rounded-full bg-human" />Connection to the board lost</p>
                        <p className="mt-3 font-serif text-4xl">Frozen at {hhmmss(view.r.t)}</p>
                        <p className="mt-2 max-w-xs text-sm text-mist">This screen computes nothing. Every frame came from {info?.hostname ?? "the board"}. It reconnects on its own.</p>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </>
          ) : (
            <div className="relative grid aspect-square w-full place-items-center overflow-hidden rounded-[22px] border hairline bg-deep text-center">
              <div className="max-w-sm px-6">
                <motion.div className="mx-auto h-16 w-16 rounded-full border-2 border-leaf/60" animate={{ scale: [1, 1.35, 1], opacity: [0.9, 0.2, 0.9] }} transition={{ duration: 2.2, repeat: Infinity }} />
                <p className="mt-6 font-serif text-3xl">{conn === "offline" ? "No board found" : "Waiting for the first frame"}</p>
                <p className="mt-3 text-sm text-mist">{conn === "offline"
                  ? <>Start <span className="font-mono text-foam/80">edge/coasteye_edge.py</span> on the Pi, then connect to <span className="font-mono text-foam/80">http://jmalpi.local:8000</span>.</>
                  : "The board is loading its models and reading the camera."}</p>
              </div>
            </div>
          )}
          <AnimatePresence>
            {busy && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="absolute inset-0 grid place-items-center rounded-[22px] bg-abyss/70 backdrop-blur-sm">
                <div className="text-center"><div className="scan-sweep mx-auto h-1 w-48 overflow-hidden rounded-full bg-foam/10" />
                  <p className="mt-5 font-serif text-3xl">The board is thinking…</p><p className="hud mt-2 text-mist">coast map → litter → guard · frame {busy.id}</p></div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          {layerKeys.map((k) => (
            <button key={k} onClick={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}
              className={`hud rounded-full border px-4 py-2 transition-all duration-500 ${layers[k] ? "border-leaf bg-leaf text-abyss" : "hairline text-mist hover:text-foam"}`}>
              {k === "coast" ? "Coast map" : k === "litter" ? "Litter · model" : k === "gt" ? "Ground truth" : "Decisions"}
            </button>
          ))}
          <button onClick={() => setPip((p) => !p)} className={`hud rounded-full border px-4 py-2 ${pip ? "border-foam/40 text-foam" : "hairline text-mist"}`}>Raw feed</button>
          {err && <span className="hud text-human">{err}</span>}
          <AnimatePresence>{flash && <motion.span initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="hud text-leaf">{flash}</motion.span>}</AnimatePresence>
        </div>
        {frame && (
          <div className="mt-4 grid grid-cols-3 gap-2 md:grid-cols-6">
            {(Object.keys(COAST) as CoastClass[]).map((k) => (
              <div key={k} className="rounded-xl border hairline p-2.5">
                <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm" style={{ background: COAST[k].hex }} /><span className="hud text-[9px] text-mist">{COAST[k].label}</span></span>
                <p className="mt-1 font-mono text-sm tabular-nums">{(frame.coast[k] * 100).toFixed(1)}%</p>
              </div>
            ))}
          </div>
        )}

        {/* gallery: frames neither model saw in training */}
        <div className="glass mt-6 rounded-3xl p-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="hud text-mist">Hand the board a frame it has never seen · pick any</p>
            <label className="hud cursor-pointer text-shallow hover:text-foam">
              or upload an image
              <input type="file" accept="image/*" className="hidden" disabled={!info || !!busy} onChange={(e) => { const f = e.target.files?.[0]; if (f) analyse(f.name, f); e.target.value = ""; }} />
            </label>
          </div>
          <div className="-mx-1 mt-3 flex gap-2 overflow-x-auto px-1 pb-2" data-lenis-prevent>
            {frames.map((f) => (
              <button key={f.id} disabled={!info || !!busy} onClick={() => analyseFrame(f)} title={`${KIND_NAMES[f.kind] ?? f.kind} · ${f.gt?.length ?? 0} items in ground truth`}
                className={`group relative h-20 w-20 shrink-0 overflow-hidden rounded-xl border transition-all disabled:opacity-40 ${view?.kind === "shot" && view.r.id === f.id ? "border-leaf" : "border-transparent hover:border-foam/40"}`}>
                <img src={`/data/drone/${f.id}.jpg`} alt="" loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-110" />
                <span className="hud absolute bottom-1 left-1 rounded bg-abyss/75 px-1 text-[8px]">{f.id.slice(0, 3)}</span>
              </button>
            ))}
          </div>
          <p className="mt-1 text-xs text-mist">These 30 tiles come from the test split: neither the litter model nor the coast model trained on them. Toggle “Ground truth” to compare with the hand-drawn outlines.</p>
        </div>
      </section>

      {/* ------------------------------------------------ decisions */}
      <aside className="flex min-w-0 flex-col gap-4">
        <div className="glass rounded-3xl p-5">
          <p className="hud text-mist">{view?.kind === "shot" ? "This frame" : "In view now"}</p>
          <div className="mt-3 grid grid-cols-2 gap-3">
            <Stat v={frame?.litter.length ?? 0} l="litter items" />
            <Stat v={counts.HUMAN ?? 0} l="cells · human crew" c={ACTIONS.HUMAN.hex} />
            <Stat v={counts.MACHINE ?? 0} l="cells · machine" c={ACTIONS.MACHINE.hex} />
            <Stat v={counts.PROTECT ?? 0} l="cells · protect" c={ACTIONS.PROTECT.hex} />
          </div>
          {view?.kind === "live" && <p className="mt-4 font-mono text-[11px] text-mist">session · {session.frames} frames analysed · {session.items} detections</p>}
        </div>

        <div className="glass rounded-3xl p-5">
          <p className="hud mb-3 text-mist">Cell inspector</p>
          <div className="min-h-[150px]"><CellInspector cell={hover != null && frame ? frame.cells[hover] ?? null : null} /></div>
        </div>

        <div className="glass flex min-h-0 flex-col rounded-3xl p-5">
          <div className="flex items-center justify-between"><p className="hud text-mist">{view?.kind === "shot" ? "Pick list" : "Detection log"}</p>
            {frame && <span className="flex gap-1.5">
              <button onClick={() => download(`coasteye_${frame.id}_zones.geojson`, zonesGeojson(frame), "application/geo+json")} className="hud rounded-full bg-foam px-2.5 py-1 text-[9px] text-abyss hover:bg-leaf">GeoJSON</button>
              <button onClick={() => download(`coasteye_${frame.id}_picklist.csv`, pickCsv(frame), "text/csv")} className="hud rounded-full border hairline px-2.5 py-1 text-[9px] text-mist hover:text-foam">CSV</button>
            </span>}
          </div>
          <div className="mt-3 max-h-[300px] space-y-1 overflow-y-auto" data-lenis-prevent>
            {view?.kind === "shot" ? (
              list.length ? list.map((p) => (
                <div key={p.i} className="grid grid-cols-[22px_1fr_auto_auto] items-center gap-2 rounded-xl px-2 py-1.5 hover:bg-foam/5">
                  <span className="font-mono text-xs text-mist">{p.i}</span><span className="text-sm">{p.cls}</span>
                  <span className="font-mono text-[11px] text-mist">{p.conf != null ? p.conf.toFixed(2) : ""}</span>
                  <span className="hud rounded-full px-2 py-0.5 text-[9px]" style={{ background: `${ACTIONS[p.action].hex}22`, color: ACTIONS[p.action].hex }}>{ACTIONS[p.action].label}</span>
                </div>
              )) : <p className="text-sm text-mist">No litter found in this frame.</p>
            ) : (
              <AnimatePresence initial={false}>
                {log.map((e) => (
                  <motion.div key={e.first} layout initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} className="rounded-xl px-2 py-1.5 hover:bg-foam/5">
                    <div className="flex items-center justify-between font-mono text-[11px] text-mist"><span>{hhmmss(e.t)} · #{e.first}{e.n > 1 ? ` · seen in ${e.n} frames` : ""}</span>
                      <span className="flex gap-1">{Object.entries(e.acts).map(([a, n]) => <span key={a} style={{ color: ACTIONS[a as keyof typeof ACTIONS].hex }}>{n} {ACTIONS[a as keyof typeof ACTIONS].label.split(" ")[0].toLowerCase()}</span>)}</span></div>
                    <p className="mt-0.5 text-sm">{summarise(e.items)}</p>
                  </motion.div>
                ))}
                {!log.length && <p className="text-sm text-mist">Detections from the board appear here as they happen.</p>}
              </AnimatePresence>
            )}
          </div>
        </div>
      </aside>
    </div>
  );
}

function summarise(items: Litter[]) {
  const n = items.reduce<Record<string, number>>((a, l) => ((a[l.cls] = (a[l.cls] || 0) + 1), a), {});
  return Object.entries(n).map(([k, v]) => (v > 1 ? `${k} ×${v}` : k)).join(", ");
}

function ConnBadge({ conn, lastSeen }: { conn: Conn; lastSeen: number }) {
  const map = {
    idle: ["bg-mist", "Not connected"], connecting: ["bg-sand animate-pulse", "Connecting…"],
    live: ["bg-leaf animate-pulse", "Live · streaming from the board"], offline: ["bg-human", lastSeen ? `Offline · last heard ${hhmmss(lastSeen)}` : "Offline"],
  } as const;
  const [dot, label] = map[conn];
  return <p className={`hud mt-3 flex items-center gap-2 ${conn === "offline" ? "text-human" : "text-foam/80"}`}><span className={`h-2 w-2 rounded-full ${dot}`} />{label}</p>;
}

function Bar({ v, max = 100, c = "#3fd08a" }: { v: number; max?: number; c?: string }) {
  return <div className="h-1.5 overflow-hidden rounded-full bg-foam/10"><div className="h-full rounded-full transition-[width] duration-700" style={{ width: `${Math.min(100, (v / max) * 100)}%`, background: c }} /></div>;
}

function Vitals({ s }: { s: Status }) {
  const hot = (s.temp ?? 0) >= 80;
  const power = s.throttled == null ? null : s.under_voltage ? "bad" : s.under_voltage_since_boot ? "warn" : "ok";
  return (
    <div className="mt-3 space-y-3">
      <div>
        <div className="flex justify-between font-mono text-[11px] text-mist"><span>CPU {s.cpu.toFixed(0)}%{s.mhz ? ` · ${s.mhz} MHz` : ""}</span><span>{s.cores.length} cores</span></div>
        <div className="mt-1.5 flex h-10 items-end gap-[3px]">
          {s.cores.map((c, i) => <div key={i} className="flex-1 rounded-sm bg-foam/10"><div className="w-full rounded-sm transition-[height] duration-700" style={{ height: `${Math.max(3, c) * 0.4}px`, background: c > 85 ? "#ff8a1e" : "#4fd1c5" }} /></div>)}
        </div>
      </div>
      <div>
        <div className="flex justify-between font-mono text-[11px] text-mist"><span>RAM {s.mem_used} / {s.mem_total} MiB</span><span>proc {s.rss} MiB</span></div>
        <div className="mt-1.5"><Bar v={s.mem_used} max={s.mem_total} c={s.mem_used / s.mem_total > 0.85 ? "#ff8a1e" : "#3fd08a"} /></div>
        {s.swap_used > 50 && <p className="mt-1 font-mono text-[10px] text-human">swap in use: {s.swap_used} MiB</p>}
      </div>
      <div className="grid grid-cols-2 gap-2">
        <div className="rounded-xl border hairline p-2.5"><p className="hud text-[9px] text-mist">SoC temp</p><p className={`mt-1 font-mono text-lg ${hot ? "text-human" : ""}`}>{s.temp != null ? `${s.temp.toFixed(0)}°C` : "—"}</p></div>
        <div className="rounded-xl border hairline p-2.5"><p className="hud text-[9px] text-mist">Speed</p><p className="mt-1 font-mono text-lg">{s.fps ? `${s.fps.toFixed(2)} fps` : "—"}</p></div>
      </div>
      {power && (
        <p className={`hud rounded-xl px-3 py-2 text-[10px] ${power === "ok" ? "bg-leaf/10 text-leaf" : power === "warn" ? "bg-sand/10 text-sand" : "bg-human/15 text-human"}`}>
          {power === "ok" ? `Power OK · ${s.throttled}` : power === "warn" ? `Power dipped since boot · ${s.throttled}` : `Under-voltage now · ${s.throttled} · use a 2.5 A supply`}
        </p>
      )}
    </div>
  );
}

function TimingBar({ ms, reused, fps }: { ms: Ms; reused?: boolean; fps?: number }) {
  const parts = [
    { k: "coast", l: reused ? "coast (reused)" : "coast", v: ms.coast ?? 0, c: "#e9d6a6" },
    { k: "litter", l: "litter", v: ms.litter, c: "#ff4b4b" },
    { k: "guard", l: "guard", v: ms.guard, c: "#3fd08a" },
  ];
  const tot = Math.max(1, parts.reduce((a, p) => a + p.v, 0));
  return (
    <div className="pointer-events-none absolute inset-x-4 bottom-4 rounded-2xl bg-abyss/75 px-4 py-3 backdrop-blur">
      <div className="flex h-1.5 overflow-hidden rounded-full bg-foam/10">
        {parts.map((p) => <div key={p.k} className="h-full transition-[width] duration-500" style={{ width: `${(p.v / tot) * 100}%`, background: p.c }} />)}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-mono text-[11px] text-foam/80">
        {parts.map((p) => <span key={p.k} className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full" style={{ background: p.c }} />{p.l} {p.v ? `${p.v.toFixed(0)} ms` : "—"}</span>)}
        <span className="ml-auto">{fps ? `${fps.toFixed(2)} fps` : `${(ms.total / 1000).toFixed(2)} s total`}</span>
      </div>
    </div>
  );
}

function Stat({ v, l, c }: { v: number; l: string; c?: string }) {
  return (
    <div className="rounded-2xl border hairline p-3">
      <p className="font-serif text-4xl tabular-nums" style={c ? { color: c } : undefined}>{v}</p>
      <p className="hud mt-1 text-[9px] text-mist">{l}</p>
    </div>
  );
}
