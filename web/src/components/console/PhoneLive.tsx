"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { JoinQr, boardJoinUrl } from "../board/JoinQr";
import { api } from "../mission/station";
import type { BoardsState } from "../mission/types";

/* ------------------------------------------------------------------ the CoastEye Android app (phone/app, FrameServer.java)
 * The phone runs the camera, the model and the drawing; it serves the annotated frame at /frame.jpg and its numbers at
 * /stats. This screen only shows them. Both go through /api/phone: the app sends no CORS header, and the ground
 * station (sim/server.py, which also serves /api/phone) is cross-origin isolated, which blocks images from other hosts.
 * Without a bridge (a plain static host) it reads the phone directly, which shows the frames only.
 */
interface Stats { total: number; counts: Record<string, number>; fps: string | number; infer_ms: number; total_ms: number; mode?: string; model?: string }
type Conn = "searching" | "connecting" | "live" | "offline";

const STORE = "ce-phone-url";
const DEFAULT = "http://172.20.10.6:8080";
/** Same colours as the masks the phone draws (Detector.COLORS, in labels.txt order), so the legend matches the frame. */
const CLS: Record<string, string> = {
  Cardboard: "#ff9800", Fabrics: "#9c27b0", Glass: "#00bcd4", Metal: "#9e9e9e", Other: "#ffeb3b", Plastic: "#f44336", Wood: "#8bc34a",
};
/** Measured on the phone with Google's LiteRT benchmark (results.md, P5 phone): final model, INT8, CPU 4 threads, 640 × 640. */
const BENCH = [
  ["FPS", "12.1"], ["Latency p50 / p95", "81.5 / 94.3 ms"], ["Peak RAM", "65 MB"], ["Model size", "3.2 MB"],
  ["Power", "2.95 W"], ["Energy", "0.25 J / image"],
] as const;

const initialUrl = () => {
  if (typeof window === "undefined") return DEFAULT;
  return new URLSearchParams(window.location.search).get("phone") || window.localStorage.getItem(STORE) || DEFAULT;
};
const clean = (u: string) => u.trim().replace(/\/+$/, "").replace(/^(?!https?:\/\/)/, "http://");
const num = (v: string | number) => Number(String(v).replace(",", "."));   // the app formats fps with the phone's locale ("8,4")
const hhmmss = (t: number) => new Date(t).toLocaleTimeString("en-GB");
const stamp = () => Date.now();

async function readStats(url: string, direct: boolean): Promise<{ s: Stats; direct: boolean }> {
  if (!direct) {
    const r = await fetch(`/api/phone?op=stats&u=${encodeURIComponent(url)}`, { cache: "no-store" });
    if (r.status === 404) return readStats(url, true);            // static build: no bridge
    if (!r.ok) throw new Error(String(r.status));
    return { s: await r.json(), direct: false };
  }
  const r = await fetch(`${url}/stats`, { cache: "no-store" });
  if (!r.ok) throw new Error(String(r.status));
  return { s: await r.json(), direct: true };
}

