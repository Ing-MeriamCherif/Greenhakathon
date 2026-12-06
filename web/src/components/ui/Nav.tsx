"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { motion, useMotionValueEvent, useScroll } from "motion/react";
import { Logo } from "./Logo";
import { Magnetic } from "./Magnetic";
import { scrollToId, scrollToTop } from "./SmoothScroll";

const LINKS = [["descent", "Descent"], ["models", "Models"], ["guard", "The Guard"], ["atlas", "Atlas"], ["impact", "Impact"]] as const;

export function Nav() {
  const path = usePathname();
  const { scrollY } = useScroll();
  const [hidden, setHidden] = useState(false);
  const [solid, setSolid] = useState(false);
  useMotionValueEvent(scrollY, "change", (v) => {
    const prev = scrollY.getPrevious() ?? 0;
    setHidden(v > prev && v > 400);
    setSolid(v > 60);
  });
  return (
    <motion.header
      className="fixed inset-x-0 top-0 z-50"
      animate={{ y: hidden ? -90 : 0 }}
      transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
    >
      <div className={`mx-auto mt-3 flex max-w-[1400px] items-center justify-between rounded-full px-4 py-2.5 transition-all duration-500 md:px-6 ${solid ? "glass" : ""}`}>
        <Link href="/" aria-label="CoastEye home: back to top" data-cursor-label="Back to top" className="rounded-full"
          onClick={(e) => { if (path === "/") { e.preventDefault(); scrollToTop(); } }}><Logo size={32} /></Link>
        {path === "/" ? (
          <nav className="hidden items-center gap-1 lg:flex">
            {LINKS.map(([id, label]) => (
              <button key={id} onClick={() => scrollToId(id)}
                className="group relative overflow-hidden rounded-full px-4 py-2 text-sm text-mist transition-colors hover:text-foam">
                <span className="relative z-10">{label}</span>
                <span className="absolute inset-0 -z-0 translate-y-full rounded-full bg-foam/8 transition-transform duration-500 ease-[cubic-bezier(.16,1,.3,1)] group-hover:translate-y-0" />
              </button>
            ))}
          </nav>
        ) : (
          <span className="hud hidden text-mist lg:block">Operator console · Tunisia · v0.9</span>
        )}
        <Magnetic>
          <Link href={path === "/console" ? "/" : "/console"}
            className="group relative flex items-center gap-2 overflow-hidden rounded-full bg-foam px-5 py-2.5 text-sm font-medium text-abyss">
            <span className="relative z-10">{path === "/console" ? "Back to story" : "Open console"}</span>
            <span className="relative z-10 inline-block transition-transform duration-500 group-hover:translate-x-1">→</span>
            <span className="absolute inset-0 translate-y-full bg-leaf transition-transform duration-500 ease-[cubic-bezier(.16,1,.3,1)] group-hover:translate-y-0" />
          </Link>
        </Magnetic>
      </div>
    </motion.header>
  );
}
