"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { api, CLASS_COLORS, fmt, pct, stationBase } from "./station";
import { JoinQr, boardJoinUrl } from "../board/JoinQr";
import type { BoardInfo, BoardsState, CaptureInfo, LogLine, MapItem, MissionParams, Plan, Preflight, StationConfig, Summary, Telemetry, TileResult } from "./types";

export function Card({ title, right, children, className = "" }: { title: string; right?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section className={`glass rounded-2xl p-4 ${className}`}>
      <header className="mb-3 flex items-center justify-between gap-3">
        <h2 className="hud text-mist">{title}</h2>
        {right}
      </header>
      {children}
    </section>
  );
}

const Row = ({ k, v, tone }: { k: string; v: React.ReactNode; tone?: "warn" | "bad" | "ok" }) => (
  <div className="flex items-baseline justify-between gap-3 border-b hairline py-1.5 text-sm last:border-0">
    <span className="text-mist">{k}</span>
    <span className={`font-mono tabular-nums ${tone === "warn" ? "text-[#ffb02e]" : tone === "bad" ? "text-[#ff6b6b]" : tone === "ok" ? "text-leaf" : "text-foam"}`}>{v}</span>
  </div>
);

// ---------------------------------------------------------------------------------------------------------------- planner
function Slider({ label, value, min, max, step, unit, onChange, disabled, hint }: {
  label: string; value: number; min: number; max: number; step: number; unit?: string; onChange: (v: number) => void; disabled?: boolean; hint?: string;
}) {
  return (
    <label className="block py-1.5">
      <span className="flex justify-between text-xs"><span className="text-mist">{label}</span>
        <span className="font-mono text-foam">{value.toFixed(step < 1 ? (step < 0.1 ? 2 : 1) : 0)}{unit}</span></span>
      <input type="range" min={min} max={max} step={step} value={value} disabled={disabled} aria-label={label}
        onChange={(e) => onChange(Number(e.target.value))} className="mt-1 w-full accent-[#3fd08a]" />
      {hint && <span className="text-[11px] text-mist/80">{hint}</span>}
    </label>
  );
}

function Toggle<T extends string>({ label, value, options, onChange, disabled }: {
  label: string; value: T; options: [T, string][]; onChange: (v: T) => void; disabled?: boolean;
}) {
  return (
    <div className="py-1.5">
      <span className="text-xs text-mist">{label}</span>
      <div className="mt-1 flex rounded-full border hairline p-0.5">
        {options.map(([v, l]) => (
          <button key={v} type="button" disabled={disabled} onClick={() => onChange(v)}
            className={`flex-1 rounded-full px-2 py-1 text-xs transition-colors ${value === v ? "bg-foam text-abyss" : "text-mist hover:text-foam"}`}>{l}</button>
        ))}
      </div>
    </div>
  );
}