export function PhoneLive({ onMission }: { onMission?: () => void }) {
  const [url, setUrl] = useState(initialUrl);
  const [draft, setDraft] = useState(url);
  const [conn, setConn] = useState<Conn>("connecting");
  const [stats, setStats] = useState<Stats | null>(null);
  const [frame, setFrame] = useState<string | null>(null);
  const [lastSeen, setLastSeen] = useState(0);
  const [viewFps, setViewFps] = useState(0);
  const [hist, setHist] = useState<{ fps: number; ms: number }[]>([]);
  const [log, setLog] = useState<{ id: number; t: number; key: string; counts: Record<string, number>; n: number }[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const direct = useRef(false);
  const station = useStationBoard(url);

  const connectTo = useCallback((u: string) => {
    window.localStorage.setItem(STORE, u);
    setConn("connecting"); setStats(null); setFrame(null); setHist([]); setLog([]); setUrl(u); setDraft(u);
  }, []);

  /** Scan this computer's local networks for the app; connect to the first phone found. */
  const discover = useCallback(async () => {
    setConn("searching"); setNote(null);
    try {
      const r = await fetch("/api/phone?op=discover", { cache: "no-store" });
      const { found } = (await r.json()) as { found: { url: string }[] };
      if (found.length) { connectTo(found[0].url); setNote(`Found the phone at ${found[0].url}`); return true; }
      setNote("No CoastEye app answered on this network. Is the app open, on the same Wi-Fi?");
    } catch { setNote("Automatic search needs the Next server (npm run dev / start). Type the address instead."); }
    setConn("offline");
    return false;
  }, [connectTo]);

  // ---- numbers: poll /stats
  useEffect(() => {
    let stop = false, seen = 0, searched = false;
    const tick = async () => {
      try {
        const { s, direct: d } = await readStats(url, direct.current);
        if (stop) return;
        direct.current = d; seen = stamp();
        setStats(s); setLastSeen(seen); setConn("live");
        setHist((h) => [...h, { fps: num(s.fps), ms: s.total_ms }].slice(-120));
        const key = JSON.stringify(s.counts ?? {});
        if (s.total) setLog((l) => (l[0] && l[0].key === key ? [{ ...l[0], t: seen, n: l[0].n + 1 }, ...l.slice(1)] : [{ id: seen, t: seen, key, counts: s.counts, n: 1 }, ...l].slice(0, 30)));
      } catch {
        if (stop) return;
        if (!seen && !searched && !direct.current) { searched = true; if (await discover()) return; }
        if (!seen || stamp() - seen > 3000) setConn("offline");
      }
      if (!stop) setTimeout(tick, 400);
    };
    tick();
    return () => { stop = true; };
  }, [url, discover]);

  // ---- picture: pull the latest annotated frame, one after another, as the app's own page does
  useEffect(() => {
    let stop = false, n = 0, t0 = stamp();
    const next = () => {
      if (stop) return;
      const img = new Image();
      img.onload = () => {
        if (stop) return;
        setFrame(img.src); n++;
        const dt = stamp() - t0;
        if (dt > 2000) { setViewFps((n * 1000) / dt); n = 0; t0 = stamp(); }
        setTimeout(next, 30);
      };
      img.onerror = () => setTimeout(next, 600);
      img.src = direct.current ? `${url}/frame.jpg?t=${stamp()}` : `/api/phone?op=frame&u=${encodeURIComponent(url)}&t=${stamp()}`;
    };
    next();
    return () => { stop = true; };
  }, [url]);

  const snapshot = async () => {
    try {
      const r = await fetch(direct.current ? `${url}/frame.jpg` : `/api/phone?op=frame&u=${encodeURIComponent(url)}`, { cache: "no-store" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await r.blob());
      a.download = `coasteye_phone_${new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-")}.jpg`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    } catch { window.open(`${url}/frame.jpg`, "_blank"); }
  };

  const offline = conn === "offline";
  const fps = stats ? num(stats.fps) : 0;
  const counts = Object.entries(stats?.counts ?? {}).sort((a, b) => b[1] - a[1]);

  return (
    <div className="mt-6 grid gap-6 xl:grid-cols-[300px_1fr_360px]">
      {/* ------------------------------------------------ phone */}
      <aside className="flex min-w-0 flex-col gap-4">
        <div className="glass rounded-3xl p-4">
          <p className="hud text-mist">Edge board · phone</p>
          <div className="mt-3 flex gap-2">
            <input value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => e.key === "Enter" && connectTo(clean(draft))} spellCheck={false}
              className="min-w-0 flex-1 rounded-full border hairline bg-abyss/60 px-3 py-2 font-mono text-xs outline-none focus:border-leaf" aria-label="Phone address" />
            <button onClick={() => connectTo(clean(draft))} className="rounded-full bg-foam px-3 py-2 text-xs font-medium text-abyss hover:bg-leaf">Connect</button>
          </div>
          <div className="mt-3 flex items-center justify-between gap-2">
            <ConnBadge conn={conn} lastSeen={lastSeen} />
            <button onClick={discover} disabled={conn === "searching"} className="hud rounded-full border hairline px-3 py-1.5 text-[10px] text-mist hover:text-foam disabled:opacity-40">Find</button>
          </div>
          {note && <p className="mt-2 text-xs text-mist">{note}</p>}
        </div>

        <div className="glass rounded-3xl p-4">
          <p className="hud text-mist">Model · reported by the phone</p>
          {stats?.model ? (
            <div className="mt-3 space-y-1.5">
              <p className="font-serif text-2xl leading-tight">{stats.model.split(" · ")[0]}</p>
              <p className="font-mono text-[11px] text-mist">{stats.model.split(" · ").slice(1).join(" · ")}</p>
              <p className="font-mono text-[11px] text-mist">offline · camera, model and drawing on the phone</p>
            </div>
          ) : <p className="mt-3 text-sm text-mist">{offline ? "No phone at this address." : "Waiting for the phone…"}</p>}
        </div>

        <MissionLink sb={station} onMission={onMission} />

        <div className="glass rounded-3xl p-4">
          <p className="hud text-mist">Measured on this phone</p>
          <div className="mt-3 space-y-1">
            {BENCH.map(([k, v]) => (
              <div key={k} className="flex justify-between border-b hairline py-1.5 text-sm last:border-0"><span className="text-mist">{k}</span><span className="font-mono">{v}</span></div>
            ))}
          </div>
          <p className="mt-3 text-[11px] leading-snug text-mist">LiteRT benchmark, INT8, CPU 4 threads, 640 × 640, 300 runs. Power from the battery over 22 min (±15–20 %).</p>
        </div>
      </aside>

      {/* ------------------------------------------------ viewer */}
      <section className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          {stats?.mode && <span className="hud rounded-full border border-leaf bg-leaf px-4 py-2 text-abyss">{stats.mode}</span>}
          <span className="ml-auto flex gap-2">
            {frame && <button onClick={snapshot} className="hud rounded-full border hairline px-4 py-2 text-mist hover:text-foam">Snapshot</button>}
          </span>
        </div>

        <div className="relative">
          {frame ? (
            <>
              <img src={frame} alt="Annotated frame from the phone" className={`block w-full rounded-[22px] border hairline bg-deep transition-[filter] duration-700 ${offline ? "grayscale-[0.7] brightness-75" : ""}`} />
              <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-[22px]">
                <div className="absolute inset-x-4 top-4 flex">
                  <span className={`hud flex min-w-0 items-center gap-2 rounded-full px-3 py-1.5 backdrop-blur ${offline ? "bg-abyss/90 text-human" : "bg-abyss/70 text-foam"}`}>
                    <span className={`h-2 w-2 shrink-0 rounded-full ${offline ? "bg-human" : "animate-pulse bg-leaf"}`} />
                    <span className="truncate">{offline ? `Phone offline · last frame ${hhmmss(lastSeen)}` : `Live · computed on the phone · ${url.replace(/^https?:\/\//, "")}`}</span>
                  </span>
                </div>
                {stats && <Timing infer={stats.infer_ms} total={stats.total_ms} fps={fps} view={viewFps} />}
                <AnimatePresence>
                  {offline && (
                    <motion.div initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                      className="absolute inset-0 grid place-items-center">
                      {station.mine ? (
                        <div className="rounded-3xl border border-leaf/40 bg-abyss/85 px-8 py-6 text-center backdrop-blur-md">
                          <p className="hud flex items-center justify-center gap-2 text-leaf"><span className="h-2 w-2 animate-pulse rounded-full bg-leaf" />The phone is the drone&apos;s onboard computer</p>
                          <p className="mt-3 font-serif text-4xl">App paused, board page on screen</p>
                          <p className="mt-2 max-w-sm text-sm text-mist">Android pauses the CoastEye app while Chrome runs the board page, so its camera view stops here. Missions run on the phone now; bring the app back to see its camera again.</p>
                          {onMission && <button onClick={onMission} className="pointer-events-auto mt-4 rounded-full bg-foam px-4 py-2 text-xs font-medium text-abyss hover:bg-leaf">Open Mission →</button>}
                        </div>
                      ) : (
                        <div className="rounded-3xl border border-human/40 bg-abyss/85 px-8 py-6 text-center backdrop-blur-md">
                          <p className="hud flex items-center justify-center gap-2 text-human"><span className="h-2 w-2 rounded-full bg-human" />Connection to the phone lost</p>
                          <p className="mt-3 font-serif text-4xl">Frozen at {hhmmss(lastSeen)}</p>
                          <p className="mt-2 max-w-xs text-sm text-mist">This screen computes nothing. Every frame came from the phone. It reconnects on its own.</p>
                        </div>
                      )}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </>
          ) : (
            <div className="relative grid aspect-square w-full place-items-center overflow-hidden rounded-[22px] border hairline bg-deep text-center">
              <div className="max-w-sm px-6">
                <motion.div className="mx-auto h-16 w-16 rounded-full border-2 border-leaf/60" animate={{ scale: [1, 1.35, 1], opacity: [0.9, 0.2, 0.9] }} transition={{ duration: 2.2, repeat: Infinity }} />
                <p className="mt-6 font-serif text-3xl">{conn === "searching" ? "Looking for the phone" : offline ? "No phone found" : "Waiting for the first frame"}</p>
                <p className="mt-3 text-sm text-mist">{offline
                  ? <>Open the <span className="text-foam/80">CoastEye</span> app on the phone, on the same Wi-Fi as this computer, then press Find or type its address (shown in the app).</>
                  : conn === "searching" ? "Scanning this computer's Wi-Fi network for the CoastEye app on port 8080." : "Connecting to the CoastEye app."}</p>
              </div>
            </div>
          )}
        </div>

        <div className="glass mt-4 rounded-3xl p-4">
          <div className="flex items-baseline justify-between"><p className="hud text-mist">On-device speed · last {Math.round((hist.length * 0.4))} s</p>
            <p className="font-mono text-[11px] text-mist"><span className="text-leaf">fps</span> · <span className="text-sand">ms per image</span></p></div>
          <Spark hist={hist} />
        </div>
        <p className="mt-3 text-xs text-mist">Masks, labels and counts are drawn by the phone; this page only displays them. Mask colours are the app&apos;s.</p>
      </section>

      {/* ------------------------------------------------ counts */}
      <aside className="flex min-w-0 flex-col gap-4">
        <div className="glass rounded-3xl p-5">
          <p className="hud text-mist">In view now</p>
          <p className="mt-2 font-serif text-6xl tabular-nums">{stats?.total ?? 0}</p>
          <p className="hud mt-1 text-[9px] text-mist">litter items</p>
          <div className="mt-4 space-y-2">
            {counts.length ? counts.map(([k, v]) => (
              <div key={k}>
                <div className="flex items-center justify-between text-sm"><span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: CLS[k] ?? "#9fb8b6" }} />{k}</span><span className="font-mono tabular-nums">{v}</span></div>
                <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-foam/10"><div className="h-full rounded-full transition-[width] duration-500" style={{ width: `${(v / Math.max(1, stats?.total ?? 1)) * 100}%`, background: CLS[k] ?? "#9fb8b6" }} /></div>
              </div>
            )) : <p className="text-sm text-mist">No litter in view.</p>}
          </div>
        </div>

        <div className="glass flex min-h-0 flex-col rounded-3xl p-5">
          <p className="hud text-mist">Detection log</p>
          <div className="mt-3 max-h-[360px] space-y-1 overflow-y-auto" data-lenis-prevent>
            <AnimatePresence initial={false}>
              {log.map((e) => (
                <motion.div key={e.id} layout initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} className="rounded-xl px-2 py-1.5 hover:bg-foam/5">
                  <p className="font-mono text-[11px] text-mist">{hhmmss(e.t)}{e.n > 1 ? ` · held for ${(e.n * 0.4).toFixed(0)} s` : ""}</p>
                  <p className="mt-0.5 text-sm">{Object.entries(e.counts).map(([k, v]) => (v > 1 ? `${k} ×${v}` : k)).join(", ")}</p>
                </motion.div>
              ))}
              {!log.length && <p className="text-sm text-mist">Detections from the phone appear here as they happen.</p>}
            </AnimatePresence>
          </div>
        </div>
      </aside>
    </div>
  );
}

