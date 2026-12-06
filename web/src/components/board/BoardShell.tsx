"use client";
import dynamic from "next/dynamic";

const BoardClient = dynamic(() => import("./BoardClient"), { ssr: false });

export function BoardShell() {
  return <BoardClient />;
}
