"use client";
import { useRef, useState } from "react";
import { Scramble } from "../ui/Scramble";
import { motion, useMotionValueEvent, useScroll, useTransform } from "motion/react";
import type { DroneFrame, SatScene } from "@/lib/types";
import { DroneViewer } from "../viewer/DroneViewer";
import { ACTIONS } from "@/lib/data";

const STEPS = [
  { n: "01", alt: "786 km", t: "Map the meadows from space", d: "Every Sentinel-2 pass (free, every 5 days) goes through our U-Net. Green is living Posidonia meadow: the zone CoastEye will never let anyone touch." },
  { n: "02", alt: "5 m", t: "Fly the shoreline", d: "A drone films the beach. Each frame is cut into tiles small enough to see a bottle cap." },
  { n: "03", alt: "5 m", t: "Understand the ground", d: "A frozen DINOv2 foundation model + our head paints every pixel: sand, rock, vegetation, dead Posidonia. The litter detector outlines every item." },
  { n: "04", alt: "0 m", t: "Decide, cell by cell", d: "PosidoniaGuard turns it into orders: blue for the machine, orange for a human crew, green for protect, violet for recover." },
];

export function Descent({ sat, frame }: { sat: SatScene; frame: DroneFrame }) {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress: p } = useScroll({ target: ref, offset: ["start start", "end end"] });
  const [step, setStep] = useState(0);
  const [coast, setCoast] = useState(0);
  const [cells, setCells] = useState(false);
  const [litter, setLitter] = useState(false);
  useMotionValueEvent(p, "change", (v) => {
    setStep(v < 0.26 ? 0 : v < 0.48 ? 1 : v < 0.72 ? 2 : 3);
    setCoast(Math.min(1, Math.max(0, (v - 0.5) / 0.16)));
    setLitter(v > 0.6); setCells(v > 0.74);
  });
  const meadowClip = useTransform(p, [0.04, 0.2], ["inset(0 100% 0 0)", "inset(0 0% 0 0)"]);
  const satScale = useTransform(p, [0.24, 0.42], [1, 9]);
  const satO = useTransform(p, [0.34, 0.44], [1, 0]);
  const droneO = useTransform(p, [0.36, 0.46], [0, 1]);
  const droneScale = useTransform(p, [0.36, 0.5], [0.6, 1]);
  const bar = useTransform(p, [0, 1], ["0%", "100%"]);
  const counts = frame.cells.reduce<Record<string, number>>((a, c) => ((a[c.action] = (a[c.action] || 0) + 1), a), {});

  return (
    <section ref={ref} id="descent" className="relative h-[460vh]">
      <div className="sticky top-0 flex h-dvh items-center overflow-hidden">
        <div className="mx-auto grid w-full max-w-[1400px] items-center gap-5 px-6 md:grid-cols-[1fr_1.15fr] md:gap-10 md:px-10">
          <div className="relative z-10">
            <p className="hud text-shallow"><Scramble text="02 — The descent" /></p>
            <div className="relative mt-4 h-[200px] md:mt-8 md:h-[340px]">
              {STEPS.map((s, i) => (
                <motion.div key={s.n} className="absolute inset-0"
                  animate={{ opacity: step === i ? 1 : 0, y: step === i ? 0 : step > i ? -40 : 40, filter: step === i ? "blur(0px)" : "blur(6px)" }}
                  transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}>
                  <div className="flex items-baseline gap-4">
                    <span className="font-mono text-sm text-leaf">{s.n}</span>
                    <span className="hud text-mist">Altitude {s.alt}</span>
                  </div>
                  <h3 className="mt-3 font-serif text-4xl leading-[0.95] md:mt-4 md:text-7xl">{s.t}</h3>
                  <p className="mt-3 max-w-md text-sm text-foam/70 md:mt-6 md:text-lg">{s.d}</p>
                </motion.div>
              ))}
            </div>
            <div className="mt-2 flex gap-2 md:mt-6">
              {STEPS.map((s, i) => (
                <div key={s.n} className="h-1 flex-1 overflow-hidden rounded-full bg-foam/10">
                  <motion.div className="h-full bg-leaf" animate={{ width: step >= i ? "100%" : "0%" }} transition={{ duration: 0.6 }} />
                </div>
              ))}
            </div>
            <motion.div className="mt-3 hidden flex-wrap gap-2 md:mt-8 md:flex" animate={{ opacity: step === 3 ? 1 : 0 }}>
              {(["MACHINE", "HUMAN", "PROTECT", "RECOVER"] as const).map((a) => (
                <span key={a} className="hud flex items-center gap-2 rounded-full border hairline px-3 py-1.5">
                  <span className="h-2 w-2 rounded-full" style={{ background: ACTIONS[a].hex }} />{ACTIONS[a].label}
                  <span className="text-mist">{counts[a] ?? 0}</span>
                </span>
              ))}
            </motion.div>
          </div>

          <div className="relative mx-auto aspect-square w-[min(100%,46vh)] md:w-full">
            {/* satellite */}
            <motion.div style={{ scale: satScale, opacity: satO }} className="absolute inset-0 origin-[58%_42%] overflow-hidden rounded-[22px]">
              <img src={`/data/sat/${sat.id}.jpg`} alt="Sentinel-2 view of Kerkennah" className="absolute inset-0 h-full w-full object-cover" />
              <motion.img style={{ clipPath: meadowClip }} src={`/data/sat/${sat.id}_meadow.png`} alt="" className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute left-4 top-4 rounded-full bg-abyss/70 px-3 py-1.5 backdrop-blur hud">Kerkennah · Sentinel-2 · {sat.date}</div>
              <div className="absolute bottom-4 left-4 rounded-2xl bg-abyss/70 p-4 backdrop-blur">
                <p className="hud text-mist">Living meadow in frame · model estimate</p>
                <p className="font-serif text-4xl text-leaf">{Math.round(sat.km2.meadow)} km²</p>
              </div>
            </motion.div>
            {/* drone */}
            <motion.div style={{ opacity: droneO, scale: droneScale }} className="absolute inset-0">
              <DroneViewer frame={frame} layers={{ coast: coast > 0, cells, litter }} coastReveal={coast} />
              <div className="absolute left-4 top-4 rounded-full bg-abyss/70 px-3 py-1.5 backdrop-blur hud">Drone · 640 px test tile · unseen by the models</div>
            </motion.div>
            <div className="absolute -bottom-8 left-0 right-0 h-px bg-foam/10"><motion.div style={{ width: bar }} className="h-full bg-leaf" /></div>
          </div>
        </div>
      </div>
    </section>
  );
}
