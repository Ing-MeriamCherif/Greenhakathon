"use client";
import { useEffect, useReducer, useRef } from "react";
import type {
  BoardsState, CaptureInfo, LogLine, MapItem, MissionSnapshot, Preflight, StationConfig, Telemetry, TileResult, Vec3,
} from "./types";

/** Where the ground station is: ?station=..., the Next dev server's neighbour (port 3000 -> 8765), or this origin. */
export function stationBase(): string {
  if (typeof window === "undefined") return "";
  const q = new URLSearchParams(window.location.search).get("station");
  if (q) return q.replace(/\/$/, "");
  if (window.location.port === "3000") return `${window.location.protocol}//${window.location.hostname}:8765`;
  return window.location.origin;
}

export const wsUrl = (path: string) => stationBase().replace(/^http/, "ws") + path;

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(stationBase() + path, body === undefined ? { cache: "no-store" } : {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
  });
  if (!r.ok) {
    let msg = `${r.status} ${r.statusText}`;
    try { const j = await r.json(); if (j?.detail) msg = String(j.detail); } catch { /* not JSON */ }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export interface MissionMeta { id: string; status: string; error: string | null; summary: MissionSnapshot["summary"]; plan?: MissionSnapshot["plan"]; params?: MissionSnapshot["params"] }

export interface StationState {
  conn: "connecting" | "open" | "closed";
  boards: BoardsState;
  mission: MissionMeta | null;
  telemetry: Telemetry | null;
  trail: Vec3[];
  captures: Record<number, CaptureInfo>;
  tiles: Record<number, TileResult[]>;
  items: Record<number, MapItem>;
  mosaic: string | null;
  preflight: Preflight | null;
  log: LogLine[];
}

const EMPTY_BOARDS: BoardsState = { boards: [], active: null, selected: null };

const initial: StationState = {
  conn: "connecting", boards: EMPTY_BOARDS, mission: null, telemetry: null, trail: [], captures: {}, tiles: {}, items: {},
  mosaic: null, preflight: null, log: [],
};

type Msg = { type: string; [k: string]: unknown };
type Action = { type: "conn"; conn: StationState["conn"] } | { type: "msg"; msg: Msg };

const log = (s: StationState, kind: LogLine["kind"], text: string): LogLine[] =>
  [{ t: Date.now(), kind, text }, ...s.log].slice(0, 200);

function fromSnapshot(s: StationState, m: MissionSnapshot | null): StationState {
  if (!m) return s;
  const captures: Record<number, CaptureInfo> = {};
  m.captures.forEach((c) => { captures[c.seq] = c; });
  const items: Record<number, MapItem> = {};
  m.items.forEach((i) => { items[i.id] = i; });
  return { ...s, mission: { id: m.id, status: m.status, error: m.error, summary: m.summary, plan: m.plan, params: m.params },
    telemetry: m.telemetry, captures, items, tiles: {}, trail: [] };
}

function reduce(s: StationState, a: Action): StationState {
  if (a.type === "conn") return { ...s, conn: a.conn };
  const m = a.msg;
  switch (m.type) {
    case "hello": {
      const next = { ...s, boards: (m.boards as BoardsState) ?? EMPTY_BOARDS, preflight: (m.preflight as Preflight) ?? null };
      return fromSnapshot(next, m.mission as MissionSnapshot | null);
    }
    case "mission": {
      const id = m.mission as string;
      const fresh = !s.mission || s.mission.id !== id;
      const base = fresh ? { ...s, captures: {}, tiles: {}, items: {}, trail: [], mosaic: null } : s;
      const mission: MissionMeta = { ...(fresh ? { id, status: "", error: null, summary: null } : s.mission!), id,
        status: m.status as string, error: (m.error as string) ?? null,
        summary: (m.summary as MissionMeta["summary"]) ?? (fresh ? null : s.mission!.summary),
        plan: (m.plan as MissionMeta["plan"]) ?? (fresh ? undefined : s.mission!.plan),
        params: (m.params as MissionMeta["params"]) ?? (fresh ? undefined : s.mission!.params) };
      const kind = m.status === "error" ? "error" : m.status === "done" ? "ok" : "info";
      const text = m.status === "flying" ? `Mission ${id}: take-off` : m.status === "processing" ? "Landed: the board finishes the buffered photos"
        : m.status === "done" ? "Mission complete: map scored against ground truth" : m.status === "aborted" ? "Mission aborted"
        : m.status === "error" ? `Mission failed: ${m.error}` : `Mission ${m.status}`;
      return { ...base, mission, log: log(base, kind, text) };
    }
    case "telemetry": {
      const t = m as unknown as Telemetry;
      const last = s.trail[s.trail.length - 1];
      const p = t.pos;
      const trail = !last || Math.hypot(p[0] - last[0], p[1] - last[1], p[2] - last[2]) > 0.25 ? [...s.trail, p].slice(-6000) : s.trail;
      return { ...s, telemetry: t, trail };
    }
    case "capture": {
      const c = m as unknown as CaptureInfo & { thumb: string };
      const thumbs = Object.values(s.captures).filter((x) => x.thumb).sort((a, b) => b.seq - a.seq);
      const captures = { ...s.captures, [c.seq]: { ...c, thumb: `data:image/jpeg;base64,${c.thumb}` } };
      for (const old of thumbs.slice(6)) captures[old.seq] = { ...captures[old.seq], thumb: undefined };   // keep memory bounded
      return { ...s, captures, log: log(s, "info", `Photo ${c.seq + 1} (line ${c.line + 1}) captured${c.registration?.applied ? `, registered (${Math.hypot(c.registration.dx_m ?? 0, c.registration.dy_m ?? 0).toFixed(2)} m)` : ""}`) };
    }
    case "capture_status": {
      const seq = m.seq as number;
      const c = s.captures[seq];
      if (!c) return s;
      const upd: CaptureInfo = { ...c, status: m.status as CaptureInfo["status"] };
      if (typeof m.n_dets === "number") upd.n_dets = m.n_dets;
      if (typeof m.proc_s === "number") upd.proc_s = m.proc_s;
      if (typeof m.post_flight === "boolean") upd.post_flight = m.post_flight;
      const extra = m.status === "dropped" ? log(s, "warn", `Photo ${seq + 1} dropped: the board could not keep up${m.reason ? ` (${m.reason})` : ""}`)
        : m.status === "done" ? log(s, "ok", `Photo ${seq + 1}: ${upd.n_dets} detections in ${(upd.proc_s ?? 0).toFixed(2)} s on the board`) : s.log;
      const boards = m.board && typeof m.board === "object" ? { ...s.boards, boards: s.boards.boards.map((b) => b.id === (m.board as { id: string }).id ? (m.board as typeof b) : b) } : s.boards;
      return { ...s, captures: { ...s.captures, [seq]: upd }, log: extra, boards };
    }
    case "tile": {
      const t = m as unknown as TileResult;
      const c = s.captures[t.seq];
      const tiles = { ...s.tiles, [t.seq]: [...(s.tiles[t.seq] ?? []), t] };
      const keep = Object.keys(tiles).map(Number).sort((a, b) => b - a).slice(0, 6);
      const trimmed: Record<number, TileResult[]> = {};
      keep.forEach((k) => { trimmed[k] = tiles[k]; });
      const captures = c ? { ...s.captures, [t.seq]: { ...c, tiles_done: (c.tiles_done ?? 0) + 1, n_dets: (c.n_dets ?? 0) + t.dets.length } } : s.captures;
      return { ...s, tiles: trimmed, captures };
    }
    case "items": {
      const items = { ...s.items };
      (m.items as MapItem[]).forEach((i) => { items[i.id] = i; });
      return { ...s, items };
    }
    case "mosaic":
      return { ...s, mosaic: `data:image/jpeg;base64,${m.jpeg as string}` };
    case "boards": {
      const b = { boards: m.boards as BoardsState["boards"], active: m.active as string | null, selected: m.selected as string | null };
      const before = new Set(s.boards.boards.map((x) => x.id));
      const after = new Set(b.boards.map((x) => x.id));
      let l = s.log;
      b.boards.filter((x) => !before.has(x.id)).forEach((x) => { l = [{ t: Date.now(), kind: "ok" as const, text: `Board connected: ${x.device?.name ?? x.id} (${x.backend ?? "?"})` }, ...l]; });
      s.boards.boards.filter((x) => !after.has(x.id)).forEach((x) => { l = [{ t: Date.now(), kind: "warn" as const, text: `Board disconnected: ${x.device?.name ?? x.id}` }, ...l]; });
      return { ...s, boards: b, log: l.slice(0, 200) };
    }
    case "preflight":
      return { ...s, preflight: m as unknown as Preflight, log: log(s, m.error ? "error" : "ok", m.error ? `Preflight failed: ${m.error}` : `Preflight: ${m.lat_p50_ms} ms per tile (p50), ${m.lat_p95_ms} ms (p95) on the board`) };
    case "board_error":
      return { ...s, log: log(s, "error", `Board error on photo ${(m.seq as number) + 1}, tile ${m.tile}: ${m.message}`) };
    default:
      return s;
  }
}

/** Live state of the ground station over /ws/ui, with automatic reconnection. */
export function useStation() {
  const [state, dispatch] = useReducer(reduce, initial);
  const live = useRef<{ telemetry: Telemetry | null }>({ telemetry: null });
  useEffect(() => {
    let ws: WebSocket | null = null;
    let stop = false;
    let retry: ReturnType<typeof setTimeout> | undefined;
    const connect = () => {
      dispatch({ type: "conn", conn: "connecting" });
      ws = new WebSocket(wsUrl("/ws/ui"));
      ws.onopen = () => dispatch({ type: "conn", conn: "open" });
      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data as string) as Msg;
        if (msg.type === "telemetry") live.current.telemetry = msg as unknown as Telemetry;
        dispatch({ type: "msg", msg });
      };
      ws.onclose = () => {
        dispatch({ type: "conn", conn: "closed" });
        if (!stop) retry = setTimeout(connect, 1500);
      };
    };
    connect();
    const keep = setInterval(() => { if (ws?.readyState === WebSocket.OPEN) ws.send("k"); }, 20000);
    return () => { stop = true; clearInterval(keep); clearTimeout(retry); ws?.close(); };
  }, []);
  return { state, live };
}

export function useConfig() {
  const [cfg, set] = useReducer((_: { data: StationConfig | null; error: string | null }, v: { data: StationConfig | null; error: string | null }) => v,
    { data: null, error: null });
  useEffect(() => {
    let alive = true;
    const load = () => api<StationConfig>("/api/config").then((data) => alive && set({ data, error: null }))
      .catch((e: Error) => { if (alive) { set({ data: null, error: e.message }); setTimeout(load, 2000); } });
    load();
    return () => { alive = false; };
  }, []);
  return cfg;
}

export const CLASS_COLORS = ["#d4a373", "#e36fd0", "#4fd1c5", "#a9b8c9", "#c9c26a", "#4c86ff", "#ff8a1e"];

export const fmt = (v: number | null | undefined, d = 2, unit = "") =>
  v === null || v === undefined || Number.isNaN(v) ? "—" : `${v.toFixed(d)}${unit}`;
export const pct = (v: number | null | undefined, d = 1) => (v === null || v === undefined ? "—" : `${(v * 100).toFixed(d)} %`);
