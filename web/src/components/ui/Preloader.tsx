"use client";
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { LogoMark } from "./Logo";

declare global { interface Window { __ceReady?: boolean } }
const ready = () => { window.__ceReady = true; window.dispatchEvent(new Event("ce:ready")); };

/** The eye draws itself, counts up while the scene warms, then the iris opens onto the site. */
export function Preloader() {
  const [n, setN] = useState(0);
  const [done, setDone] = useState(false);
  useEffect(() => {
    if (sessionStorage.getItem("ce-loaded")) { const r = requestAnimationFrame(() => { setDone(true); ready(); }); return () => cancelAnimationFrame(r); }
    window.__lenis?.stop();
    let v = 0;
    const id = setInterval(() => {
      v = Math.min(100, v + Math.max(1, Math.round((100 - v) * 0.09)));
      setN(v);
      if (v >= 100) { clearInterval(id); setTimeout(() => { setDone(true); ready(); sessionStorage.setItem("ce-loaded", "1"); window.__lenis?.start(); }, 450); }
    }, 40);
    return () => clearInterval(id);
  }, []);
  return (
    <AnimatePresence>
      {!done && (
        <motion.div className="preloader-failsafe fixed inset-0 z-[90] flex items-center justify-center bg-abyss"
          exit={{ clipPath: "circle(0% at 50% 50%)" }} initial={{ clipPath: "circle(150% at 50% 50%)" }}
          transition={{ duration: 1.1, ease: [0.65, 0, 0.35, 1] }}>
          <div className="flex flex-col items-center">
            <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ duration: 1 }}>
              <LogoMark size={120} />
            </motion.div>
            <p className="mt-8 font-serif text-3xl"><span className="italic">Coast</span>Eye</p>
            <div className="mt-6 h-px w-48 overflow-hidden bg-foam/15"><motion.div className="h-full bg-leaf" style={{ width: `${n}%` }} /></div>
            <p className="hud mt-3 tabular-nums text-mist">Calibrating sensors · {String(n).padStart(3, "0")}</p>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
