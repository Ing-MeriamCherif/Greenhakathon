"use client";
import { useMemo, useState } from "react";
import { Scramble } from "../ui/Scramble";
import { motion, AnimatePresence } from "motion/react";
import type { DroneFrame, GuardSummary } from "@/lib/types";
import { ACTIONS, KIND_NAMES } from "@/lib/data";
import { CellInspector, DroneViewer, ruleIndex, type Layers } from "../viewer/DroneViewer";
import { Reveal } from "../ui/Reveal";
import { Counter } from "../ui/Counter";

const CODE: { line: string; rule: number; tone?: keyof typeof ACTIONS }[] = [
  { line: "def decide(cell):", rule: -1 },
  { line: "  if cell.has('posidonia_live'):", rule: 0 },
  { line: "    return PROTECT   # living meadow", rule: 0, tone: "PROTECT" },
  { line: "  if cell.has('posidonia_dead'):", rule: 9 },
  { line: "    if cell.obstruction:", rule: 1 },
  { line: "      return RECOVER   # reuse it", rule: 1, tone: "RECOVER" },
  { line: "    if cell.litter_density > T:", rule: 2 },
  { line: "      return HUMAN     # pick plastic only", rule: 2, tone: "HUMAN" },
  { line: "    return PROTECT     # erosion shield", rule: 3, tone: "PROTECT" },
  { line: "  if cell.litter_count > 0:", rule: 8 },
  { line: "    if not on sand or near posidonia:", rule: 4 },
  { line: "      return HUMAN     # machines can't", rule: 4, tone: "HUMAN" },
  { line: "    return MACHINE     # open sand", rule: 5, tone: "MACHINE" },
  { line: "  return CLEAN", rule: 6 },
];

