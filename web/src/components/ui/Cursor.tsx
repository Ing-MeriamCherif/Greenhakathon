"use client";
import { useEffect, useState } from "react";
import { motion, useMotionValue, useSpring, AnimatePresence } from "motion/react";

/** Ring cursor. Over [data-cursor="scan"] it becomes a targeting reticle; [data-cursor-label] shows a label. */
export function Cursor() {
  const x = useMotionValue(-100), y = useMotionValue(-100);
  const sx = useSpring(x, { stiffness: 500, damping: 40, mass: 0.4 });
  const sy = useSpring(y, { stiffness: 500, damping: 40, mass: 0.4 });
  const [mode, setMode] = useState<"idle" | "link" | "scan">("idle");
  const [label, setLabel] = useState<string | null>(null);
  const [on, setOn] = useState(false);

  useEffect(() => {
    if (!window.matchMedia("(pointer: fine)").matches) return;
    document.documentElement.classList.add("has-cursor");
    let lx = -1, ly = -1;
    const probe = (t: HTMLElement | null) => {
      const scan = t?.closest<HTMLElement>("[data-cursor='scan']");
      const lab = t?.closest<HTMLElement>("[data-cursor-label]");
      setLabel(lab?.dataset.cursorLabel ?? null);
      setMode(scan ? "scan" : t?.closest("a,button,[role='button'],input,label") ? "link" : "idle");
    };
    const move = (e: PointerEvent) => { lx = e.clientX; ly = e.clientY; x.set(lx); y.set(ly); setOn(true); probe(e.target as HTMLElement | null); };
    const scroll = () => { if (lx >= 0) probe(document.elementFromPoint(lx, ly) as HTMLElement | null); };
    window.addEventListener("scroll", scroll, { passive: true });
    const leave = () => setOn(false);
    window.addEventListener("pointermove", move);
    document.addEventListener("pointerleave", leave);
    return () => { window.removeEventListener("scroll", scroll); window.removeEventListener("pointermove", move); document.removeEventListener("pointerleave", leave); document.documentElement.classList.remove("has-cursor"); };
  }, [x, y]);

  const size = mode === "scan" ? 64 : mode === "link" ? 46 : 26;
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-[80] hidden md:block" style={{ opacity: on ? 1 : 0 }}>
      <motion.div className="absolute left-0 top-0" style={{ x: sx, y: sy }}>
        <motion.div
          className="absolute -translate-x-1/2 -translate-y-1/2 rounded-full border"
          animate={{ width: size, height: size, borderColor: mode === "scan" ? "rgba(63,208,138,0.9)" : "rgba(233,242,238,0.55)", borderRadius: mode === "scan" ? 6 : 999, rotate: mode === "scan" ? 45 : 0 }}
          transition={{ type: "spring", stiffness: 300, damping: 26 }}
        />
        {mode === "scan" && (
          <div className="absolute -translate-x-1/2 -translate-y-1/2">
            <div className="absolute h-px w-24 -translate-x-1/2 bg-leaf/60" />
            <div className="absolute h-24 w-px -translate-y-1/2 bg-leaf/60" />
          </div>
        )}
      </motion.div>
      <motion.div className="absolute left-0 top-0" style={{ x, y }}>
        <div className="h-1.5 w-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-foam" />
        <AnimatePresence>
          {label && (
            <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
              className="hud absolute left-5 top-4 whitespace-nowrap rounded-full bg-foam px-3 py-1 text-[10px] text-abyss">
              {label}
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </div>
  );
}
