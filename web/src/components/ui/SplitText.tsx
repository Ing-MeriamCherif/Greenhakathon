"use client";
import { motion, type Variants } from "motion/react";

const word: Variants = {
  hidden: { y: "110%", rotate: 6, opacity: 0 },
  show: (i: number) => ({ y: "0%", rotate: 0, opacity: 1, transition: { duration: 1.1, delay: i * 0.06, ease: [0.16, 1, 0.3, 1] } }),
};

/** Words rise from behind a mask, one after another, when scrolled into view (or immediately with `now`). */
export function SplitText({ text, className = "", delay = 0, now = false, as: Tag = "span" }:
  { text: string; className?: string; delay?: number; now?: boolean; as?: "span" | "h1" | "h2" | "h3" | "p" }) {
  const words = text.split(" ");
  const M = motion[Tag];
  return (
    <M className={className} initial="hidden" {...(now ? { animate: "show" } : { whileInView: "show", viewport: { once: true, margin: "-10% 0px" } })} aria-label={text}>
      {words.map((w, i) => (
        <span key={i} className="inline-block overflow-hidden pb-[0.12em] -mb-[0.12em] align-bottom" aria-hidden>
          <motion.span className="inline-block origin-bottom-left" variants={word} custom={i + delay * 16}>
            {w}{i < words.length - 1 ? " " : ""}
          </motion.span>
        </span>
      ))}
    </M>
  );
}
