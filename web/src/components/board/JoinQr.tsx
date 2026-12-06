"use client";
import { useMemo } from "react";
import qrcode from "qrcode-generator";

/** QR code of the board page: the phone scans it, the page opens with ?auto=1, loads the model and joins the station. */
export function JoinQr({ url, size = 132 }: { url: string; size?: number }) {
  const cells = useMemo(() => {
    const q = qrcode(0, "M");
    q.addData(url);
    q.make();
    const n = q.getModuleCount(), dark: [number, number][] = [];
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) dark.push([c, r]);
    return { n, dark };
  }, [url]);
  const m = 2;   // quiet zone, in modules
  return (
    <svg viewBox={`${-m} ${-m} ${cells.n + 2 * m} ${cells.n + 2 * m}`} width={size} height={size} role="img" aria-label={`QR code: ${url}`}
      className="shrink-0 rounded-xl bg-foam" shapeRendering="crispEdges">
      {cells.dark.map(([x, y]) => <rect key={`${x}-${y}`} x={x} y={y} width={1} height={1} fill="#021015" />)}
    </svg>
  );
}

/** The address the phone should open: the station's LAN IP (not localhost) and port, with ?auto=1. */
export function boardJoinUrl(lan: string[] | undefined, port: number | undefined) {
  const host = lan?.[0] ?? (typeof window !== "undefined" ? window.location.hostname : "localhost");
  return `http://${host}:${port ?? 8765}/board/?auto=1`;
}
