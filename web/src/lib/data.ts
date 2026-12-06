import raw from "../../public/data/coasteye.json";
import type { CoastEyeData } from "./types";

export const data = raw as unknown as CoastEyeData;

export const ACTIONS = {
  MACHINE: { color: "var(--machine)", hex: "#4c86ff", label: "Machine", short: "Litter on open sand", verb: "Sieve" },
  HUMAN: { color: "var(--human)", hex: "#ff8a1e", label: "Human crew", short: "Rocks, shallows, inside piles", verb: "Hand-pick" },
  PROTECT: { color: "var(--protect)", hex: "#3fd08a", label: "Protect", short: "Living meadow & clean banquettes", verb: "Leave" },
  RECOVER: { color: "var(--recover)", hex: "#b77bff", label: "Recover", short: "Piles blocking ramps & harbours", verb: "Reuse" },
  CLEAN: { color: "transparent", hex: "#000000", label: "Clean", short: "Nothing to do", verb: "—" },
} as const;

export const COAST = {
  sand: { label: "Sand", hex: "#e9d6a0" },
  rock: { label: "Rock", hex: "#80848a" },
  water: { label: "Water", hex: "#285ac8" },
  posidonia_dead: { label: "Dead Posidonia", hex: "#96602c" },
  posidonia_live: { label: "Living meadow", hex: "#28c86e" },
  other: { label: "Vegetation & soil", hex: "#baa4d6" },
} as const;

export const SITE_NAMES: Record<string, string> = {
  kerkennah: "Kerkennah", chebba: "Chebba", mahdia: "Mahdia", monastir: "Monastir",
  djerba_west: "Djerba West", zarzis: "Zarzis", hammamet: "Hammamet", kelibia: "Kélibia",
};

export const KIND_NAMES: Record<string, string> = {
  posidonia: "Banquette", dark_wrack: "Dark wrack", water: "Wet shore", rock: "Rocky shore",
  random_sand: "Open sand", random_extra: "Mixed shore",
};

export const fmtCoord = (lat: number, lon: number) =>
  `${Math.abs(lat).toFixed(3)}°${lat >= 0 ? "N" : "S"} ${Math.abs(lon).toFixed(3)}°${lon >= 0 ? "E" : "W"}`;
