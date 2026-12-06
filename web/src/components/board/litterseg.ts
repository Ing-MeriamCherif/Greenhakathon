// YOLO26n-seg in the browser (onnxruntime-web), with the same pre- and post-processing as p5/litter_infer.py:
// score filter, per-class NMS (IoU 0.7), at most 300, masks = coefficients @ prototypes, bilinear upsampling 160 -> 640
// (OpenCV INTER_LINEAR, half-pixel centres), cropped to the rounded box, logit > 0.
// Output = the station protocol: {c, s, b: [x0, y0, x1, y1], m: {x, y, w, h, bits}} per detection.

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Ort = any;

export interface Det { c: number; s: number; b: [number, number, number, number]; m: { x: number; y: number; w: number; h: number; bits: string } }
export interface Timings { decode: number; pre: number; infer: number; post: number; total: number }

const S = 640, NC = 7, NM = 32, A = 8400, P = 160;

export async function decodeJpeg(jpeg: ArrayBuffer): Promise<ImageData> {
  const bmp = await createImageBitmap(new Blob([jpeg], { type: "image/jpeg" }));
  const canvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(S, S) : Object.assign(document.createElement("canvas"), { width: S, height: S });
  const ctx = (canvas as OffscreenCanvas).getContext("2d", { willReadFrequently: true }) as OffscreenCanvasRenderingContext2D;
  ctx.fillStyle = "rgb(114,114,114)"; ctx.fillRect(0, 0, S, S);
  // letterbox like the Python side (tiles are 640 x 640, so this is a plain copy in practice)
  const r = Math.min(S / bmp.width, S / bmp.height); const w = Math.round(bmp.width * r), h = Math.round(bmp.height * r);
  ctx.drawImage(bmp, Math.floor((S - w) / 2), Math.floor((S - h) / 2), w, h);
  bmp.close();
  return ctx.getImageData(0, 0, S, S);
}

export function toTensor(img: ImageData): Float32Array {
  const d = img.data, n = S * S, out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    out[i] = d[i * 4] / 255; out[n + i] = d[i * 4 + 1] / 255; out[2 * n + i] = d[i * 4 + 2] / 255;   // RGB, CHW
  }
  return out;
}

function iou(a: number[], b: number[]) {
  const x0 = Math.max(a[0], b[0]), y0 = Math.max(a[1], b[1]), x1 = Math.min(a[2], b[2]), y1 = Math.min(a[3], b[3]);
  const inter = Math.max(0, x1 - x0) * Math.max(0, y1 - y0);
  const u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter;
  return u > 0 ? inter / u : 0;
}