export function Planner({ cfg, running, activeBoard, preflight, onPlan }: {
  cfg: StationConfig; running: boolean; activeBoard: BoardInfo | null; preflight: Preflight | null; onPlan: (p: Plan | undefined) => void;
}) {
  const [p, setP] = useState<MissionParams>(cfg.defaults);
  const [plan, setPlan] = useState<Plan | undefined>();
  const [busy, setBusy] = useState<"" | "start" | "pre" | "abort">("");
  const [err, setErr] = useState<string | null>(null);
  const set = <K extends keyof MissionParams>(k: K, v: MissionParams[K]) => setP((o) => ({ ...o, [k]: v }));
  useEffect(() => {
    const id = setTimeout(() => {
      api<{ plan: Plan }>("/api/plan", p).then((r) => { setPlan(r.plan); onPlan(r.plan); }).catch((e: Error) => setErr(e.message));
    }, 150);
    return () => clearTimeout(id);
  }, [p, onPlan, activeBoard?.lat_p50_ms]);
  const run = async (what: "start" | "pre" | "abort") => {
    setBusy(what); setErr(null);
    try {
      if (what === "start") await api("/api/mission", p);
      else if (what === "pre") await api("/api/preflight", { n: 8 });
      else await api("/api/mission/abort", {});
    } catch (e) { setErr((e as Error).message); }
    setBusy("");
  };
  const lock = running;
  const maxV = plan?.board_max_speed_ms;
  const tooFast = maxV !== undefined && p.speed_ms > maxV;
  return (
    <Card title="Mission plan" right={<span className="hud text-[10px] text-mist">{cfg.field.width_m.toFixed(1)} × {cfg.field.height_m.toFixed(1)} m</span>}>
      <Slider label="Altitude" value={p.altitude_m} min={8} max={20} step={0.5} unit=" m" onChange={(v) => set("altitude_m", v)} disabled={lock}
        hint={`${((2 * p.altitude_m * Math.tan((cfg.camera.hfov_deg * Math.PI) / 360)) / cfg.camera.width_px * 1000).toFixed(1)} mm/px (the model was trained at about ${(cfg.field_gsd_m * 1000).toFixed(0)} mm/px, ${cfg.nominal_altitude_m.toFixed(1)} m)`} />
      <Slider label="Survey speed" value={p.speed_ms} min={0.5} max={12} step={0.5} unit=" m/s" onChange={(v) => set("speed_ms", v)} disabled={lock} />
      <div className="grid grid-cols-2 gap-x-3">
        <Slider label="Side overlap" value={p.side_overlap} min={0} max={0.6} step={0.05} onChange={(v) => set("side_overlap", v)} disabled={lock} />
        <Slider label="Front overlap" value={p.front_overlap} min={0} max={0.6} step={0.05} onChange={(v) => set("front_overlap", v)} disabled={lock} />
        <Slider label="Wind" value={p.wind_ms} min={0} max={10} step={0.5} unit=" m/s" onChange={(v) => set("wind_ms", v)} disabled={lock} />
        <Slider label="Gusts (1σ)" value={p.gust_ms} min={0} max={4} step={0.25} unit=" m/s" onChange={(v) => set("gust_ms", v)} disabled={lock} />
      </div>
      <Toggle label="Positioning" value={p.gnss} options={[["standard", "GNSS (±0.35 m)"], ["rtk", "RTK (±2 cm)"]]} onChange={(v) => set("gnss", v)} disabled={lock} />
      <Toggle label="When the board falls behind" value={p.policy} options={[["adaptive", "Slow down / hold"], ["drop", "Keep speed, drop photos"]]} onChange={(v) => set("policy", v)} disabled={lock} />
      <div className="grid grid-cols-2 gap-x-3">
        <Slider label="Onboard buffer" value={p.queue_captures} min={1} max={6} step={1} unit=" photos" onChange={(v) => set("queue_captures", v)} disabled={lock} />
        <Slider label="Time scale" value={p.time_scale} min={1} max={4} step={0.5} unit="×" onChange={(v) => set("time_scale", v)} disabled={lock}
          hint={p.time_scale > 1 ? "Faster than real time: the board gets proportionally less time." : "Real time."} />
      </div>
      <label className="flex items-center gap-2 py-1.5 text-xs text-mist">
        <input type="checkbox" checked={p.camera_realism} disabled={lock} onChange={(e) => set("camera_realism", e.target.checked)} className="accent-[#3fd08a]" />
        Camera realism (motion blur, exposure, sensor noise, JPEG)
      </label>

      {plan && (
        <div className="mt-3 rounded-xl border hairline p-3">
          <Row k="Lines × photos" v={`${plan.lines.length} × ${plan.lines[0]?.triggers.length ?? 0} = ${plan.captures}`} />
          <Row k="Tiles for the board" v={`${plan.tiles_total} (${plan.tiles_per_capture} per photo)`} />
          <Row k="Photo every" v={`${plan.trigger_spacing_m.toFixed(1)} m · ${plan.capture_interval_s.toFixed(2)} s`} />
          <Row k="Board must sustain" v={`${plan.required_tiles_per_s.toFixed(1)} tiles/s`} />
          <Row k="Flight" v={`${plan.path_length_m.toFixed(0)} m · ~${plan.est_duration_s.toFixed(0)} s`} />
          {maxV !== undefined && <Row k="Max speed this board sustains" v={`${maxV.toFixed(1)} m/s`} tone={tooFast ? "warn" : "ok"} />}
        </div>
      )}
      {tooFast && <p className="mt-2 text-xs text-[#ffb02e]">The board is slower than this speed needs: {p.policy === "adaptive" ? "the drone will slow down to " + maxV!.toFixed(1) + " m/s." : "photos will be dropped."}
        <button className="ml-1 underline" disabled={lock} onClick={() => set("speed_ms", Math.max(0.5, Math.floor(maxV! * 2) / 2))}>Use {Math.max(0.5, Math.floor(maxV! * 2) / 2).toFixed(1)} m/s</button></p>}

      <div className="mt-4 grid grid-cols-2 gap-2">
        <button onClick={() => run("pre")} disabled={!activeBoard || busy !== "" || running}
          className="rounded-full border hairline px-4 py-2.5 text-sm text-foam transition-colors hover:border-shallow disabled:opacity-40">
          {busy === "pre" ? "Benchmarking…" : "Preflight check"}
        </button>
        {running ? (
          <button onClick={() => run("abort")} disabled={busy !== ""} className="rounded-full bg-[#ff6b6b] px-4 py-2.5 text-sm font-medium text-abyss">Abort · return home</button>
        ) : (
          <button onClick={() => run("start")} disabled={!activeBoard || busy !== ""}
            className="rounded-full bg-leaf px-4 py-2.5 text-sm font-medium text-abyss transition-opacity disabled:opacity-40">
            {busy === "start" ? "Starting…" : "Take off"}
          </button>
        )}
      </div>
      {!activeBoard && <p className="mt-2 text-xs text-[#ffb02e]">Connect the board first (see the Board panel).</p>}
      {preflight && !preflight.error && (
        <p className="mt-2 text-xs text-mist">Preflight on {preflight.board.device?.name ?? "the board"}: {fmt(preflight.lat_p50_ms, 0)} ms per tile (p50), {fmt(preflight.lat_p95_ms, 0)} ms (p95), link {fmt(preflight.rtt_p50_ms, 0)} ms.</p>
      )}
      {err && <p className="mt-2 text-xs text-[#ff6b6b]">{err}</p>}
    </Card>
  );
}

