"use client";
import { useRef, type ReactNode } from "react";
import { motion, useMotionTemplate, useMotionValue, useSpring } from "motion/react";

export function Tilt({ children, className = "" }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const rx = useSpring(useMotionValue(0), { stiffness: 150, damping: 18 });
  const ry = useSpring(useMotionValue(0), { stiffness: 150, damping: 18 });
  const gx = useMotionValue(50), gy = useMotionValue(50);
  const glow = useMotionTemplate`radial-gradient(420px circle at ${gx}% ${gy}%, rgba(79,209,197,0.16), transparent 60%)`;
  return (
    <motion.div ref={ref} className={`relative [transform-style:preserve-3d] ${className}`} style={{ rotateX: rx, rotateY: ry, transformPerspective: 1100 }}
      onPointerMove={(e) => {
        const r = ref.current!.getBoundingClientRect(); const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        ry.set((px - 0.5) * 10); rx.set(-(py - 0.5) * 10); gx.set(px * 100); gy.set(py * 100);
      }}
      onPointerLeave={() => { rx.set(0); ry.set(0); }}>
      <motion.div className="pointer-events-none absolute inset-0 z-10 rounded-[inherit]" style={{ background: glow }} />
      {children}
    </motion.div>
  );
}