function toBase64(bytes: Uint8Array): string {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

/** out0: (1, 43, 8400) channel-major; out1: (1, 32, 160, 160). */
export function postprocess(out0: Float32Array, out1: Float32Array, conf: number, iouThr = 0.7, maxDet = 300): Det[] {
  const cand: { i: number; c: number; s: number; box: number[] }[] = [];
  for (let i = 0; i < A; i++) {
    let c = 0, s = out0[4 * A + i];
    for (let k = 1; k < NC; k++) { const v = out0[(4 + k) * A + i]; if (v > s) { s = v; c = k; } }
    if (s <= conf) continue;
    const cx = out0[i], cy = out0[A + i], w = out0[2 * A + i], h = out0[3 * A + i];
    cand.push({ i, c, s, box: [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2] });
  }
  // per-class NMS, highest score first (OpenCV NMSBoxesBatched)
  cand.sort((a, b) => b.s - a.s);
  const keep: typeof cand = [];
  const byClass: Record<number, typeof cand> = {};
  for (const d of cand) {
    const kept = (byClass[d.c] ??= []);
    if (kept.every((k) => iou(k.box, d.box) <= iouThr)) { kept.push(d); keep.push(d); if (keep.length >= maxDet) break; }
  }
  const dets: Det[] = [];
  for (const d of keep) {
    const coef = new Float32Array(NM);
    for (let k = 0; k < NM; k++) coef[k] = out0[(4 + NC + k) * A + d.i];
    const cl = d.box.map((v) => Math.min(Math.max(v, 0), S));
    const rx0 = Math.round(cl[0]), ry0 = Math.round(cl[1]), rx1 = Math.round(cl[2]), ry1 = Math.round(cl[3]);   // crop used for the mask
    const bx0 = Math.max(Math.floor(d.box[0]), 0), by0 = Math.max(Math.floor(d.box[1]), 0);                    // region sent back
    const bx1 = Math.min(Math.max(Math.ceil(d.box[2]), bx0 + 1), S), by1 = Math.min(Math.max(Math.ceil(d.box[3]), by0 + 1), S);
    const mw = bx1 - bx0, mh = by1 - by0;
    // logits on the 160 grid, only where the box needs them (+1 cell for the bilinear neighbours)
    const px0 = Math.max(Math.floor((bx0 + 0.5) / 4 - 0.5) - 1, 0), px1 = Math.min(Math.ceil((bx1 - 0.5) / 4 - 0.5) + 1, P - 1);
    const py0 = Math.max(Math.floor((by0 + 0.5) / 4 - 0.5) - 1, 0), py1 = Math.min(Math.ceil((by1 - 0.5) / 4 - 0.5) + 1, P - 1);
    const gw = px1 - px0 + 1, gh = py1 - py0 + 1;
    const lg = new Float32Array(gw * gh);
    for (let y = py0; y <= py1; y++) for (let x = px0; x <= px1; x++) {
      let v = 0; const o = y * P + x;
      for (let k = 0; k < NM; k++) v += coef[k] * out1[k * P * P + o];
      lg[(y - py0) * gw + (x - px0)] = v;
    }
    const at = (x: number, y: number) => lg[(Math.min(Math.max(y, 0), P - 1) - py0) * gw + (Math.min(Math.max(x, 0), P - 1) - px0)];
    const bits = new Uint8Array(Math.ceil((mw * mh) / 8));
    let n = 0;
    for (let y = by0; y < by1; y++) {
      const sy = (y + 0.5) / 4 - 0.5; const y0 = Math.floor(sy); const fy = sy - y0;
      for (let x = bx0; x < bx1; x++, n++) {
        if (x < rx0 || x >= rx1 || y < ry0 || y >= ry1) continue;
        const sx = (x + 0.5) / 4 - 0.5; const x0 = Math.floor(sx); const fx = sx - x0;
        const v = (1 - fy) * ((1 - fx) * at(x0, y0) + fx * at(x0 + 1, y0)) + fy * ((1 - fx) * at(x0, y0 + 1) + fx * at(x0 + 1, y0 + 1));
        if (v > 0) bits[n >> 3] |= 0x80 >> (n & 7);
      }
    }
    dets.push({ c: d.c, s: Math.round(d.s * 1e4) / 1e4, b: d.box.map((v) => Math.round(Math.min(Math.max(v, 0), S) * 10) / 10) as Det["b"],
      m: { x: bx0, y: by0, w: mw, h: mh, bits: toBase64(bits) } });
  }
  return dets;
}

export class LitterSegWeb {
  private queue: Promise<unknown> = Promise.resolve();
  constructor(private ort: Ort, private session: Ort, public backend: string) {}

  static async create(ort: Ort, model: ArrayBuffer, prefer: "webgpu" | "wasm"): Promise<LitterSegWeb> {
    const tries: string[] = prefer === "webgpu" && (navigator as any).gpu ? ["webgpu", "wasm"] : ["wasm"];
    let last: unknown;
    for (const ep of tries) {
      try {
        const session = await ort.InferenceSession.create(model, { executionProviders: [ep], graphOptimizationLevel: "all" });
        const threads = ep === "wasm" ? ort.env.wasm.numThreads : 0;
        const seg = new LitterSegWeb(ort, session, ep === "webgpu" ? "onnxruntime-web WebGPU" : `onnxruntime-web WASM SIMD, ${threads} thread${threads === 1 ? "" : "s"}`);
        await seg.run(new ArrayBuffer(0), 0.25, true);          // warm-up (shaders, memory)
        return seg;
      } catch (e) { last = e; }
    }
    throw last;
  }

  /** Runs tiles one at a time (a session is not re-entrant). */
  run(jpeg: ArrayBuffer, conf: number, warmup = false): Promise<{ dets: Det[]; ms: Timings }> {
    const job = this.queue.then(() => this.runOne(jpeg, conf, warmup));
    this.queue = job.catch(() => undefined);
    return job;
  }

  private async runOne(jpeg: ArrayBuffer, conf: number, warmup: boolean) {
    const t0 = performance.now();
    const img = warmup ? new ImageData(S, S) : await decodeJpeg(jpeg);
    const t1 = performance.now();
    const x = new this.ort.Tensor("float32", toTensor(img), [1, 3, S, S]);
    const t2 = performance.now();
    const out = await this.session.run({ [this.session.inputNames[0]]: x });
    const o0 = out[this.session.outputNames[0]], o1 = out[this.session.outputNames[1]];
    const d0 = (await o0.getData()) as Float32Array, d1 = (await o1.getData()) as Float32Array;
    const t3 = performance.now();
    const dets = postprocess(d0, d1, conf);
    const t4 = performance.now();
    x.dispose?.(); o0.dispose?.(); o1.dispose?.();
    const r = (v: number) => Math.round(v * 100) / 100;
    return { dets, ms: { decode: r(t1 - t0), pre: r(t2 - t1), infer: r(t3 - t2), post: r(t4 - t3), total: r(t4 - t0) } };
  }
}