function ConnBadge({ conn, lastSeen }: { conn: Conn; lastSeen: number }) {
  const map = {
    searching: ["bg-sand animate-pulse", "Searching the network…"], connecting: ["bg-sand animate-pulse", "Connecting…"],
    live: ["bg-leaf animate-pulse", "Live · streaming from the phone"], offline: ["bg-human", lastSeen ? `Offline · last heard ${hhmmss(lastSeen)}` : "Offline"],
  } as const;
  const [dot, label] = map[conn];
  return <p className={`hud flex items-center gap-2 ${conn === "offline" ? "text-human" : "text-foam/80"}`}><span className={`h-2 w-2 rounded-full ${dot}`} />{label}</p>;
}

function Timing({ infer, total, fps, view }: { infer: number; total: number; fps: number; view: number }) {
  const rest = Math.max(0, total - infer), tot = Math.max(1, infer + rest);
  return (
    <div className="pointer-events-none absolute inset-x-4 bottom-4 rounded-2xl bg-abyss/75 px-4 py-3 backdrop-blur">
      <div className="flex h-1.5 overflow-hidden rounded-full bg-foam/10">
        <div className="h-full bg-leaf transition-[width] duration-500" style={{ width: `${(infer / tot) * 100}%` }} />
        <div className="h-full bg-sand transition-[width] duration-500" style={{ width: `${(rest / tot) * 100}%` }} />
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-mono text-[11px] text-foam/80">
        <span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-leaf" />model {infer} ms</span>
        <span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-sand" />camera + drawing {rest} ms</span>
        <span className="ml-auto">{fps.toFixed(1)} fps on the phone{view ? ` · view ${view.toFixed(1)} fps over Wi-Fi` : ""}</span>
      </div>
    </div>
  );
}

