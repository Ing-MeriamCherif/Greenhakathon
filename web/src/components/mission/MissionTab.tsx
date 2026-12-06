"use client";
import dynamic from "next/dynamic";

// The mission talks to the ground station from the browser only (WebSocket, WebGL): no server render.
const MissionConsole = dynamic(() => import("./MissionConsole"), {
  ssr: false,
  loading: () => <p className="hud mt-10 text-center text-mist">Connecting to the ground station…</p>,
});

/** "Mission · sim" tab of the operator console: simulated survey flight with the board in the loop. */
export function MissionTab() {
  return <MissionConsole embedded />;
}
