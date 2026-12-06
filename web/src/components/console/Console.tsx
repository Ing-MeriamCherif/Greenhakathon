"use client";
import { useMemo, useState } from "react";
import { AnimatePresence, LayoutGroup, motion } from "motion/react";
import type { Action, CoastEyeData, DroneFrame, SatScene } from "@/lib/types";
import { ACTIONS, COAST, KIND_NAMES, SITE_NAMES, fmtCoord } from "@/lib/data";
import { CellInspector, DroneViewer, type Layers } from "../viewer/DroneViewer";
import { Compare } from "../ui/Compare";
import { Counter } from "../ui/Counter";
import { Live } from "./Live";
import { PhoneLive } from "./PhoneLive";
import { MissionTab } from "../mission/MissionTab";
import { GSD, download, pickCsv, picks, zonesGeojson } from "@/lib/exports";

const ACTS: Exclude<Action, "CLEAN">[] = ["MACHINE", "HUMAN", "PROTECT", "RECOVER"];

export function Console({ data }: { data: CoastEyeData }) {
  const [tab, setTab] = useState<"shore" | "seabed" | "live" | "mission">("shore");
  const totals = useMemo(() => {
    const t: Record<string, number> = {};
    data.drone.forEach((f) => picks(f).forEach((p) => (t[p.action] = (t[p.action] || 0) + 1)));
    return t;
  }, [data]);
  return (
    <main className="min-h-dvh px-4 pb-16 pt-28 md:px-8">
      <div className="mx-auto max-w-[1600px]">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <p className="hud text-shallow">Mission · Tunisian coast · test frames unseen by the models</p>
            <h1 className="mt-3 font-serif text-5xl md:text-7xl">Operator <span className="italic text-leaf">console</span></h1>
          </div>
          <LayoutGroup>
            <div className="glass flex rounded-full p-1">
              {(["shore", "seabed", "live", "mission"] as const).map((k) => (
                <button key={k} onClick={() => setTab(k)} className="relative rounded-full px-6 py-2.5 text-sm">
                  {tab === k && <motion.span layoutId="tab" className="absolute inset-0 rounded-full bg-foam" transition={{ type: "spring", stiffness: 380, damping: 32 }} />}
                  <span className={`relative z-10 transition-colors ${tab === k ? "text-abyss" : "text-mist"}`}>{k === "shore" ? "Shoreline · drone" : k === "seabed" ? "Seabed · satellite" : k === "mission" ? "Mission · sim" : <span className="flex items-center gap-2"><span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-human opacity-75" /><span className="relative inline-flex h-2 w-2 rounded-full bg-human" /></span>Live · board</span>}</span>
                </button>
              ))}
            </div>
          </LayoutGroup>
        </div>

        <div className="mt-8 grid grid-cols-2 gap-3 md:grid-cols-5">
          <Kpi l="Frames analysed" v={data.drone.length} />
          <Kpi l="Litter items" v={data.guard.items} />
          <Kpi l="To human crews" v={totals.HUMAN ?? 0} c={ACTIONS.HUMAN.hex} />
          <Kpi l="To the machine" v={totals.MACHINE ?? 0} c={ACTIONS.MACHINE.hex} />
          <Kpi l="Banquette protected" v={data.guard.posidonia_protected_m2} d={1} s=" m²" c={ACTIONS.PROTECT.hex} className="col-span-2 md:col-span-1" />
        </div>

        <AnimatePresence mode="wait">
          <motion.div key={tab} initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -24 }} transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}>
            {tab === "shore" ? <Shore frames={data.drone} featured={data.featured} /> : tab === "seabed" ? <Seabed sites={data.sat} /> : tab === "mission" ? <MissionTab /> : <LiveBoard frames={data.drone} onMission={() => setTab("mission")} />}
          </motion.div>
        </AnimatePresence>
      </div>
    </main>
  );
}