// ---------------------------------------------------------------------------------------------------------------- board
export function BoardPanel({ cfg, boards, queue }: { cfg: StationConfig; boards: BoardsState; queue: number }) {
  const active = boards.boards.find((b) => b.id === boards.active) ?? null;
  const [err, setErr] = useState<string | null>(null);
  const select = (id: string | null) => api("/api/boards/select", { id }).then(() => setErr(null)).catch((e: Error) => setErr(e.message));
  const port = cfg.station.port ?? 8765;
  return (
    <Card title="Onboard computer (board in the loop)" right={
      <span className={`flex items-center gap-1.5 text-xs ${active ? (active.is_reference ? "text-[#ffb02e]" : "text-leaf") : "text-[#ff6b6b]"}`}>
        <span className={`h-2 w-2 rounded-full ${active ? (active.is_reference ? "bg-[#ffb02e]" : "bg-leaf animate-pulse") : "bg-[#ff6b6b]"}`} />
        {active ? (active.is_reference ? "Reference (not the board)" : "Connected") : "No board"}
      </span>}>
      {active ? (
        <div>
          <p className="text-sm text-foam">{active.device?.name ?? active.id}</p>
          <p className="text-xs text-mist">{active.backend}{active.device?.cores ? ` · ${active.device.cores} cores` : ""}{active.device?.memory_gb ? ` · ${active.device.memory_gb} GB` : active.device?.ram_mb ? ` · ${Math.round(active.device.ram_mb / 1024)} GB` : ""}</p>
          <div className="mt-2">
            <Row k="Model on the board" v={active.model_verified ? "same SHA-256 ✓" : active.model_ok ? "not verified" : "DIFFERENT"} tone={active.model_verified ? "ok" : active.model_ok ? "warn" : "bad"} />
            <Row k="Latency per tile p50 / p95" v={`${fmt(active.lat_p50_ms, 0)} / ${fmt(active.lat_p95_ms, 0)} ms`} />
            <Row k="Throughput" v={active.fps ? `${active.fps.toFixed(1)} tiles/s` : "—"} />
            <Row k="Link round trip p50" v={`${fmt(active.rtt_p50_ms, 0)} ms`} />
            <Row k="Tiles processed" v={active.tiles} />
            <Row k="Photos waiting on board" v={queue} tone={queue > 1 ? "warn" : undefined} />
            {typeof active.extra?.battery === "number" && <Row k="Phone battery" v={`${Math.round((active.extra.battery as number) * 100)} %${active.extra.charging ? " (charging)" : ""}`} />}
          </div>
          {active.is_reference && <p className="mt-2 text-xs text-[#ffb02e]">The ground station's own CPU runs the model. Use it to rehearse only; reports mark it as reference.</p>}
        </div>
      ) : (
        <div className="space-y-2 text-sm text-mist">
          <div className="flex items-center gap-3">
            <JoinQr url={boardJoinUrl(cfg.station.lan, port)} size={112} />
            <p>Scan with the phone (same Wi-Fi). Chrome opens the board page, loads the model and joins the station by itself; missions use it straight away.
              <span className="mt-1 block font-mono text-[11px] text-foam/80">{boardJoinUrl(cfg.station.lan, port)}</span></p>
          </div>
          <p>Faster, with threads: on the phone (USB debugging on), from the laptop:</p>
          <code className="block rounded-lg bg-abyss/70 px-3 py-2 font-mono text-xs text-foam">adb reverse tcp:{port} tcp:{port}</code>
          <p>then open <span className="font-mono text-foam">http://localhost:{port}/board/</span> in Chrome on the phone and tap <em>Start</em>.</p>
          {cfg.station.lan.length > 0 && <p className="text-xs">Same Wi-Fi without adb: http://{cfg.station.lan[0]}:{port}/board/ (single-threaded: the browser only allows threads on localhost or HTTPS).</p>}
        </div>
      )}
      <div className="mt-3 flex flex-wrap gap-1.5">
        <button onClick={() => select(null)} className={`rounded-full px-3 py-1 text-xs ${boards.selected === null ? "bg-foam text-abyss" : "border hairline text-mist"}`}>Auto: newest board</button>
        {boards.boards.filter((b) => !b.is_reference).map((b) => (
          <button key={b.id} onClick={() => select(b.id)} className={`rounded-full px-3 py-1 text-xs ${boards.selected === b.id ? "bg-foam text-abyss" : "border hairline text-mist"}`}>{b.device?.name ?? b.id}</button>
        ))}
        <button onClick={() => select("reference")} className={`rounded-full px-3 py-1 text-xs ${boards.selected === "reference" ? "bg-[#ffb02e] text-abyss" : "border hairline text-mist"}`}>Station reference</button>
      </div>
      {err && <p className="mt-2 text-xs text-[#ff6b6b]">{err}</p>}
    </Card>
  );
}

// ---------------------------------------------------------------------------------------------------------------- telemetry
const PHASE: Record<string, string> = { ground: "On the ground", climb: "Taking off", transit: "Transit", survey: "Surveying", descend: "Landing", landed: "Landed" };

export function TelemetryPanel({ t, captures, status }: { t: Telemetry | null; captures: CaptureInfo[]; status?: string }) {
  const n = (s: string) => captures.filter((c) => c.status === s).length;
  const bat = t?.battery_pct ?? 100;
  return (
    <Card title="Telemetry" right={<span className="hud text-[10px] text-mist">{status ?? "idle"}</span>}>
      <div className="grid grid-cols-3 gap-2 text-center">
        {[["Altitude", fmt(t?.pos[2], 1, " m")], ["Speed", fmt(t?.speed, 1, " m/s")], ["Time", t ? `${t.t.toFixed(0)} s` : "—"]].map(([k, v]) => (
          <div key={k} className="rounded-xl border hairline py-2"><p className="hud text-[9px] text-mist">{k}</p><p className="font-mono text-lg">{v}</p></div>
        ))}
      </div>
      <div className="mt-3">
        <div className="flex justify-between text-xs"><span className="text-mist">Battery</span><span className="font-mono">{bat.toFixed(1)} %</span></div>
        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-foam/10"><div className="h-full rounded-full transition-all" style={{ width: `${bat}%`, background: bat < 25 ? "#ff6b6b" : "#3fd08a" }} /></div>
      </div>
      <div className="mt-2">
        <Row k="Phase" v={t ? `${PHASE[t.phase] ?? t.phase}${t.rth ? " · RTH" : ""}${t.hold ? " · holding for the board" : ""}` : "—"} tone={t?.hold ? "warn" : undefined} />
        <Row k="Speed limit (board)" v={fmt(t?.speed_cap, 1, " m/s")} />
        <Row k="Wind" v={t ? `${Math.hypot(t.wind[0], t.wind[1]).toFixed(1)} m/s` : "—"} />
        <Row k="GNSS error (truth − estimate)" v={fmt(t?.gnss_err_m, 2, " m")} />
        <Row k="Cross-track error" v={fmt(t?.cross_track_m, 2, " m")} />
        <Row k="Distance flown" v={fmt(t?.dist_m, 0, " m")} />
        <Row k="Photos: done / queued / dropped" v={`${n("done")} / ${n("queued") + n("processing")} / ${n("dropped")}`} tone={n("dropped") ? "bad" : undefined} />
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------------------------------------------- camera
export function CameraFeed({ cfg, captures, tiles }: { cfg: StationConfig; captures: CaptureInfo[]; tiles: Record<number, TileResult[]> }) {
  const withThumb = captures.filter((c) => c.thumb);
  const processing = captures.find((c) => c.status === "processing" && c.thumb);
  const [pin, setPin] = useState<number | null>(null);
  const shown = (pin !== null ? captures.find((c) => c.seq === pin && c.thumb) : undefined) ?? processing ?? withThumb[withThumb.length - 1];
  const W = cfg.camera.width_px, H = cfg.camera.height_px, T = 640;
  const res = shown ? tiles[shown.seq] ?? [] : [];
  const done = new Set(res.map((r) => r.tile));
  const grid = useMemo(() => { const g: [number, number][] = []; for (let v = 0; v + T <= H; v += T) for (let u = 0; u + T <= W; u += T) g.push([u, v]); return g; }, [W, H]);
  return (
    <Card title="Drone camera → board" right={shown && <span className="hud text-[10px] text-mist">Photo {shown.seq + 1} · line {shown.line + 1} · {shown.status}</span>}>
      <div className="relative aspect-[2/1] overflow-hidden rounded-xl bg-abyss">
        {shown?.thumb ? (
          <>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={shown.thumb} alt={`Drone photo ${shown.seq + 1}`} className="absolute inset-0 h-full w-full object-cover" />
            <svg viewBox={`0 0 ${W} ${H}`} className="absolute inset-0 h-full w-full">
              {grid.map(([u, v], i) => (
                <rect key={i} x={u} y={v} width={T} height={T} fill={done.has(i) ? "rgba(63,208,138,0.08)" : shown.status === "processing" ? "rgba(2,16,21,0.35)" : "none"}
                  stroke={done.has(i) ? "rgba(63,208,138,0.6)" : "rgba(233,242,238,0.25)"} strokeWidth={4} />
              ))}
              {res.flatMap((r) => r.dets.map((d, k) => (
                <g key={`${r.tile}-${k}`}>
                  <rect x={r.u + d.b[0]} y={r.v + d.b[1]} width={d.b[2] - d.b[0]} height={d.b[3] - d.b[1]} fill="none" stroke={CLASS_COLORS[d.c]} strokeWidth={7} />
                  <text x={r.u + d.b[0]} y={r.v + d.b[1] - 12} fill={CLASS_COLORS[d.c]} fontSize={46} fontFamily="monospace">{cfg.names[d.c]} {d.s.toFixed(2)}</text>
                </g>
              )))}
            </svg>
          </>
        ) : <div className="absolute inset-0 grid place-items-center text-sm text-mist">No photo yet</div>}
      </div>
      {shown && (
        <p className="mt-2 text-xs text-mist">
          {res.length}/{shown.tiles ?? grid.length} tiles back · {shown.n_dets} detections
          {res.length > 0 && ` · board ${median(res.map((r) => r.ms.total ?? 0)).toFixed(0)} ms per tile (median)`}
          {shown.registration?.applied && ` · registered: ${Math.hypot(shown.registration.dx_m ?? 0, shown.registration.dy_m ?? 0).toFixed(2)} m, ${(shown.registration.dyaw_deg ?? 0).toFixed(2)}°`}
        </p>
      )}
      {withThumb.length > 1 && (
        <div className="mt-2 flex gap-1 overflow-x-auto pb-1">
          {withThumb.slice(-6).map((c) => (
            <button key={c.seq} onClick={() => setPin(pin === c.seq ? null : c.seq)} className={`relative h-10 w-20 shrink-0 overflow-hidden rounded ${pin === c.seq ? "ring-2 ring-leaf" : ""}`}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={c.thumb} alt="" className="h-full w-full object-cover" />
              <span className="absolute bottom-0 right-0 bg-abyss/80 px-1 font-mono text-[9px]">{c.seq + 1}</span>
            </button>
          ))}
        </div>
      )}
    </Card>
  );
}

const median = (v: number[]) => { const s = [...v].sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : 0; };

// ---------------------------------------------------------------------------------------------------------------- 2D map
export function MapView({ cfg, items, mosaic, captures, matched }: {
  cfg: StationConfig; items: MapItem[]; mosaic: string | null; captures: CaptureInfo[]; matched?: { tp: Set<number>; missed: Set<number> };
}) {
  const [gt, setGt] = useState(false);
  const [sel, setSel] = useState<MapItem | null>(null);
  const W = cfg.field.width_px, H = cfg.field.height_px, g = cfg.field.gsd_m;
  const bg = mosaic ?? `${stationBase()}/api/field/texture.jpg`;
  return (
    <Card title="Litter map (geo-referenced)" right={
      <label className="flex items-center gap-1.5 text-xs text-mist"><input type="checkbox" checked={gt} onChange={(e) => setGt(e.target.checked)} className="accent-[#3fd08a]" />Ground truth</label>}>
      <div className="relative overflow-hidden rounded-xl bg-abyss" style={{ aspectRatio: `${W} / ${H}` }}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={bg} alt="Survey mosaic" className={`absolute inset-0 h-full w-full ${mosaic ? "" : "opacity-40 grayscale"}`} />
        <svg viewBox={`0 0 ${W} ${H}`} className="absolute inset-0 h-full w-full">
          {captures.map((c) => (
            <polygon key={c.seq} points={c.footprint_est_m.map(([x, y]) => `${x / g},${y / g}`).join(" ")} fill="none"
              stroke={c.status === "dropped" ? "#ff6b6b" : "rgba(233,242,238,0.25)"} strokeWidth={6} strokeDasharray={c.status === "dropped" ? "30 20" : undefined} />
          ))}
          {gt && cfg.gt.map((o) => (
            <polygon key={o.id} points={o.poly.map(([x, y]) => `${x},${y}`).join(" ")} fill="none"
              stroke={matched?.missed.has(o.id) ? "#ff6b6b" : "#ffffff"} strokeWidth={matched?.missed.has(o.id) ? 9 : 5} />
          ))}
          {items.map((it) => (
            <polygon key={it.id} points={it.poly.map(([x, y]) => `${x},${y}`).join(" ")} onClick={() => setSel(it)}
              fill={`${CLASS_COLORS[it.cls]}55`} stroke={CLASS_COLORS[it.cls]} strokeWidth={matched && !matched.tp.has(it.id) ? 10 : 6}
              strokeDasharray={matched && !matched.tp.has(it.id) ? "18 10" : undefined} className="cursor-pointer" />
          ))}
        </svg>
      </div>
      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-mist">
        {cfg.names.map((n, i) => <span key={n} className="flex items-center gap-1"><span className="h-2 w-2 rounded-full" style={{ background: CLASS_COLORS[i] }} />{n}</span>)}
        {matched && <span>· dashed = no ground-truth match · red outline = missed</span>}
      </div>
      {sel && (
        <div className="mt-2 rounded-xl border hairline p-2 text-xs">
          <span style={{ color: CLASS_COLORS[sel.cls] }}>{sel.name}</span> · score {sel.score.toFixed(2)} · seen in {sel.views} photo{sel.views > 1 ? "s" : ""} ·
          {" "}{sel.lat.toFixed(6)}°N {sel.lon.toFixed(6)}°E · {(sel.area_m2 * 1e4).toFixed(0)} cm²
          <button className="ml-2 text-mist underline" onClick={() => setSel(null)}>close</button>
        </div>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------------------------------------------- report
export function Report({ s, missionId }: { s: Summary; missionId: string }) {
  const sc = s.score;
  const base = `${stationBase()}/api/runs/${missionId}`;
  const kpi: [string, string, string?][] = [
    ["Recall", pct(sc.recall), `${sc.tp} of ${sc.gt_in_processed_ground} items found`],
    ["Precision", pct(sc.precision), `${sc.fp} map items without a match`],
    ["F1", fmt(sc.f1, 3)],
    ["Class accuracy", pct(sc.class_accuracy), "of the found items"],
    ["Geolocation error", `${fmt(sc.geo_error_m.mean, 2)} m`, `p95 ${fmt(sc.geo_error_m.p95, 2)} m`],
    ["Ground processed", pct(s.coverage.processed), `${s.captures.dropped} photos dropped`],
    ["Board, per tile", `${fmt(s.board.tile_total_ms.p50, 0)} ms`, `p95 ${fmt(s.board.tile_total_ms.p95, 0)} ms`],
    ["Sustainable speed", `${fmt(s.board.sustainable_speed_ms, 1)} m/s`, "real time, no photo dropped"],
  ];
  return (
    <Card title={`Mission report · ${missionId}`} right={<span className={`hud text-[10px] ${s.status === "done" ? "text-leaf" : "text-[#ffb02e]"}`}>{s.status}</span>} className="col-span-full">
      {s.board.reference_only && (
        <p className="mb-3 rounded-xl border border-[#ffb02e]/50 bg-[#ffb02e]/10 p-3 text-sm text-[#ffb02e]">
          This run used the ground station's CPU (reference), not the board. Fly again with the phone connected for the official result.
        </p>
      )}
      <div className="grid grid-cols-2 gap-2 md:grid-cols-4 xl:grid-cols-8">
        {kpi.map(([k, v, sub]) => (
          <div key={k} className="rounded-xl border hairline p-3">
            <p className="hud text-[9px] text-mist">{k}</p><p className="mt-1 font-serif text-3xl">{v}</p>{sub && <p className="text-[11px] text-mist">{sub}</p>}
          </div>
        ))}
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <div className="overflow-x-auto lg:col-span-2">
          <table className="w-full text-left text-sm">
            <thead className="hud text-[10px] text-mist"><tr><th className="py-1">Class</th><th>Ground truth</th><th>Mapped</th><th>Found</th><th>Recall</th><th>Right class</th></tr></thead>
            <tbody>
              {Object.entries(sc.per_class).map(([n, r], i) => (
                <tr key={n} className="border-t hairline font-mono">
                  <td className="py-1 font-sans"><span className="mr-1.5 inline-block h-2 w-2 rounded-full" style={{ background: CLASS_COLORS[i] }} />{n}</td>
                  <td>{r.gt}</td><td>{r.mapped}</td><td>{r.found}</td><td>{pct(r.recall, 0)}</td><td>{pct(r.class_recall, 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="text-sm">
          <Row k="Flight" v={`${s.flight.duration_s.toFixed(0)} s · ${s.flight.distance_m.toFixed(0)} m`} />
          <Row k="Battery used" v={`${s.flight.battery_used_pct.toFixed(1)} %`} />
          <Row k="Photos done / dropped / post-flight" v={`${s.captures.done} / ${s.captures.dropped} / ${s.captures.post_flight}`} />
          <Row k="Photos co-registered" v={`${s.registration.applied} / ${s.registration.captures}${s.registration.mean_shift_m !== null ? ` (mean ${s.registration.mean_shift_m.toFixed(2)} m)` : ""}`} />
          <Row k="Match tolerance" v={`${sc.tolerance_m.toFixed(2)} m`} />
          <Row k="Board" v={s.board.used[0]?.device?.name ?? "—"} />
          <div className="mt-3 flex flex-wrap gap-1.5">
            {[["items.geojson", "GeoJSON"], ["items.csv", "CSV"], ["summary.json", "Summary"], ["mosaic.jpg", "Mosaic"], ["telemetry.jsonl", "Telemetry"]].map(([f, l]) => (
              <a key={f} href={`${base}/${f}`} download className="rounded-full border hairline px-3 py-1 text-xs text-foam hover:border-leaf">{l} ↓</a>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------------------------------------------- log + history
export function EventLog({ log }: { log: LogLine[] }) {
  const ref = useRef<HTMLDivElement>(null);
  const col = { info: "text-mist", warn: "text-[#ffb02e]", error: "text-[#ff6b6b]", ok: "text-leaf" };
  return (
    <Card title="Mission log">
      <div ref={ref} className="h-48 overflow-y-auto font-mono text-[11px] leading-5" data-lenis-prevent>
        {log.length === 0 && <p className="text-mist">Waiting for the station…</p>}
        {log.map((l, i) => (
          <p key={`${l.t}-${i}`} className={col[l.kind]}><span className="text-mist/60">{new Date(l.t).toLocaleTimeString()}</span> {l.text}</p>
        ))}
      </div>
    </Card>
  );
}

interface RunRow { id: string; status: string; score: { precision: number | null; recall: number | null; f1: number }; board: string | null; reference_only: boolean; params: MissionParams }

export function History({ refresh }: { refresh: string }) {
  const [runs, setRuns] = useState<RunRow[]>([]);
  useEffect(() => { api<RunRow[]>("/api/runs").then(setRuns).catch(() => setRuns([])); }, [refresh]);
  if (!runs.length) return null;
  return (
    <Card title="Previous missions" className="col-span-full">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="hud text-[10px] text-mist"><tr><th className="py-1">Mission</th><th>Board</th><th>Speed</th><th>GNSS</th><th>Policy</th><th>Recall</th><th>Precision</th><th>F1</th><th>Files</th></tr></thead>
          <tbody>
            {runs.map((r) => (
              <tr key={r.id} className="border-t hairline font-mono">
                <td className="py-1">{r.id}</td>
                <td className={`font-sans ${r.reference_only ? "text-[#ffb02e]" : ""}`}>{r.board ?? "—"}{r.reference_only ? " (reference)" : ""}</td>
                <td>{r.params.speed_ms} m/s</td><td>{r.params.gnss}</td><td>{r.params.policy}</td>
                <td>{pct(r.score.recall, 0)}</td><td>{pct(r.score.precision, 0)}</td><td>{fmt(r.score.f1, 3)}</td>
                <td className="font-sans">
                  <a className="underline" href={`${stationBase()}/api/runs/${r.id}/summary.json`}>summary</a>{" · "}
                  <a className="underline" href={`${stationBase()}/api/runs/${r.id}/items.geojson`}>geojson</a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
