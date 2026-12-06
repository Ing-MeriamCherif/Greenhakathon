"use client";
import { animate, useInView } from "motion/react";
import { useEffect, useRef, useState } from "react";

export function Counter({ to, decimals = 0, suffix = "", prefix = "", duration = 2.2, className = "" }:
  { to: number; decimals?: number; suffix?: string; prefix?: string; duration?: number; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: "-10% 0px" });
  const [v, setV] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const c = animate(0, to, { duration, ease: [0.16, 1, 0.3, 1], onUpdate: setV });
    return () => c.stop();
  }, [inView, to, duration]);
  return <span ref={ref} className={`tabular-nums ${className}`}>{prefix}{v.toFixed(decimals)}{suffix}</span>;
}
