import { data } from "@/lib/data";
import { Hero } from "@/components/sections/Hero";
import { Paradox } from "@/components/sections/Paradox";
import { Descent } from "@/components/sections/Descent";
import { Models } from "@/components/sections/Models";
import { Guard } from "@/components/sections/Guard";
import { Atlas } from "@/components/sections/Atlas";
import { Impact } from "@/components/sections/Impact";
import { Footer, Limits } from "@/components/sections/Footer";
import { Preloader } from "@/components/ui/Preloader";
import { DepthRail } from "@/components/ui/DepthRail";

export default function Home() {
  const frames = data.drone;
  const hero = frames.find((f) => f.id === data.featured) ?? frames[0];
  const kerk = data.sat.find((s) => s.id === "kerkennah") ?? data.sat[0];
  return (
    <main>
      <Preloader />
      <DepthRail />
      <Hero />
      <Paradox deadShare={0.271} litterShare={0.051} tiles={2946} />
      <Descent sat={kerk} frame={hero} />
      <Models m={data.metrics} sample={hero.id} chip="djerba_west" />
      <Guard frames={frames} summary={data.guard} featured={data.featured} />
      <Atlas sites={data.sat} />
      <Impact />
      <Limits />
      <Footer />
    </main>
  );
}
