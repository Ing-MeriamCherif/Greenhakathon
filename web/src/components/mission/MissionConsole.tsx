"use client";
import { useCallback, useMemo, useState } from "react";
import Scene3D from "./Scene3D";
import { BoardPanel, CameraFeed, Card, EventLog, History, MapView, Planner, Report, TelemetryPanel } from "./Panels";
import { stationBase, useConfig, useStation } from "./station";
import type { Plan } from "./types";

const RUNNING = new Set(["ready", "flying", "processing"]);

export default function MissionConsole({ embedded = false }: { embedded?: boolean }) {
  const { data: cfg, error } = useConfig();
  const { state, live } = useStation();
  const [draft, setDraft] = useState<Plan | undefined>();
  const [follow, setFollow] = useState(true);
  const [showGt, setShowGt] = useState(false);
  const [showFp, setShowFp] = useState(true);
  const onPlan = useCallback((p: Plan | undefined) => setDraft(p), []);
  const captures = useMemo(() => Object.values(state.captures).sort((a, b) => a.seq - b.seq), [state.captures]);
  const items = useMemo(() => Object.values(state.items), [state.items]);
  const mission = state.mission;
  const running = !!mission && RUNNING.has(mission.status);
  const plan = running || mission?.summary ? mission?.plan ?? draft : draft;
  const active = state.boards.boards.find((b) => b.id === state.boards.active) ?? null;
  const matched = useMemo(() => {
    const sc = mission?.summary?.score;
    return sc ? { tp: new Set(sc.matches.map((m) => m.item)), missed: new Set(sc.missed_gt) } : undefined;
  }, [mission?.summary]);

  if (!cfg) {
    return (
      <div className={`grid place-items-center px-6 text-center ${embedded ? "py-24" : "min-h-dvh"}`}>
        <div>
          <p className="hud text-shallow">Ground station</p>
          <h1 className="mt-3 font-serif text-4xl">Waiting for the ground station…</h1>
          <p className="mt-3 text-sm text-mist">{error ? `${error}. ` : ""}Start it with <span className="font-mono text-foam">python -m sim.server</span> ({stationBase() || "this host"}).</p>
        </div>
      </div>
    );
  }

  return (
    <div className={embedded ? "mt-8" : "min-h-dvh px-3 pb-16 pt-24 md:px-6"}>
      <div className={embedded ? "" : "mx-auto max-w-[1700px]"}>
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <p className="hud text-shallow">Mission · {cfg.field.site.name} · held-out drone imagery</p>
            <h1 className={`mt-2 font-serif ${embedded ? "text-3xl md:text-4xl" : "text-4xl md:text-6xl"}`}>Survey flight, <span className="italic text-leaf">board in the loop</span></h1>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className={`glass rounded-full px-3 py-1.5 ${state.conn === "open" ? "text-leaf" : "text-[#ffb02e]"}`}>Station {state.conn}</span>
            <span className="glass rounded-full px-3 py-1.5 text-mist">Model {cfg.model.file} · {cfg.model.size_mb} MB · {cfg.model.sha256.slice(0, 10)}</span>
            <span className="glass rounded-full px-3 py-1.5 text-mist">{cfg.gt.length} litter items on the ground</span>
          </div>
        </div>

        <div className="mt-6 grid gap-3 xl:grid-cols-[340px_minmax(0,1fr)_360px]">
          <div className="space-y-3">
            <Planner cfg={cfg} running={running} activeBoard={active} preflight={state.preflight} onPlan={onPlan} />
          </div>

          <div className="space-y-3">
            <Card title="3D view · true drone pose" right={
              <div className="flex gap-1.5 text-[11px]">
                {([["Follow drone", follow, setFollow], ["Photo footprints", showFp, setShowFp], ["Ground truth", showGt, setShowGt]] as const).map(([l, v, s]) => (
                  <button key={l} onClick={() => s(!v)} className={`rounded-full px-2.5 py-1 ${v ? "bg-foam text-abyss" : "border hairline text-mist"}`}>{l}</button>
                ))}
              </div>}>
              <div className="relative h-[52vh] min-h-[380px] overflow-hidden rounded-xl" data-lenis-prevent>
                <Scene3D cfg={cfg} textureUrl={`${stationBase()}/api/field/texture.jpg`} plan={plan} live={live} trail={state.trail}
                  captures={captures} items={items} showGt={showGt} follow={follow} showFootprints={showFp} />
                <div className="pointer-events-none absolute bottom-2 left-2 flex flex-wrap gap-2 text-[10px] text-foam/90">
                  <span className="rounded bg-abyss/70 px-1.5 py-0.5">dashed = plan · green = flown</span>
                  <span className="rounded bg-abyss/70 px-1.5 py-0.5">footprints: amber queued · cyan on the board · green done · red dropped</span>
                  <span className="rounded bg-abyss/70 px-1.5 py-0.5">pins = mapped litter</span>
                </div>
              </div>
            </Card>
            <div className="grid gap-3 lg:grid-cols-2">
              <CameraFeed cfg={cfg} captures={captures} tiles={state.tiles} />
              <MapView cfg={cfg} items={items} mosaic={state.mosaic} captures={captures} matched={matched} />
            </div>
          </div>

          <div className="space-y-3">
            <BoardPanel cfg={cfg} boards={state.boards} queue={state.telemetry?.queue ?? 0} />
            <TelemetryPanel t={state.telemetry} captures={captures} status={mission?.status} />
            <EventLog log={state.log} />
          </div>

          {mission?.summary && <Report s={mission.summary} missionId={mission.id} />}
          <History refresh={mission?.status ?? ""} />
        </div>
      </div>
    </div>
  );
}