export function Guard({ frames, summary, featured }: { frames: DroneFrame[]; summary: GuardSummary; featured: string }) {
  const [idx, setIdx] = useState(() => Math.max(0, frames.findIndex((f) => f.id === featured)));
  const [hover, setHover] = useState<number | null>(null);
  const [layers, setLayers] = useState<Layers>({ coast: true, cells: true, litter: true });
  const frame = frames[idx];
  const cell = hover != null ? frame.cells[hover] : null;
  const r = ruleIndex(cell);
  const counts = useMemo(() => frame.cells.reduce<Record<string, number>>((a, c) => ((a[c.action] = (a[c.action] || 0) + 1), a), {}), [frame]);
  const isHit = (rule: number) => rule === r || (rule === 9 && r >= 1 && r <= 3) || (rule === 8 && (r === 4 || r === 5));

  return (
    <section id="guard" className="relative py-40">
      <div className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_top,rgba(18,122,122,0.18),transparent_60%)]" />
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <Reveal><p className="hud text-shallow"><Scramble text="04 — PosidoniaGuard" /></p></Reveal>
        <div className="mt-8 flex flex-col justify-between gap-8 md:flex-row md:items-end">
          <h2 className="max-w-4xl font-serif text-6xl leading-[0.92] md:text-8xl">Every square <span className="italic text-leaf">gets an order</span> — and a reason.</h2>
          <Reveal delay={0.15}><p className="max-w-sm text-foam/65">30 drone frames the models never trained on. Pick one, hover the grid, and watch the rule that fired light up.</p></Reveal>
        </div>

        <div className="mt-16 grid gap-8 lg:grid-cols-[1.25fr_1fr]">
          <div className="min-w-0">
            <DroneViewer frame={frame} layers={layers} hover={hover} onHover={setHover} />
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {(["coast", "litter", "cells"] as const).map((k) => (
                <button key={k} onClick={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}
                  className={`hud rounded-full border px-4 py-2 transition-all duration-500 ${layers[k] ? "border-leaf bg-leaf text-abyss" : "hairline text-mist hover:text-foam"}`}>
                  {k === "coast" ? "Coast map" : k === "litter" ? "Litter" : "Decisions"}
                </button>
              ))}
              <span className="hud ml-auto text-mist">{KIND_NAMES[frame.kind] ?? frame.kind} · frame {frame.id.slice(0, 3)}</span>
            </div>
            <div className="mt-6 flex gap-2 overflow-x-auto pb-3 [scrollbar-width:thin]" data-lenis-prevent>
              {frames.map((f, i) => (
                <button key={f.id} onClick={() => { setIdx(i); setHover(null); }} aria-label={`Frame ${f.id}`}
                  className={`relative h-16 w-16 shrink-0 overflow-hidden rounded-xl transition-all duration-500 ${i === idx ? "ring-2 ring-leaf" : "opacity-50 hover:opacity-100"}`}>
                  <img src={`/data/drone/${f.id}.jpg`} alt="" className="h-full w-full object-cover" loading="lazy" />
                </button>
              ))}
            </div>
          </div>

          <div className="flex min-w-0 flex-col gap-6">
            <div className="glass rounded-3xl p-6">
              <p className="hud mb-4 text-mist">Cell inspector</p>
              <div className="min-h-[190px]"><CellInspector cell={cell} /></div>
            </div>
            <div className="glass overflow-hidden rounded-3xl p-6 font-mono text-[13px] leading-7">
              <p className="hud mb-3 text-mist">posidonia_guard.py</p>
              {CODE.map((c, i) => {
                const hit = isHit(c.rule);
                return (
                  <motion.div key={i} className="relative -mx-2 whitespace-pre rounded px-2"
                    animate={{ backgroundColor: hit ? "rgba(233,242,238,0.08)" : "rgba(0,0,0,0)", color: hit ? (c.tone ? ACTIONS[c.tone].hex : "#e9f2ee") : c.tone ? "rgba(233,242,238,0.55)" : "rgba(159,184,182,0.6)" }}
                    transition={{ duration: 0.25 }}>
                    {hit && <motion.span layoutId="rule-bar" className="absolute -left-1 top-1 bottom-1 w-0.5 rounded bg-leaf" />}
                    {c.line}
                  </motion.div>
                );
              })}
            </div>
            <div className="grid grid-cols-4 gap-2">
              {(["MACHINE", "HUMAN", "PROTECT", "RECOVER"] as const).map((a) => (
                <div key={a} className="rounded-2xl border hairline p-3">
                  <span className="block h-1 w-6 rounded-full" style={{ background: ACTIONS[a].hex }} />
                  <AnimatePresence mode="popLayout"><motion.p key={`${frame.id}${a}`} initial={{ y: 12, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: -12, opacity: 0 }} className="mt-3 font-serif text-3xl">{counts[a] ?? 0}</motion.p></AnimatePresence>
                  <p className="hud mt-1 text-[9px] text-mist">{ACTIONS[a].label} cells</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-24 grid gap-10 border-t hairline pt-12 md:grid-cols-4">
          <Big v={<Counter to={summary.items} />} l={`litter items found in ${summary.images} test frames neither model ever saw (${summary.gt_items} in the ground truth)`} />
          <Big v={<Counter to={summary.actions_per_item.HUMAN} />} l="sent to human crews — machines would have missed or wrecked them" tone="text-human" />
          <Big v={<Counter to={summary.actions_per_item.MACHINE} />} l="left to the machine, on open sand only" tone="text-machine" />
          <Big v={<Counter to={summary.posidonia_protected_m2} decimals={1} suffix=" m²" />} l="of Posidonia banquette kept as a shield in these frames alone" tone="text-leaf" />
        </div>
      </div>
    </section>
  );
}

function Big({ v, l, tone = "" }: { v: React.ReactNode; l: string; tone?: string }) {
  return <Reveal><p className={`font-serif text-7xl ${tone}`}>{v}</p><p className="mt-3 max-w-[16rem] text-sm text-foam/60">{l}</p></Reveal>;
}
