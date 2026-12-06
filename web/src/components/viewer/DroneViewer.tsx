"use client";
import type { ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { Cell, DroneFrame } from "@/lib/types";
import { ACTIONS, COAST } from "@/lib/data";

export interface Layers { coast: boolean; cells: boolean; litter: boolean; gt?: boolean }

export function DroneViewer({ frame, layers, hover, onHover, coastReveal = 1, className = "", cellsDelay = 0, src, coastSrc, live = false, children }: {
  frame: DroneFrame; layers: Layers; hover?: number | null; onHover?: (i: number | null) => void;
  coastReveal?: number; className?: string; cellsDelay?: number;
  /** live mode: images from the Pi, no per-frame entrance animation */
  src?: string; coastSrc?: string; live?: boolean; children?: ReactNode;
}) {
  return (
    <div className={`relative aspect-square w-full overflow-hidden rounded-[22px] bg-deep ${className}`} data-cursor="scan" data-cursor-label="Inspect cell">
      <AnimatePresence mode="popLayout">
        <motion.div key={live ? "live" : frame.id} className="absolute inset-0"
          initial={{ opacity: 0, scale: 1.08, filter: "blur(12px)" }} animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
          exit={{ opacity: 0, scale: 0.97, filter: "blur(8px)" }} transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}>
          <img src={src ?? `/data/drone/${frame.id}.jpg`} alt={`Drone frame ${frame.id}`} className="absolute inset-0 h-full w-full object-cover" draggable={false} />
          <motion.img src={coastSrc ?? `/data/drone/${frame.id}_coast.png`} alt="" aria-hidden draggable={false}
            className="absolute inset-0 h-full w-full object-cover"
            animate={{ opacity: layers.coast ? 0.5 : 0, clipPath: `inset(0 ${(1 - coastReveal) * 100}% 0 0)` }}
            transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }} />
          <svg viewBox="0 0 1 1" preserveAspectRatio="none" className="absolute inset-0 h-full w-full">
            {frame.cells.map((c, i) => <CellRect key={i} c={c} i={i} show={layers.cells} hover={hover === i} onHover={onHover} delay={cellsDelay} live={live} />)}
            {layers.gt && frame.gt?.map((l, i) => (
              <polygon key={`gt${i}`} points={l.poly.map((p) => p.join(",")).join(" ")} fill="none" stroke="#3fd08a"
                vectorEffect="non-scaling-stroke" style={{ strokeWidth: 2, strokeDasharray: "5 4" }} className="pointer-events-none" />
            ))}
            {frame.litter.map((l, i) => live ? (
              <polygon key={i} points={l.poly.map((p) => p.join(",")).join(" ")} fill="rgba(255,60,60,0.14)" stroke="#ff4b4b"
                vectorEffect="non-scaling-stroke" style={{ strokeWidth: 2, opacity: layers.litter ? 1 : 0, transition: "opacity .3s" }} className="pointer-events-none" />
            ) : (
              <motion.polygon key={i} points={l.poly.map((p) => p.join(",")).join(" ")} fill="rgba(255,60,60,0.12)" stroke="#ff4b4b"
                strokeWidth={0.004} vectorEffect="non-scaling-stroke" style={{ strokeWidth: 2 }}
                initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: layers.litter ? 1 : 0, opacity: layers.litter ? 1 : 0 }}
                transition={{ duration: 1.2, delay: 0.25 + i * 0.05, ease: [0.65, 0, 0.35, 1] }} className="pointer-events-none" />
            ))}
          </svg>
        </motion.div>
      </AnimatePresence>
      {children}
      <div className="pointer-events-none absolute inset-0 scanlines opacity-40" />
      <div className="pointer-events-none absolute inset-0 rounded-[22px] ring-1 ring-inset ring-foam/10" />
      <Corners />
    </div>
  );
}

