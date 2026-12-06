"use client";
import { useEffect, useState } from "react";
import { motion } from "motion/react";

// true after the first page has mounted: only in-app navigations get the tide transition,
// so the server-rendered first paint is never hidden behind a curtain.
let navigated = false;

/** Route transition: a wave-edged tide washes over the screen and recedes. */
export default function Template({ children }: { children: React.ReactNode }) {
  const [tide] = useState(() => navigated);
  useEffect(() => { navigated = true; }, []);
  if (!tide) return <>{children}</>;
  return (
    <>
      <motion.div
        aria-hidden
        className="pointer-events-none fixed inset-0 z-[70]"
        initial={{ y: "0%" }}
        animate={{ y: "-115%" }}
        transition={{ duration: 1.1, ease: [0.65, 0, 0.35, 1], delay: 0.05 }}
      >
        <div className="h-full w-full bg-trench" />
        <svg viewBox="0 0 1440 120" preserveAspectRatio="none" className="block h-[12vh] w-full -translate-y-px fill-trench">
          <path d="M0 0 H1440 V40 C1260 110 1080 10 900 60 C720 110 540 20 360 70 C180 115 90 50 0 80 Z" />
        </svg>
      </motion.div>
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1], delay: 0.35 }}>
        {children}
      </motion.div>
    </>
  );
}
