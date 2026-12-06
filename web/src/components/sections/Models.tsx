"use client";
import { motion } from "motion/react";
import { Scramble } from "../ui/Scramble";
import type { Metrics } from "@/lib/types";
import { Reveal } from "../ui/Reveal";
import { Tilt } from "../ui/Tilt";
import { Counter } from "../ui/Counter";

export function Models({ m, sample, chip }: { m: Metrics; sample: string; chip: string }) {
  const cards = [
    { n: "A", name: "Litter detector", arch: "YOLO26s-seg · 7 classes", challenge: "SmallTrash-Net", metric: { v: m.litter.mask_mAP50 * 100, l: `mask mAP50 on ${m.litter.images.test} unseen test tiles`, d: 1 } as null | { v: number; l: string; d?: number },
      note: `At the live threshold: precision ${Math.round(m.litter.operating_point.precision * 100)}%, recall ${Math.round(m.litter.operating_point.recall * 100)}%, right class ${Math.round(m.litter.operating_point.class_accuracy_on_matches * 100)}%. Glass ${(m.litter.mask_mAP50_95_per_class.Glass * 100).toFixed(0)} · metal ${(m.litter.mask_mAP50_95_per_class.Metal * 100).toFixed(0)} · plastic ${(m.litter.mask_mAP50_95_per_class.Plastic * 100).toFixed(0)} mAP50-95. Trained on ${m.litter.images.train.toLocaleString("en")} Tunisian beach tiles.`,
      visual: <img src={`/data/drone/${sample}.jpg`} alt="" className="h-full w-full object-cover" /> },
    { n: "B", name: "Coast segmentation", arch: "Frozen DINOv2-S/14 + conv head", challenge: "Coastal-FoundationSeg", metric: { v: m.coast.val_mIoU_present_classes * 100, l: "mIoU on held-out frames", d: 1 },
      note: `Dead Posidonia IoU ${(m.coast.IoU.posidonia_dead! * 100).toFixed(1)} · sand ${(m.coast.IoU.sand! * 100).toFixed(1)} · rock ${(m.coast.IoU.rock! * 100).toFixed(1)}. Labels made with SAM 2 and checked by hand.`,
      visual: <div className="relative h-full w-full"><img src={`/data/drone/${sample}.jpg`} alt="" className="absolute inset-0 h-full w-full object-cover" /><img src={`/data/drone/${sample}_coast.png`} alt="" className="absolute inset-0 h-full w-full object-cover opacity-55" /></div> },
    { n: "C", name: "Meadow mapper", arch: "U-Net · Sentinel-2 B2 B3 B4 B8", challenge: "PosidoniaGuard · from space", metric: { v: m.meadow.IoU.meadow * 100, l: "meadow IoU on unseen scenes", d: 1 },
      note: `Scene-split validation: the ${m.meadow.val_chips} test chips come from dates and places the model never saw. Free data, every 5 days.`,
      visual: <div className="relative h-full w-full"><img src={`/data/sat/${chip}.jpg`} alt="" className="absolute inset-0 h-full w-full object-cover" /><img src={`/data/sat/${chip}_meadow.png`} alt="" className="absolute inset-0 h-full w-full object-cover" /></div> },
    { n: "D", name: "PosidoniaGuard", arch: "Explainable rules on top", challenge: "PosidoniaGuard", metric: null,
      note: "Each grid cell gets one order and a sentence explaining why. No black box between a protected meadow and a bulldozer.",
      visual: <pre className="h-full w-full overflow-hidden bg-abyss px-6 pb-4 pt-16 font-mono text-[11px] leading-relaxed text-leaf/80">{`if live meadow   → PROTECT
if dead pile:
  obstruction   → RECOVER
  plastic in it → HUMAN
  else          → PROTECT
if litter:
  not on sand   → HUMAN
  open sand     → MACHINE`}</pre> },
  ];
  return (
    <section id="models" className="relative py-40">
      <div className="mx-auto max-w-[1400px] px-6 md:px-10">
        <div className="flex flex-col justify-between gap-8 md:flex-row md:items-end">
          <div>
            <Reveal><p className="hud text-shallow"><Scramble text="03 — Three challenges, one system" /></p></Reveal>
            <h2 className="mt-8 max-w-4xl font-serif text-6xl leading-[0.92] md:text-8xl">Three eyes.<br /><span className="italic text-mist">One decision.</span></h2>
          </div>
          <Reveal delay={0.2}><p className="max-w-sm text-foam/65">We didn&apos;t pick one of the three Greenathon challenges. We wired all three together, because a litter detector alone sends a bulldozer into a meadow.</p></Reveal>
        </div>

        <div className="relative mt-20">
          <svg className="pointer-events-none absolute left-0 right-0 top-[120px] hidden h-10 w-full lg:block" viewBox="0 0 1000 40" preserveAspectRatio="none">
            <motion.path d="M20 20 H980" stroke="rgba(233,242,238,0.15)" strokeWidth="1" fill="none" />
            <motion.path d="M20 20 H980" stroke="#3fd08a" strokeWidth="1.5" fill="none" strokeDasharray="6 14"
              animate={{ strokeDashoffset: [0, -200] }} transition={{ duration: 4, repeat: Infinity, ease: "linear" }} />
          </svg>
          <div className="grid gap-6 lg:grid-cols-4">
            {cards.map((c, i) => (
              <Reveal key={c.n} delay={i * 0.12}>
                <Tilt className="h-full rounded-[26px]">
                  <div className="glass flex h-full flex-col overflow-hidden rounded-[26px]">
                    <div className="relative aspect-[4/3] overflow-hidden">
                      <div className="h-full w-full transition-transform duration-[1.4s] ease-[cubic-bezier(.16,1,.3,1)] hover:scale-110">{c.visual}</div>
                      <span className="absolute left-4 top-4 flex h-9 w-9 items-center justify-center rounded-full bg-abyss/80 font-mono text-sm backdrop-blur">{c.n}</span>
                    </div>
                    <div className="flex flex-1 flex-col p-6">
                      <p className="hud text-shallow">{c.challenge}</p>
                      <h3 className="mt-3 font-serif text-3xl">{c.name}</h3>
                      <p className="mt-1 font-mono text-xs text-mist">{c.arch}</p>
                      <div className="mt-6 min-h-[86px]">
                        {c.metric ? (<>
                          <p className="font-serif text-6xl text-leaf"><Counter to={c.metric.v} decimals={c.metric.d ?? 0} /></p>
                          <p className="hud mt-1 text-mist">{c.metric.l}</p>
                        </>) : (
                          <p className="hud inline-flex items-center gap-2 rounded-full border hairline px-3 py-1.5 text-mist">
                            <span className="relative inline-flex h-2 w-2 rounded-full bg-leaf" />
                            Rules · no training
                          </p>
                        )}
                      </div>
                      <p className="mt-auto pt-4 text-sm text-foam/65">{c.note}</p>
                    </div>
                  </div>
                </Tilt>
              </Reveal>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