/** The live tab: the phone (CoastEye app) is the board we keep; the Pi edge server stays one click away. ?pi=… opens the Pi. */
function LiveBoard({ frames, onMission }: { frames: DroneFrame[]; onMission: () => void }) {
  const [kind, setKind] = useState<"phone" | "pi">(() => {
    if (typeof window === "undefined") return "phone";
    if (new URLSearchParams(window.location.search).get("pi")) return "pi";
    return window.localStorage.getItem("ce-board-kind") === "pi" ? "pi" : "phone";
  });
  const pick = (k: "phone" | "pi") => { window.localStorage.setItem("ce-board-kind", k); setKind(k); };
  return (
    <div className="mt-6">
      <div className="glass inline-flex rounded-full p-1">
        {(["phone", "pi"] as const).map((k) => (
          <button key={k} onClick={() => pick(k)} className={`hud rounded-full px-4 py-2 transition-colors ${kind === k ? "bg-foam text-abyss" : "text-mist hover:text-foam"}`}>
            {k === "phone" ? "Phone · CoastEye app" : "Raspberry Pi · edge server"}
          </button>
        ))}
      </div>
      {kind === "phone" ? <PhoneLive onMission={onMission} /> : <Live frames={frames} />}
    </div>
  );
}

function Kpi({ l, v, d = 0, s = "", c, className = "" }: { l: string; v: number; d?: number; s?: string; c?: string; className?: string }) {
  return (
    <div className={`glass rounded-2xl p-4 ${className}`}>
      <p className="hud flex items-center gap-2 text-[10px] text-mist">{c && <span className="h-1.5 w-1.5 rounded-full" style={{ background: c }} />}{l}</p>
      <p className="mt-2 font-serif text-4xl"><Counter to={v} decimals={d} suffix={s} duration={1.4} /></p>
    </div>
  );
}

