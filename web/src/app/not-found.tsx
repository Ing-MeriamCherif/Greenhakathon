import Link from "next/link";
import { LogoMark } from "@/components/ui/Logo";

export default function NotFound() {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center px-6 text-center">
      <LogoMark size={96} />
      <p className="hud mt-8 text-shallow">404 · Off the map</p>
      <h1 className="mt-4 font-serif text-6xl md:text-8xl">Nothing here <span className="italic text-leaf">but sea.</span></h1>
      <Link href="/" className="mt-10 rounded-full bg-foam px-6 py-3 text-abyss">Back to the shore →</Link>
    </main>
  );
}