function Spark({ hist }: { hist: { fps: number; ms: number }[] }) {
  const W = 600, H = 70;
  if (hist.length < 2) return <div className="mt-3 h-[70px] rounded-xl bg-foam/5" />;
  const maxF = Math.max(15, ...hist.map((h) => h.fps)), maxM = Math.max(200, ...hist.map((h) => h.ms));
  const path = (f: (h: { fps: number; ms: number }) => number) =>
    hist.map((h, i) => `${i ? "L" : "M"}${((i / (hist.length - 1)) * W).toFixed(1)},${(H - 4 - f(h) * (H - 8)).toFixed(1)}`).join(" ");
  const last = hist[hist.length - 1];
  return (
    <div className="mt-3 flex items-center gap-4">
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="h-[70px] min-w-0 flex-1">
        <path d={path((h) => h.ms / maxM)} fill="none" stroke="#e9d6a6" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
        <path d={path((h) => h.fps / maxF)} fill="none" stroke="#3fd08a" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      </svg>
      <div className="shrink-0 text-right font-mono text-sm"><p className="text-leaf">{last.fps.toFixed(1)} fps</p><p className="text-sand">{last.ms} ms</p></div>
    </div>
  );
}

/* ------------------------------------------------------------------ the phone as the drone's onboard computer (sim/ station)
 * A mission sends every camera tile to a board and needs masks back. The app cannot take tiles in, so the phone joins
 * through its browser: the QR opens the station's /board page (?auto=1), which loads the same model and connects by
 * itself. Once this phone's IP shows up among the station's boards, missions are pointed at it. */
