"use client";
import { useEffect, useRef, useState } from "react";
import { useInView } from "motion/react";

const GLYPHS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789°·—/<>#";

/** Text that decodes itself, like a sensor locking on. Re-runs whenever `text` changes. */
export function Scramble({ text, className = "", speed = 28 }: { text: string; className?: string; speed?: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: "-5% 0px" });
  const [out, setOut] = useState(text);
  useEffect(() => {
    if (!inView) return;
    let frame = 0, id = 0;
    const total = text.length + 10;
    const tick = () => {
      frame++;
      setOut(text.split("").map((ch, i) => (ch === " " || i < frame - 8 ? ch : GLYPHS[(i * 7 + frame * 3) % GLYPHS.length])).join(""));
      if (frame < total) id = window.setTimeout(tick, speed);
    };
    tick();
    return () => clearTimeout(id);
  }, [text, inView, speed]);
  return <span ref={ref} className={className} aria-label={text}><span aria-hidden>{out}</span></span>;
}