function Shore({ frames, featured }: { frames: DroneFrame[]; featured: string }) {
  const [idx, setIdx] = useState(() => Math.max(0, frames.findIndex((f) => f.id === featured)));
  const [hover, setHover] = useState<number | null>(null);
  const [pinned, setPinned] = useState<number | null>(null);
  const [layers, setLayers] = useState<Layers>({ coast: true, cells: true, litter: true });
  const [filter, setFilter] = useState<Action | "ALL">("ALL");
  const f = frames[idx];
  const list = useMemo(() => picks(f), [f]);
  const shown = frames.map((x, i) => ({ x, i })).filter(({ x }) => filter === "ALL" || x.cells.some((c) => c.action === filter));
  const active = hover ?? pinned;
  const geojson = () => zonesGeojson(f);
  const csv = () => pickCsv(f);

  return (
    <div className="mt-6 grid gap-6 xl:grid-cols-[260px_1fr_380px]">
      {/* queue */}
      <aside className="glass flex max-h-[78vh] min-w-0 flex-col rounded-3xl p-4">
        <div className="flex items-center justify-between"><p className="hud text-mist">Frame queue</p><p className="hud text-mist">{shown.length}</p></div>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {(["ALL", ...ACTS] as const).map((a) => (
            <button key={a} onClick={() => setFilter(a)} className={`hud rounded-full px-2.5 py-1 text-[9px] transition-colors ${filter === a ? "bg-foam text-abyss" : "bg-foam/5 text-mist hover:text-foam"}`}>
              {a === "ALL" ? "All" : ACTIONS[a].label}
            </button>
          ))}
        </div>
        <div className="mt-3 -mr-2 flex-1 space-y-1.5 overflow-y-auto pr-2" data-lenis-prevent>
          <AnimatePresence initial={false}>
            {shown.map(({ x, i }) => {
              const n = x.cells.length;
              return (
                <motion.button layout key={x.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -10 }}
                  onClick={() => { setIdx(i); setPinned(null); }}
                  className={`flex w-full items-center gap-3 rounded-2xl p-2 text-left transition-colors ${i === idx ? "bg-foam/10" : "hover:bg-foam/5"}`}>
                  <img src={`/data/drone/${x.id}.jpg`} alt="" className="h-12 w-12 rounded-xl object-cover" loading="lazy" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm">{KIND_NAMES[x.kind] ?? x.kind} <span className="text-mist">#{x.id.slice(0, 3)}</span></span>
                    <span className="mt-1.5 flex h-1 overflow-hidden rounded-full bg-foam/10">
                      {ACTS.map((a) => { const k = x.cells.filter((c) => c.action === a).length; return k ? <span key={a} style={{ width: `${(k / n) * 100}%`, background: ACTIONS[a].hex }} /> : null; })}
                    </span>
                  </span>
                  <span className="font-mono text-xs text-mist">{x.litter.length}</span>
                </motion.button>
              );
            })}
          </AnimatePresence>
        </div>
      </aside>

      {/* viewer */}
      <section className="min-w-0">
        <div className="relative" onClick={() => setPinned(hover)}>
          <DroneViewer frame={f} layers={layers} hover={active} onHover={setHover} />
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {(["coast", "litter", "gt", "cells"] as const).map((k) => (
            <button key={k} onClick={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}
              className={`hud rounded-full border px-4 py-2 transition-all duration-500 ${layers[k] ? "border-leaf bg-leaf text-abyss" : "hairline text-mist hover:text-foam"}`}>
              {k === "coast" ? "Coast map" : k === "litter" ? "Litter · model" : k === "gt" ? "Ground truth" : "Decisions"}
            </button>
          ))}
          <span className="hud ml-auto text-mist">{(f.w * GSD).toFixed(2)} × {(f.h * GSD).toFixed(2)} m · 25.6 cm cells · click a cell to pin</span>
        </div>
        <div className="mt-4 grid grid-cols-3 gap-2 md:grid-cols-6">
          {(Object.keys(COAST) as (keyof typeof COAST)[]).map((k) => (
            <div key={k} className="rounded-xl border hairline p-2.5">
              <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm" style={{ background: COAST[k].hex }} /><span className="hud text-[9px] text-mist">{COAST[k].label}</span></span>
              <p className="mt-1 font-mono text-sm tabular-nums">{(f.coast[k] * 100).toFixed(1)}%</p>
            </div>
          ))}
        </div>
      </section>

      {/* inspector + pick list */}
      <aside className="flex min-w-0 flex-col gap-6">
        <div className="glass rounded-3xl p-6">
          <p className="hud mb-4 text-mist">{pinned != null && hover == null ? "Pinned cell" : "Cell inspector"}</p>
          <div className="min-h-[180px]"><CellInspector cell={active != null ? f.cells[active] : null} /></div>
        </div>
        <div className="glass flex flex-col rounded-3xl p-6">
          <div className="flex items-center justify-between"><p className="hud text-mist">Pick list · this frame</p><p className="font-mono text-xs text-mist">{list.length} items</p></div>
          <div className="mt-4 max-h-[280px] space-y-1 overflow-y-auto" data-lenis-prevent>
            <AnimatePresence mode="popLayout">
              {list.map((p) => (
                <motion.div key={`${f.id}${p.i}`} layout initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ delay: p.i * 0.03 }}
                  className="grid grid-cols-[24px_1fr_auto_auto] items-center gap-3 rounded-xl px-2 py-2 hover:bg-foam/5">
                  <span className="font-mono text-xs text-mist">{p.i}</span>
                  <span className="text-sm">{p.cls}</span>
                  <span className="font-mono text-[11px] text-mist">{p.x.toFixed(2)}, {p.y.toFixed(2)} m</span>
                  <span className="hud rounded-full px-2 py-0.5 text-[9px]" style={{ background: `${ACTIONS[p.action].hex}22`, color: ACTIONS[p.action].hex }}>{ACTIONS[p.action].label}</span>
                </motion.div>
              ))}
            </AnimatePresence>
            {!list.length && <p className="text-sm text-mist">No litter in this frame.</p>}
          </div>
          <div className="mt-5 grid grid-cols-2 gap-2">
            <button onClick={() => download(`coasteye_${f.id}_zones.geojson`, geojson(), "application/geo+json")} className="rounded-full bg-foam px-4 py-2.5 text-sm font-medium text-abyss transition-colors hover:bg-leaf">Export GeoJSON</button>
            <button onClick={() => download(`coasteye_${f.id}_picklist.csv`, csv(), "text/csv")} className="rounded-full border hairline px-4 py-2.5 text-sm transition-colors hover:border-foam/40">Pick list CSV</button>
          </div>
        </div>
      </aside>
    </div>
  );
}

