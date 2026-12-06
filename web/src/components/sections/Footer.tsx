"use client";
import Link from "next/link";
import { useRef } from "react";
import { motion, useScroll, useTransform } from "motion/react";
import { LogoMark } from "../ui/Logo";
import { Magnetic } from "../ui/Magnetic";
import { Reveal } from "../ui/Reveal";

export function Limits() {
  const items = [
    ["Labels are ours", "Drone masks were made with SAM 2 + DINOv2 and checked by eye; satellite labels by clustering. A marine scientist should validate them."],
    ["No living meadow on drone", "The drone dataset is dry beach only, so living Posidonia comes from the satellite model."],
    ["Bare seabed is hard", "From orbit the model confuses bare seabed with meadow and deep water (IoU 0.25). We say so."],
    ["Rules, not magic", "Guard thresholds are set by hand and every decision says why — operators can override any cell."],
  ];
  return (
    <section className="py-32">
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <Reveal><p className="hud text-shallow">07 — What it can&apos;t do yet</p></Reveal>
        <div className="mt-10 grid gap-px overflow-hidden rounded-3xl border hairline bg-foam/10 md:grid-cols-4">
          {items.map(([t, d], i) => (
            <Reveal key={t} delay={i * 0.08} className="h-full bg-abyss">
              <div className="h-full p-8"><p className="font-serif text-2xl">{t}</p><p className="mt-3 text-sm text-foam/60">{d}</p></div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end end"] });
  const y = useTransform(scrollYProgress, [0, 1], ["40%", "0%"]);
  const wave = useTransform(scrollYProgress, [0, 1], [0, 1]);
  return (
    <footer ref={ref} className="relative overflow-hidden border-t hairline pt-32">
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <div className="flex flex-col items-start justify-between gap-12 md:flex-row md:items-end">
          <h2 className="max-w-3xl font-serif text-6xl leading-[0.92] md:text-8xl">See the coast <span className="italic text-leaf">the way it deserves.</span></h2>
          <Magnetic strength={0.5}>
            <Link href="/console" className="group relative flex h-44 w-44 items-center justify-center overflow-hidden rounded-full bg-leaf text-abyss">
              <span className="relative z-10 text-center font-medium">Open the<br />console →</span>
              <span className="absolute inset-0 scale-0 rounded-full bg-foam transition-transform duration-700 ease-[cubic-bezier(.16,1,.3,1)] group-hover:scale-100" />
            </Link>
          </Magnetic>
        </div>
        <svg viewBox="0 0 1200 60" className="mt-24 w-full" preserveAspectRatio="none">
          <motion.path d="M0 30 C 100 0, 200 60, 300 30 S 500 0, 600 30 S 800 60, 900 30 S 1100 0, 1200 30" fill="none" stroke="#3fd08a" strokeWidth="1.5" style={{ pathLength: wave }} />
        </svg>
      </div>
      <motion.div style={{ y }} className="relative mt-6 flex items-end justify-center gap-[2vw] px-4 pb-[5vw]">
        <LogoMark size={180} className="hidden w-[14vw] md:block" />
        <p className="font-serif text-[21vw] leading-[0.8] tracking-[-0.04em]"><span className="italic">Coast</span>Eye</p>
      </motion.div>
      <div className="mx-auto flex max-w-[1400px] flex-col justify-between gap-2 border-t hairline px-6 py-6 text-xs text-mist md:flex-row md:px-10">
        <span>GREENATHON 1.0 · Cleaner coasts · Tunisia</span>
        <span>Drone data: TUN-MED-MAR-UAV-LITTER (CC BY-NC 4.0, ENSIT–RIFTSI) · Satellite: Copernicus Sentinel-2</span>
      </div>
    </footer>
  );
}
