"use client";
import { useId } from "react";
import { motion, useReducedMotion } from "motion/react";

/** CoastEye mark: upper lid = a wave, lower lid = the shoreline, iris = depth contours, pupil = one Posidonia leaf. */
export function LogoMark({ size = 40, animate = true, className = "" }: { size?: number; animate?: boolean; className?: string }) {
  const reduce = useReducedMotion();
  const uid = useId().replace(/:/g, "");
  const iris = `ce-iris-${uid}`, eye = `ce-eye-${uid}`;
  const draw = animate && !reduce;
  const t = (d: number) => ({ duration: 1.4, delay: d, ease: [0.16, 1, 0.3, 1] as const });
  return (
    <svg viewBox="0 0 64 64" width={size} height={size} className={className} aria-hidden>
      <defs>
        <linearGradient id={iris} gradientUnits="userSpaceOnUse" x1="19" y1="20" x2="45" y2="46">
          <stop offset="0" stopColor="#4fd1c5" />
          <stop offset="1" stopColor="#3fd08a" />
        </linearGradient>
        <clipPath id={eye}><path d="M4 33 C 12 18, 22 14, 32 18 S 52 16, 60 31 C 50 46, 40 50, 32 50 S 12 46, 4 33 Z" /></clipPath>
      </defs>
      {/* upper lid: a breaking wave */}
      <motion.path d="M4 33 C 12 18, 22 14, 32 18 S 52 16, 60 31" fill="none" stroke="#e9f2ee" strokeWidth="2.4" strokeLinecap="round"
        initial={draw ? { pathLength: 0 } : false} animate={{ pathLength: 1 }} transition={t(0)} />
      {/* lower lid: the shoreline */}
      <motion.path d="M4 33 C 12 44, 22 50, 32 50 S 52 44, 60 31" fill="none" stroke="#e9d6a6" strokeWidth="2.4" strokeLinecap="round"
        initial={draw ? { pathLength: 0 } : false} animate={{ pathLength: 1 }} transition={t(0.15)} />
      <g clipPath={`url(#${eye})`}>
        {/* iris: bathymetric contours, slowly turning */}
        <motion.g style={{ originX: "50%", originY: "50%" }} animate={draw ? { rotate: 360 } : undefined}
          transition={{ duration: 40, repeat: Infinity, ease: "linear" }}>
          {[13, 10, 7].map((r, i) => (
            <motion.circle key={r} cx="32" cy="33" r={r} fill="none" stroke={`url(#${iris})`} strokeWidth={1.9 - i * 0.25}
              strokeDasharray={i === 0 ? "3 2.2" : i === 1 ? "14 3" : "1000"} opacity={1 - i * 0.15}
              initial={draw ? { scale: 0.2, opacity: 0 } : false} animate={{ scale: 1, opacity: 1 - i * 0.15 }} transition={t(0.5 + i * 0.12)} />
          ))}
        </motion.g>
        {/* pupil: a single Posidonia leaf */}
        <motion.path d="M32 26.5 C 35.2 30, 35.2 36, 32 40 C 28.8 36, 28.8 30, 32 26.5 Z" fill="#3fd08a"
          initial={draw ? { scaleY: 0 } : false} animate={{ scaleY: 1 }} style={{ transformOrigin: "32px 40px" }} transition={t(0.9)} />
        <path d="M32 28.5 L32 38.5" stroke="#021015" strokeWidth="0.7" strokeLinecap="round" opacity="0.6" />
      </g>
    </svg>
  );
}

export function Logo({ size = 34 }: { size?: number }) {
  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <LogoMark size={size} />
      <span className="text-[19px] leading-none tracking-tight">
        <span className="font-serif italic text-[23px]">Coast</span>
        <span className="font-semibold">Eye</span>
      </span>
    </span>
  );
}
