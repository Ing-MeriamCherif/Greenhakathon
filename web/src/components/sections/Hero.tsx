"use client";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { motion, useMotionValueEvent, useScroll, useTransform, type MotionValue } from "motion/react";
import { SplitText } from "../ui/SplitText";
import { scrollToId } from "../ui/SmoothScroll";

const OceanScene = dynamic(() => import("../scene/OceanScene"), { ssr: false });

// altitude shown on the HUD as the camera falls (Sentinel-2 flies at 786 km)
function altitude(p: number) {
  if (p < 0.3) { const k = p / 0.3; return 786000 * Math.pow(120 / 786000, k); }
  if (p < 0.62) { const k = (p - 0.3) / 0.32; return 120 * Math.pow(2 / 120, k); }
  if (p < 0.7) return 2 * (1 - (p - 0.62) / 0.08);
  return -12 * Math.min(1, (p - 0.7) / 0.3);
}
const fmtAlt = (m: number) => (Math.abs(m) >= 1000 ? `${(m / 1000).toFixed(m > 100000 ? 0 : 1)} km` : `${m.toFixed(m > 10 ? 0 : 1)} m`);

function Beat({ p, range, children, align = "left" }: { p: MotionValue<number>; range: [number, number, number, number]; children: React.ReactNode; align?: "left" | "right" }) {
  const opacity = useTransform(p, range, [0, 1, 1, 0]);
  const y = useTransform(p, [range[0], range[3]], [60, -60]);
  const blur = useTransform(p, range, ["blur(10px)", "blur(0px)", "blur(0px)", "blur(10px)"]);
  return (
    <motion.div style={{ opacity, y, filter: blur }}
      className={`pointer-events-none absolute bottom-[12vh] max-w-lg ${align === "left" ? "left-6 md:left-16" : "right-6 text-right md:right-16"}`}>
      {children}
    </motion.div>
  );
}

export function Hero() {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });
  const [alt, setAlt] = useState("786 km");
  const [active, setActive] = useState(true);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const on = () => setReady(true);
    if (window.__ceReady) { const r = requestAnimationFrame(on); return () => cancelAnimationFrame(r); }
    window.addEventListener("ce:ready", on); return () => window.removeEventListener("ce:ready", on);
  }, []);
  useMotionValueEvent(scrollYProgress, "change", (v) => {
    setAlt(fmtAlt(altitude(v)));
    setActive(v < 0.999);
  });
  const titleOpacity = useTransform(scrollYProgress, [0, 0.12], [1, 0]);
  const titleScale = useTransform(scrollYProgress, [0, 0.12], [1, 0.92]);
  const vignette = useTransform(scrollYProgress, [0.85, 1], [0, 1]);
  const gauge = useTransform(scrollYProgress, [0, 1], ["0%", "100%"]);

  return (
    <section ref={ref} id="top" className="relative h-[420vh]">
      <div className="sticky top-0 h-dvh w-full overflow-hidden" data-cursor="scan">
        <div className="absolute inset-0"><OceanScene progress={scrollYProgress} active={active && ready} /></div>
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_40%,rgba(2,16,21,0.75)_100%)]" />
        <motion.div style={{ opacity: vignette }} className="pointer-events-none absolute inset-0 bg-gradient-to-b from-transparent via-abyss/40 to-abyss" />

        {/* title */}
        <motion.div style={{ opacity: titleOpacity, scale: titleScale }} className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center px-6 text-center">
          <h1 className="font-serif text-[15vw] leading-[0.86] tracking-[-0.03em] md:text-[10.5vw]">
            <SplitText text="Eyes for" now delay={0.05} className="block" />
            <SplitText text="the coast." now delay={0.25} className="block italic text-sand" />
          </h1>
          <motion.p className="mt-8 max-w-xl text-balance text-base text-foam/80 md:text-lg"
            initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 1.2, delay: 1.1 }}>
            The machine cleans the sand. Humans clean the rocks. And the Posidonia that protects us — stays.
          </motion.p>
        </motion.div>

        <Beat p={scrollYProgress} range={[0.13, 0.18, 0.27, 0.32]}>
          <p className="hud mb-3 text-shallow">786 km · Sentinel-2</p>
          <p className="font-serif text-4xl leading-tight md:text-5xl">From orbit, the meadows are the <em className="text-leaf">dark shadows</em> under the turquoise.</p>
        </Beat>
        <Beat p={scrollYProgress} range={[0.34, 0.4, 0.52, 0.58]} align="right">
          <p className="hud mb-3 text-shallow">120 m → 5 m · Drone</p>
          <p className="font-serif text-4xl leading-tight md:text-5xl">At the waterline the coast is a puzzle: sand, rock, <em className="text-human">plastic</em> — and brown banks of leaves.</p>
        </Beat>
        <Beat p={scrollYProgress} range={[0.6, 0.65, 0.7, 0.74]}>
          <p className="hud mb-3 text-shallow">0 m · The surface</p>
          <p className="font-serif text-4xl leading-tight md:text-5xl">Those leaves are not trash.</p>
        </Beat>
        <Beat p={scrollYProgress} range={[0.76, 0.82, 0.94, 0.99]} align="right">
          <p className="hud mb-3 text-leaf">−8 m · Posidonia oceanica</p>
          <p className="font-serif text-4xl leading-tight md:text-5xl">A Mediterranean meadow that holds the sand, calms the waves — and, when it dies, <em className="text-sand">armors our beaches.</em></p>
        </Beat>

        {/* HUD */}
        <div className="pointer-events-none absolute right-6 top-24 flex items-start gap-4 md:right-10">
          <div className="text-right">
            <p className="hud text-mist">Altitude</p>
            <p className="font-mono text-lg tabular-nums md:text-3xl">{alt}</p>
            <p className="hud mt-1 hidden text-mist md:block">34.70°N 11.15°E</p>
          </div>
          <div className="relative hidden h-40 w-px bg-foam/20 md:block">
            <motion.div style={{ top: gauge }} className="absolute -left-[5px] h-[11px] w-[11px] -translate-y-1/2 rotate-45 border border-leaf bg-abyss" />
            {[0, 0.3, 0.62, 0.7, 1].map((t) => <div key={t} className="absolute -left-1.5 h-px w-3 bg-foam/40" style={{ top: `${t * 100}%` }} />)}
          </div>
        </div>
        <motion.button style={{ opacity: titleOpacity }} onClick={() => scrollToId("paradox")}
          className="hud absolute bottom-8 left-1/2 flex -translate-x-1/2 flex-col items-center gap-3 text-mist">
          Scroll to descend
          <span className="relative block h-12 w-px overflow-hidden bg-foam/15"><span className="scan-sweep absolute inset-0 bg-leaf" /></span>
        </motion.button>
      </div>
    </section>
  );
}