interface Health extends BoardsState { mission: string | null }
type StationBoard = { gone: boolean; join: string | null; mine: BoardsState["boards"][number] | null; active: boolean; flying: boolean };

/** Polls the ground station (independently of the app, which Android pauses while Chrome runs the board page) and, once
 *  this phone's IP has joined as a board, points missions at it (never during a flight). */
function useStationBoard(phoneUrl: string): StationBoard {
  const [h, setH] = useState<Health | null>(null);
  const [join, setJoin] = useState<string | null>(null);
  const [gone, setGone] = useState(false);
  const picked = useRef<string | null>(null);
  const ip = (() => { try { return new URL(phoneUrl).hostname; } catch { return ""; } })();

  useEffect(() => {
    let stop = false;
    api<{ station: { lan: string[]; port?: number } }>("/api/config")
      .then((c) => !stop && setJoin(boardJoinUrl(c.station.lan, c.station.port)))
      .catch(() => !stop && setGone(true));
    const poll = async () => {
      try { const r = await api<Health>("/api/health"); if (!stop) { setH(r); setGone(false); } }
      catch { if (!stop) setGone(true); }
      if (!stop) setTimeout(poll, 1500);
    };
    poll();
    return () => { stop = true; };
  }, []);

  const mine = h?.boards.find((b) => !b.is_reference && b.alive && b.ip === ip) ?? null;
  const active = !!mine && h?.active === mine.id;
  const flying = h?.mission === "running";

  useEffect(() => {
    if (!mine || active || flying || picked.current === mine.id) return;
    picked.current = mine.id;
    api("/api/boards/select", { id: mine.id }).catch(() => { picked.current = null; });
  }, [mine, active, flying]);

  return { gone, join, mine, active, flying };
}

