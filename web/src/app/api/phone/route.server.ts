import os from "node:os";

/*
 * Bridge to the CoastEye Android app (phone/app, FrameServer.java on port 8080).
 * The app sends no CORS header, so the browser cannot read its /stats directly; this route reads it server-side.
 *   GET /api/phone?op=stats&u=http://172.20.10.6:8080   -> the app's /stats JSON
 *   GET /api/phone?op=frame&u=...                         -> the latest annotated frame (JPEG)
 *   GET /api/phone?op=discover                            -> phones found on this computer's local networks
 * Only private-network addresses are reached, and only those two paths.
 * The file is named route.server.ts so the static build for the Pi (CE_STATIC=1) leaves it out (next.config.ts).
 */
export const dynamic = "force-dynamic";

const PORT = 8080;

function privateHost(h: string) {
  if (h === "localhost" || h.endsWith(".local")) return true;
  const m = h.match(/^(\d+)\.(\d+)\.(\d+)\.(\d+)$/);
  if (!m) return false;
  const [a, b] = [Number(m[1]), Number(m[2])];
  return a === 10 || a === 127 || (a === 192 && b === 168) || (a === 172 && b >= 16 && b <= 31);
}

function base(u: string | null): URL | null {
  if (!u) return null;
  try {
    const url = new URL(/^https?:\/\//.test(u) ? u : `http://${u}`);
    return url.protocol === "http:" && privateHost(url.hostname) ? url : null;
  } catch { return null; }
}

async function get(url: string, ms: number) {
  return fetch(url, { cache: "no-store", signal: AbortSignal.timeout(ms) });
}

/** Ask one address for /stats; it is a CoastEye phone if the answer has the app's fields. */
async function probe(host: string) {
  try {
    const r = await get(`http://${host}:${PORT}/stats`, 900);
    if (!r.ok) return null;
    const s = await r.json();
    return s && typeof s === "object" && "counts" in s && "model" in s ? { url: `http://${host}:${PORT}`, model: String(s.model) } : null;
  } catch { return null; }
}

/** Every host of this computer's IPv4 networks no larger than /24 (Docker bridges and big LANs are skipped). */
function candidates() {
  const out: string[] = [];
  for (const addrs of Object.values(os.networkInterfaces())) {
    for (const a of addrs ?? []) {
      if (a.family !== "IPv4" || a.internal || !a.cidr) continue;
      const bits = Number(a.cidr.split("/")[1]);
      if (bits < 24 || !privateHost(a.address)) continue;
      const ip = a.address.split(".").reduce((n, p) => n * 256 + Number(p), 0);
      const size = 2 ** (32 - bits), net = ip - (ip % size);
      for (let i = 1; i < size - 1; i++) {
        const h = net + i;
        if (h !== ip) out.push([h >>> 24, (h >>> 16) & 255, (h >>> 8) & 255, h & 255].join("."));
      }
    }
  }
  return out;
}

export async function GET(req: Request) {
  const q = new URL(req.url).searchParams;
  const op = q.get("op");

  if (op === "discover") {
    const found = (await Promise.all(candidates().map(probe))).filter(Boolean);
    return Response.json({ found }, { headers: { "Cache-Control": "no-store" } });
  }

  const b = base(q.get("u"));
  if (!b) return Response.json({ error: "give u=http://<phone private IP>:8080" }, { status: 400 });

  try {
    if (op === "stats") {
      const r = await get(`${b.origin}/stats`, 1500);
      return new Response(await r.text(), { status: r.status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
    }
    if (op === "frame") {
      const r = await get(`${b.origin}/frame.jpg?t=${Date.now()}`, 3000);
      return new Response(await r.arrayBuffer(), { status: r.status, headers: { "Content-Type": "image/jpeg", "Cache-Control": "no-store" } });
    }
  } catch {
    return Response.json({ error: "phone unreachable" }, { status: 504 });
  }
  return Response.json({ error: "op must be stats, frame or discover" }, { status: 400 });
}
