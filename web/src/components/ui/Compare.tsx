"use client";
import { useRef, useState } from "react";
import { motion, AnimatePresence } from "motion/react";

/** drag to compare: raw imagery on the left, model output on the right */
export function Compare({ base, overlay, id, labelA = "Sentinel-2", labelB = "CoastEye meadow map" }: { base: string; overlay: string; id: string; labelA?: string; labelB?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [x, setX] = useState(50);
  const [drag, setDrag] = useState(false);
  const set = (cx: number) => { const r = ref.current!.getBoundingClientRect(); setX(Math.max(0, Math.min(100, ((cx - r.left) / r.width) * 100))); };
  return (
    <div ref={ref} className="relative aspect-[5/4] w-full touch-none select-none overflow-hidden rounded-[26px] bg-deep" data-cursor="scan" data-cursor-label="Drag"
      onPointerDown={(e) => { setDrag(true); set(e.clientX); (e.target as HTMLElement).setPointerCapture?.(e.pointerId); }}
      onPointerMove={(e) => drag && set(e.clientX)} onPointerUp={() => setDrag(false)}>
      <AnimatePresence mode="popLayout">
        <motion.div key={id} className="absolute inset-0" initial={{ opacity: 0, scale: 1.15 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 1, ease: [0.16, 1, 0.3, 1] }}>
          <img src={base} alt="" className="absolute inset-0 h-full w-full object-cover" draggable={false} />
          <div className="absolute inset-0" style={{ clipPath: `inset(0 0 0 ${x}%)` }}>
            <img src={base} alt="" className="absolute inset-0 h-full w-full object-cover saturate-50 brightness-75" draggable={false} />
            <img src={overlay} alt="" className="absolute inset-0 h-full w-full object-cover" draggable={false} />
          </div>
        </motion.div>
      </AnimatePresence>
      <div className="absolute inset-y-0 w-px bg-foam" style={{ left: `${x}%` }}>
        <div className="absolute top-1/2 flex h-12 w-12 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-foam bg-abyss/60 font-mono text-xs backdrop-blur">⟷</div>
      </div>
      <span className="hud absolute left-4 top-4 rounded-full bg-abyss/70 px-3 py-1.5 backdrop-blur">{labelA}</span>
      <span className="hud absolute right-4 top-4 rounded-full bg-abyss/70 px-3 py-1.5 text-leaf backdrop-blur">{labelB}</span>
    </div>
  );
}
