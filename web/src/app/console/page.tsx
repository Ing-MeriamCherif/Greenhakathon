import type { Metadata } from "next";
import { data } from "@/lib/data";
import { Console } from "@/components/console/Console";

export const metadata: Metadata = { title: "Operator console" };

export default function ConsolePage() {
  return <Console data={data} />;
}