function Seabed({ sites }: { sites: SatScene[] }) {
  const sorted = [...sites].sort((a, b) => b.km2.meadow - a.km2.meadow);
  const [sel, setSel] = useState(0);
  const s = sorted[sel];
  const parts = [
    { k: "meadow", l: "Living meadow", c: "#3ce68c", v: s.km2.meadow },
    { k: "bare", l: "Bare seabed", c: "#fadc96", v: s.km2.bare_seabed },
    { k: "deep", l: "Deep / turbid", c: "#1f5fa0", v: s.km2.deep_or_turbid },
    { k: "land", l: "Land", c: "#80848a", v: s.km2.land },
  ];
  const tot = parts.reduce((a, p) => a + p.v, 0);
  let acc = 0;
  return (
    <div className="mt-6 grid gap-6 xl:grid-cols-[300px_1fr_340px]">
      <aside className="glass rounded-3xl p-4">
        <p className="hud text-mist">Sites · ranked by meadow</p>
        <div className="mt-3 space-y-1">
          {sorted.map((x, i) => (
            <button key={x.id} onClick={() => setSel(i)} className={`relative flex w-full items-center justify-between rounded-2xl px-4 py-3 text-left transition-colors ${i === sel ? "" : "hover:bg-foam/5"}`}>
              {i === sel && <motion.span layoutId="site-bg" className="absolute inset-0 rounded-2xl bg-foam/10" />}
              <span className="relative font-serif text-xl">{SITE_NAMES[x.id]}</span>
              <span className="relative font-mono text-xs text-leaf">{x.km2.meadow.toFixed(1)} km²</span>
            </button>
          ))}
        </div>
      </aside>
      <section>
        <Compare id={s.id} base={`/data/sat/${s.id}.jpg`} overlay={`/data/sat/${s.id}_meadow.png`} />
        <p className="hud mt-4 text-mist">{SITE_NAMES[s.id]} · {fmtCoord((s.bbox[1] + s.bbox[3]) / 2, (s.bbox[0] + s.bbox[2]) / 2)} · Sentinel-2 L2A {s.date} · {s.w}×{s.h} px @ 10 m</p>
      </section>
      <aside className="glass rounded-3xl p-6">
        <p className="hud text-mist">Frame composition</p>
        <svg viewBox="0 0 120 120" className="mx-auto mt-6 w-52 -rotate-90">
          {parts.map((p) => {
            const len = (p.v / tot) * 314.16, off = acc; acc += len;
            return <motion.circle key={`${s.id}${p.k}`} cx="60" cy="60" r="50" fill="none" stroke={p.c} strokeWidth="14" strokeDasharray={`${len} ${314.16 - len}`}
              initial={{ strokeDashoffset: -off + len, opacity: 0 }} animate={{ strokeDashoffset: -off, opacity: 1 }} transition={{ duration: 1, ease: [0.16, 1, 0.3, 1] }} />;
          })}
        </svg>
        <p className="-mt-32 mb-24 text-center font-serif text-4xl text-leaf">{((s.km2.meadow / tot) * 100).toFixed(0)}%</p>
        <div className="space-y-3">
          {parts.map((p) => (
            <div key={p.k} className="flex items-center justify-between text-sm">
              <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: p.c }} />{p.l}</span>
              <span className="font-mono tabular-nums text-mist">{p.v.toFixed(1)} km²</span>
            </div>
          ))}
        </div>
        <p className="mt-6 border-t hairline pt-4 text-xs text-mist">Model estimate inside the satellite frame. Meadow = dark vegetated seabed 0–15 m; validate with field surveys before regulation-grade use.</p>
      </aside>
    </div>
  );
}
