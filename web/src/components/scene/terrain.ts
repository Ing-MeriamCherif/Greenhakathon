// Procedural coast shared by the seabed mesh, the meadow blades and the litter glints.
const hash = (x: number, y: number) => {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return s - Math.floor(s);
};
const smooth = (t: number) => t * t * (3 - 2 * t);
export function noise(x: number, y: number) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1);
  const u = smooth(xf), v = smooth(yf);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export function fbm(x: number, y: number, oct = 4) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < oct; i++) { s += a * noise(x * f, y * f); f *= 2.03; a *= 0.5; }
  return s / (1 - Math.pow(0.5, oct));
}

/** z of the shoreline at a given x (land is z < shoreZ). */
export const shoreZ = (x: number) => -18 + (fbm(x * 0.018 + 3.1, 0.7) - 0.5) * 34 + Math.sin(x * 0.035) * 5;

/** terrain height: > 0 land, < 0 seabed */
export function height(x: number, z: number) {
  const s = shoreZ(x), d = z - s;
  const n = (fbm(x * 0.06, z * 0.06) - 0.5) * 1.4;
  if (d < 0) return Math.min(9, -d * 0.12 + (fbm(x * 0.03 + 9, z * 0.03) - 0.5) * 3 * Math.min(1, -d / 18)) + n * 0.25;
  const shelf = -d * 0.11 - Math.pow(Math.max(0, d - 55) * 0.05, 2);
  return Math.max(-16, shelf + n);
}

/** 0..1 meadow density: shallow and patchy, like real Posidonia */
export function meadow(x: number, z: number) {
  const h = height(x, z);
  if (h > -1.1 || h < -12.5) return 0;
  const p = fbm(x * 0.045 + 21, z * 0.045 - 7);
  return Math.max(0, Math.min(1, (p - 0.5) * 6));
}

/** banquette = dead Posidonia piled on the upper beach */
export function banquette(x: number, z: number) {
  const h = height(x, z);
  if (h < 0.05 || h > 0.9) return 0;
  return Math.max(0, Math.min(1, (fbm(x * 0.09 + 4, z * 0.09) - 0.48) * 5));
}

/** seeded PRNG (mulberry32) so the coast is identical on every load */
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
