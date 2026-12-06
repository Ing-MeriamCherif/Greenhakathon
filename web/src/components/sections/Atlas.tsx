"use client";
import { useState } from "react";
import { Scramble } from "../ui/Scramble";
import { motion } from "motion/react";
import type { SatScene } from "@/lib/types";
import { SITE_NAMES, fmtCoord } from "@/lib/data";
import { Compare } from "../ui/Compare";
import { Reveal } from "../ui/Reveal";

export function Atlas({ sites }: { sites: SatScene[] }) {
  const sorted = [...sites].sort((a, b) => b.bbox[1] - a.bbox[1]); // north -> south
  const [sel, setSel] = useState(sorted.findIndex((s) => s.id === "kerkennah"));
  const s = sorted[sel];
  const max = Math.max(...sites.map((x) => x.km2.meadow));
  const lon = (v: number) => ((v - 10.4) / (11.45 - 10.4)) * 100, lat = (v: number) => (1 - (v - 33.35) / (37.0 - 33.35)) * 100;
  return (
    <section id="atlas" className="relative py-40">
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <Reveal><p className="hud text-shallow"><Scramble text="05 — Meadow atlas" /></p></Reveal>
        <div className="mt-8 flex flex-col justify-between gap-8 md:flex-row md:items-end">
          <h2 className="max-w-4xl font-serif text-6xl leading-[0.92] md:text-8xl">Eight coasts.<br /><span className="italic text-mist">Mapped from orbit.</span></h2>
          <Reveal delay={0.15}><p className="max-w-sm text-foam/65">Before anyone touches a beach, CoastEye knows where the living meadow is offshore. Drag across the image to see what the satellite model sees.</p></Reveal>
        </div>
        <div className="mt-16 grid gap-8 lg:grid-cols-[1.4fr_1fr]">
          <div>
            <Compare id={s.id} base={`/data/sat/${s.id}.jpg`} overlay={`/data/sat/${s.id}_meadow.png`} />
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="font-serif text-4xl">{SITE_NAMES[s.id]}</p>
              <p className="hud text-mist">{fmtCoord((s.bbox[1] + s.bbox[3]) / 2, (s.bbox[0] + s.bbox[2]) / 2)} · {s.date} · 10 m/px</p>
            </div>
          </div>
          <div className="grid grid-cols-[120px_1fr] gap-6">
            {/* coordinate chart: the coast emerges from the sites themselves */}
            <div className="relative h-full min-h-[420px] rounded-2xl border hairline">
              {[34, 35, 36].map((l) => <div key={l} className="absolute inset-x-0 border-t border-dashed border-foam/10" style={{ top: `${lat(l)}%` }}><span className="hud absolute -top-4 left-1 text-[9px] text-mist">{l}°N</span></div>)}
              {sorted.map((x, i) => {
                const cx = lon((x.bbox[0] + x.bbox[2]) / 2), cy = lat((x.bbox[1] + x.bbox[3]) / 2);
                return (
                  <button key={x.id} onClick={() => setSel(i)} aria-label={SITE_NAMES[x.id]} className="absolute -translate-x-1/2 -translate-y-1/2" style={{ left: `${cx}%`, top: `${cy}%` }}>
                    {i === sel && <motion.span layoutId="site-ring" className="absolute -inset-3 rounded-full border border-leaf" />}
                    <span className="block rounded-full bg-leaf" style={{ width: 6 + (x.km2.meadow / max) * 14, height: 6 + (x.km2.meadow / max) * 14, opacity: 0.35 + (x.km2.meadow / max) * 0.65 }} />
                  </button>
                );
              })}
            </div>
            <div className="flex flex-col justify-between">
              {sorted.map((x, i) => (
                <button key={x.id} onClick={() => setSel(i)} className={`group flex flex-col gap-1.5 border-b hairline py-2.5 text-left transition-colors ${i === sel ? "text-foam" : "text-mist hover:text-foam"}`}>
                  <span className="flex items-baseline justify-between"><span className="font-serif text-2xl">{SITE_NAMES[x.id]}</span><span className="font-mono text-xs tabular-nums">{x.km2.meadow.toFixed(1)} km²</span></span>
                  <span className="h-1 w-full overflow-hidden rounded-full bg-foam/10">
                    <motion.span className="block h-full rounded-full bg-leaf" initial={{ width: 0 }} whileInView={{ width: `${(x.km2.meadow / max) * 100}%` }} viewport={{ once: true }} transition={{ duration: 1.4, delay: i * 0.06, ease: [0.16, 1, 0.3, 1] }} />
                  </span>
                </button>
              ))}
              <p className="hud pt-3 text-[9px] leading-relaxed text-mist">Meadow area inside each satellite frame · model estimate, not a survey. Dark seabed 0–15 m may include other seagrasses.</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