function CellRect({ c, i, show, hover, onHover, delay, live }: { c: Cell; i: number; show: boolean; hover: boolean; onHover?: (i: number | null) => void; delay: number; live?: boolean }) {
  const [x0, y0, x1, y1] = c.box;
  const col = ACTIONS[c.action].hex;
  const active = c.action !== "CLEAN";
  return (
    <motion.rect x={x0} y={y0} width={x1 - x0} height={y1 - y0}
      fill={active ? col : "rgba(233,242,238,0.0)"} stroke={active ? col : "rgba(233,242,238,0.18)"}
      vectorEffect="non-scaling-stroke" style={{ strokeWidth: hover ? 3 : active ? 1.5 : 0.6 }}
      initial={{ opacity: 0 }}
      animate={{ opacity: show ? (hover ? 1 : 1) : 0, fillOpacity: active ? (hover ? 0.55 : 0.28) : hover ? 0.12 : 0 }}
      transition={live ? { duration: 0.25 } : { duration: 0.5, delay: show ? delay + ((i * 7) % 16) * 0.035 : 0 }}
      onPointerEnter={() => onHover?.(i)} onPointerLeave={() => onHover?.(null)} />
  );
}

function Corners() {
  const k = "pointer-events-none absolute h-5 w-5 border-foam/70";
  return (<>
    <span className={`${k} left-3 top-3 border-l border-t`} /><span className={`${k} right-3 top-3 border-r border-t`} />
    <span className={`${k} bottom-3 left-3 border-b border-l`} /><span className={`${k} bottom-3 right-3 border-b border-r`} />
  </>);
}

export function CellInspector({ cell }: { cell: Cell | null }) {
  return (
    <AnimatePresence mode="wait">
      {cell ? (
        <motion.div key={cell.box.join()} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.35 }}>
          <div className="flex items-center gap-3">
            <span className="h-3 w-3 rounded-sm" style={{ background: ACTIONS[cell.action].hex === "#000000" ? "#e9f2ee33" : ACTIONS[cell.action].hex }} />
            <span className="font-serif text-3xl">{ACTIONS[cell.action].label}</span>
            {cell.n > 0 && <span className="hud rounded-full bg-human/15 px-2 py-1 text-human">{cell.n} item{cell.n > 1 ? "s" : ""}</span>}
          </div>
          <p className="mt-2 text-sm text-foam/75">{cell.reason}</p>
          <div className="mt-4 space-y-1.5">
            {(Object.keys(COAST) as (keyof typeof COAST)[]).filter((k) => cell.frac[k] > 0.005).sort((a, b) => cell.frac[b] - cell.frac[a]).map((k) => (
              <div key={k} className="flex items-center gap-3">
                <span className="hud w-36 shrink-0 text-mist">{COAST[k].label}</span>
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-foam/10">
                  <motion.div className="h-full rounded-full" style={{ background: COAST[k].hex }} initial={{ width: 0 }} animate={{ width: `${cell.frac[k] * 100}%` }} transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }} />
                </div>
                <span className="w-10 text-right font-mono text-xs tabular-nums text-foam/80">{Math.round(cell.frac[k] * 100)}%</span>
              </div>
            ))}
          </div>
        </motion.div>
      ) : (
        <motion.p key="none" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-sm text-mist">
          Hover a cell on the image to see what CoastEye sees there — and why it decided what it decided.
        </motion.p>
      )}
    </AnimatePresence>
  );
}

/** which line of decide() fired, for highlighting the code */
export function ruleIndex(c: Cell | null): number {
  if (!c) return -1;
  const r = c.reason;
  if (r.startsWith("living meadow")) return 0;
  if (r.startsWith("dead pile blocking")) return 1;
  if (r.startsWith("plastic trapped")) return 2;
  if (r.startsWith("clean dead pile")) return 3;
  if (r.includes("machines cannot")) return 4;
  if (r.startsWith("litter on open sand")) return 5;
  return 6;
}
