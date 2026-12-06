import type { Action, DroneFrame } from "./types";

export const GSD = 0.0016; // m per px (≈5 m flight, 640 px tile ≈ 1 m)

/** litter items with the action of the cell they fall in, positioned in metres from the frame's bottom-left */
export function picks(f: Pick<DroneFrame, "litter" | "cells" | "w" | "h">) {
  return f.litter.map((l, i) => {
    const cx = l.poly.reduce((a, p) => a + p[0], 0) / l.poly.length, cy = l.poly.reduce((a, p) => a + p[1], 0) / l.poly.length;
    const cell = f.cells.find((c) => cx >= c.box[0] && cx < c.box[2] && cy >= c.box[1] && cy < c.box[3]);
    return { i: i + 1, cls: l.cls, conf: l.conf, action: (cell?.action ?? "HUMAN") as Action, x: cx * f.w * GSD, y: (1 - cy) * f.h * GSD };
  });
}

export function download(name: string, text: string, type: string) {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export function zonesGeojson(f: Pick<DroneFrame, "id" | "cells" | "w" | "h">, note = "local metres from frame bottom-left; add drone GPS for EPSG:4326") {
  return JSON.stringify({
    type: "FeatureCollection", crs_note: note,
    features: f.cells.map((c) => ({
      type: "Feature", properties: { frame: f.id, action: c.action, reason: c.reason, litter_items: c.n, ...c.frac },
      geometry: { type: "Polygon", coordinates: [[[c.box[0], c.box[1]], [c.box[2], c.box[1]], [c.box[2], c.box[3]], [c.box[0], c.box[3]], [c.box[0], c.box[1]]].map(([x, y]) => [+(x * f.w * GSD).toFixed(3), +((1 - y) * f.h * GSD).toFixed(3)])] },
    })),
  }, null, 1);
}

export function pickCsv(f: Pick<DroneFrame, "litter" | "cells" | "w" | "h">) {
  return ["item,class,confidence,action,x_m,y_m", ...picks(f).map((p) => `${p.i},${p.cls},${p.conf ?? ""},${p.action},${p.x.toFixed(3)},${p.y.toFixed(3)}`)].join("\n");
}