function MissionLink({ sb, onMission }: { sb: StationBoard; onMission?: () => void }) {
  const { gone, join, mine, active, flying } = sb;
  if (gone) return null;   // no ground station here: nothing to join
  return (
    <div className="glass rounded-3xl p-4">
      <div className="flex items-center justify-between">
        <p className="hud text-mist">Drone mission</p>
        <span className={`hud flex items-center gap-1.5 text-[10px] ${active ? "text-leaf" : mine ? "text-sand" : "text-mist"}`}>
          <span className={`h-1.5 w-1.5 rounded-full ${active ? "animate-pulse bg-leaf" : mine ? "bg-sand" : "bg-mist"}`} />
          {active ? "Onboard computer" : mine ? (flying ? "Joined · after this flight" : "Joined · switching…") : "Not joined"}
        </span>
      </div>
      {mine ? (
        <div className="mt-3 space-y-1.5">
          <p className="text-sm">{active ? "This phone runs the drone's litter model in missions." : "This phone has joined the station."}</p>
          <p className="font-mono text-[11px] text-mist">{mine.backend ?? "browser"} · {mine.tiles} tiles · p50 {mine.lat_p50_ms != null ? `${mine.lat_p50_ms.toFixed(0)} ms` : "—"} per tile</p>
          {onMission && <button onClick={onMission} className="mt-2 rounded-full bg-foam px-3 py-1.5 text-xs font-medium text-abyss hover:bg-leaf">Open Mission →</button>}
        </div>
      ) : join ? (
        <div className="mt-3 space-y-2">
          <div className="flex items-start gap-3">
            <JoinQr url={join} size={104} />
            <p className="text-xs leading-snug text-mist">Scan with this phone to fly missions with it. The board page loads the model and joins by itself; missions switch to it automatically.</p>
          </div>
          <p className="text-[11px] leading-snug text-sand">Open the link in Chrome itself (“Open in Chrome”), not in the scanner&apos;s preview, and keep that page on screen: the preview closes and drops the board.</p>
          <p className="break-all font-mono text-[10px] text-mist">{join}</p>
        </div>
      ) : <p className="mt-3 text-sm text-mist">Reaching the ground station…</p>}
    </div>
  );
}
