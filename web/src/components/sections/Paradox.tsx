"use client";
import { useRef } from "react";
import { Scramble } from "../ui/Scramble";
import { motion, useScroll, useTransform } from "motion/react";
import { Reveal } from "../ui/Reveal";
import { Counter } from "../ui/Counter";
import { SplitText } from "../ui/SplitText";

export function Paradox({ deadShare, litterShare, tiles }: { deadShare: number; litterShare: number; tiles: number }) {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end start"] });
  const strike = useTransform(scrollYProgress, [0.25, 0.4], ["0%", "100%"]);
  const trashO = useTransform(scrollYProgress, [0.4, 0.48], [1, 0.25]);
  const armorY = useTransform(scrollYProgress, [0.38, 0.5], ["110%", "0%"]);
  const x1 = useTransform(scrollYProgress, [0, 1], ["5%", "-35%"]);
  const x2 = useTransform(scrollYProgress, [0, 1], ["-40%", "0%"]);
  return (
    <section ref={ref} id="paradox" className="relative overflow-hidden py-40">
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <Reveal><p className="hud text-shallow"><Scramble text="01 — The paradox" /></p></Reveal>
        <h2 className="mt-8 font-serif text-[13vw] leading-[0.85] tracking-[-0.03em] md:text-[9vw]">
          <span className="block">That brown pile</span>
          <span className="block">is not <span className="relative inline-block">
            <motion.span style={{ opacity: trashO }} className="italic text-deadleaf">trash.</motion.span>
            <motion.span style={{ width: strike }} className="absolute left-0 top-[55%] h-[0.06em] bg-human" />
          </span></span>
          <span className="block overflow-hidden pb-[0.14em]"><motion.span style={{ y: armorY }} className="block italic text-leaf">It&apos;s armor.</motion.span></span>
        </h2>
        <div className="mt-24 grid gap-6 md:grid-cols-3">
          {[
            { k: "Machines sieve blind", t: "Beach cleaners rake whole beaches — litter, sand and Posidonia banquettes together. Every pass carries away the shield that stops winter storms from eating the shore." },
            { k: "Plastic hides inside", t: "Waves wrap bottle caps, nets and film into the leaf banks. Remove the bank and you remove the beach; leave it and the plastic stays." },
            { k: "Rocks stay dirty", t: "Where machines can't drive — rocks, shallows, pile edges — nobody knows where to send people. So nobody goes." },
          ].map((c, i) => (
            <Reveal key={c.k} delay={i * 0.12}>
              <div className="group relative h-full overflow-hidden rounded-3xl border hairline p-8 transition-colors duration-700 hover:border-foam/30">
                <div className="absolute -right-20 -top-20 h-56 w-56 rounded-full bg-lagoon/20 blur-3xl transition-transform duration-1000 group-hover:scale-150" />
                <p className="hud text-mist">0{i + 1}</p>
                <h3 className="mt-6 font-serif text-3xl">{c.k}</h3>
                <p className="mt-4 text-foam/70">{c.t}</p>
              </div>
            </Reveal>
          ))}
        </div>
        <div className="mt-28 grid gap-10 border-t hairline pt-12 md:grid-cols-3">
          <Stat n={<Counter to={tiles} />} l="drone tiles of Tunisian beaches in the training set" />
          <Stat n={<Counter to={deadShare * 100} decimals={1} suffix="%" />} l="of the beach we labelled is dead Posidonia — the single biggest thing on it" />
          <Stat n={<Counter to={litterShare * 100} decimals={1} suffix="%" />} l="is litter. Clean the 5%, keep the 27%." />
        </div>
      </div>
      <div className="mt-32 space-y-2 font-serif text-[9vw] leading-none text-outline md:text-[6vw]">
        <motion.p style={{ x: x1 }} className="whitespace-nowrap">Sand · Rock · Plastic · Banquette · Meadow · Glass · Neptune balls · Rope ·</motion.p>
        <motion.p style={{ x: x2 }} className="whitespace-nowrap italic">Machine · Human · Protect · Recover · Machine · Human · Protect · Recover ·</motion.p>
      </div>
    </section>
  );
}

function Stat({ n, l }: { n: React.ReactNode; l: string }) {
  return (
    <Reveal>
      <p className="font-serif text-7xl md:text-8xl">{n}</p>
      <p className="mt-3 max-w-xs text-foam/65"><SplitText text={l} /></p>
    </Reveal>
  );
}
