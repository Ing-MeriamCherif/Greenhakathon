"use client";
import { useEffect, useState } from "react";
import { motion, useScroll, useSpring } from "motion/react";
import { scrollToId } from "./SmoothScroll";

const SECTIONS = [["top", "Surface"], ["paradox", "Paradox"], ["descent", "Descent"], ["models", "Models"], ["guard", "Guard"], ["atlas", "Atlas"], ["impact", "Impact"]] as const;

/** Fixed left rail: where you are in the story, plus a thin progress line at the very top. */
export function DepthRail() {
  const { scrollYProgress } = useScroll();
  const bar = useSpring(scrollYProgress, { stiffness: 120, damping: 30 });
  const [active, setActive] = useState("top");
  useEffect(() => {
    let raf = 0;
    const update = () => {
      raf = 0;
      let cur: string = SECTIONS[0][0];
      for (const [id] of SECTIONS) { const el = document.getElementById(id); if (el && el.getBoundingClientRect().top < innerHeight * 0.5) cur = id; }
      setActive(cur);
    };
    const on = () => { if (!raf) raf = requestAnimationFrame(update); };
    on(); window.addEventListener("scroll", on, { passive: true });
    return () => { window.removeEventListener("scroll", on); cancelAnimationFrame(raf); };
  }, []);
  return (
    <>
      <motion.div className="fixed left-0 right-0 top-0 z-[55] h-[2px] origin-left bg-gradient-to-r from-shallow to-leaf" style={{ scaleX: bar }} />
      <nav aria-label="Sections" className="fixed left-5 top-1/2 z-40 hidden -translate-y-1/2 flex-col gap-3 xl:flex">
        {SECTIONS.map(([id, label]) => {
          const on = active === id;
          return (
            <button key={id} onClick={() => scrollToId(id)} className="group flex items-center gap-3">
              <motion.span className="block h-px bg-foam" animate={{ width: on ? 28 : 10, opacity: on ? 1 : 0.35 }} transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }} />
              <motion.span className="hud text-[9px]" animate={{ opacity: on ? 1 : 0, x: on ? 0 : -6 }} transition={{ duration: 0.4 }}>{label}</motion.span>
            </button>
          );
        })}
      </nav>
    </>
  );
}
