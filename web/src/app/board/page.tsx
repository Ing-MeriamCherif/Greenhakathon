import type { Metadata } from "next";
import { BoardShell } from "@/components/board/BoardShell";

export const metadata: Metadata = { title: "Onboard computer" };

/** Opened on the phone: it becomes the drone's onboard computer for the simulated mission. */
export default function BoardPage() {
  return <BoardShell />;
}
