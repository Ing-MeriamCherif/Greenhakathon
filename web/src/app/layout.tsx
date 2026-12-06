import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono, Instrument_Serif } from "next/font/google";
import "./globals.css";
import { SmoothScroll } from "@/components/ui/SmoothScroll";
import { Cursor } from "@/components/ui/Cursor";
import { Nav } from "@/components/ui/Nav";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
const instrument = Instrument_Serif({ variable: "--font-instrument-serif", subsets: ["latin"], weight: "400", style: ["normal", "italic"] });

export const metadata: Metadata = {
  title: { default: "CoastEye — Eyes for the coast", template: "%s · CoastEye" },
  description:
    "CoastEye sees the coast from orbit to the grain of sand: it finds litter, maps Posidonia, and tells machines, crews and conservation exactly where to act — and where not to touch.",
  openGraph: { title: "CoastEye — Eyes for the coast", description: "The machine cleans the sand, humans clean the rocks, and the Posidonia that protects us stays." },
};

export const viewport: Viewport = { themeColor: "#021015" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} ${instrument.variable} antialiased`}>
      <body className="grain min-h-dvh">
        <SmoothScroll />
        <Cursor />
        <Nav />
        {children}
      </body>
    </html>
  );
}
