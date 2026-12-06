"use client";
import { motion } from "motion/react";
import { Scramble } from "../ui/Scramble";
import { Reveal } from "../ui/Reveal";
import { SplitText } from "../ui/SplitText";

const PAYERS = [
  { who: "Hotels & resorts", what: "A clean beach that keeps its natural shield — and a dated, mapped proof of it for tour operators like TUI.", tag: "Subscription per km of shore" },
  { who: "Machine & robot makers", what: "Beach cleaners and robots are blind. We license the eyes: a map that says where to sieve and where to stop.", tag: "Per-unit vision license" },
  { who: "Posidonia buyers", what: "Piles that must move anyway are recovered clean — compost, insulation, buyers like NeptuTherm in Germany.", tag: "Share of recovered material" },
];
const INVESTORS = ["BlueInvest Africa (EU)", "Flat6Labs Tunis", "Blue-economy funds", "Impact investors", "Ocean-tech accelerators"];

export function Impact() {
  return (
    <section id="impact" className="relative overflow-hidden py-40">
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <Reveal><p className="hud text-shallow"><Scramble text="06 — Who pays for clean coasts" /></p></Reveal>
        <h2 className="mt-8 max-w-5xl font-serif text-6xl leading-[0.92] md:text-8xl">
          <SplitText text="Clean coasts are a" /> <SplitText text="business." className="italic text-sand" delay={0.2} />
        </h2>
        <div className="mt-20 divide-y divide-foam/10 border-y hairline">
          {PAYERS.map((p, i) => (
            <Reveal key={p.who} delay={i * 0.08}>
              <div className="group relative grid items-center gap-4 overflow-hidden py-10 md:grid-cols-[80px_1fr_1.4fr_auto]">
                <span className="absolute inset-0 -z-10 origin-left scale-x-0 bg-gradient-to-r from-lagoon/25 to-transparent transition-transform duration-700 ease-[cubic-bezier(.16,1,.3,1)] group-hover:scale-x-100" />
                <span className="font-mono text-sm text-mist">0{i + 1}</span>
                <span className="font-serif text-4xl transition-transform duration-700 group-hover:translate-x-3 md:text-5xl">{p.who}</span>
                <span className="text-foam/70">{p.what}</span>
                <span className="hud rounded-full border hairline px-4 py-2 text-shallow">{p.tag}</span>
              </div>
            </Reveal>
          ))}
        </div>
        <div className="mt-24 grid gap-10 md:grid-cols-2">
          <Reveal>
            <div className="glass h-full rounded-3xl p-10">
              <p className="hud text-mist">The precedent</p>
              <p className="mt-6 font-serif text-4xl leading-tight">Blue River gave farm machines eyes. <span className="italic text-leaf">John Deere bought it</span> and it became See & Spray — spraying only the weed, not the field.</p>
              <p className="mt-6 text-foam/65">CoastEye is See & Spray for the shoreline: clean only the litter, never the coast.</p>
            </div>
          </Reveal>
          <Reveal delay={0.12}>
            <div className="flex h-full flex-col justify-between rounded-3xl border hairline p-10">
              <p className="hud text-mist">Built for international capital</p>
              <p className="mt-6 font-serif text-4xl leading-tight">Investors already funding the blue economy in North Africa — not subsidies.</p>
              <div className="mt-8 flex flex-wrap gap-2">
                {INVESTORS.map((x) => <span key={x} className="rounded-full bg-foam/5 px-4 py-2 text-sm">{x}</span>)}
              </div>
            </div>
          </Reveal>
        </div>
      </div>
      <div className="mt-32 flex overflow-hidden border-y hairline py-6">
        <motion.div className="flex shrink-0 gap-16 pr-16 font-serif text-5xl italic text-foam/80" animate={{ x: ["0%", "-50%"] }} transition={{ duration: 30, repeat: Infinity, ease: "linear" }}>
          {[...Array(2)].flatMap((_, k) => ["the machine cleans the sand", "humans clean the rocks", "the Posidonia stays"].map((t) => (
            <span key={`${k}${t}`} className="flex items-center gap-16 whitespace-nowrap">{t}<span className="h-3 w-3 rotate-45 bg-leaf" /></span>
          )))}
        </motion.div>
      </div>
    </section>
  );
}
