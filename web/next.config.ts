import type { NextConfig } from "next";

// Cache Components is off on purpose: it keeps hidden routes mounted (React Activity),
// which would leave the 3D ocean scene alive behind the console. Every page here is static anyway.
// CE_STATIC=1 (npm run build:static) writes a plain static site to out/, which the Raspberry Pi serves itself:
//   python edge/coasteye_edge.py ... --site web/out
// Files named *.server.ts (the phone bridge, src/app/api/phone/route.server.ts) need a running Next server,
// so they are routes only in `next dev` / `next start`; the static export ignores them.
const nextConfig: NextConfig = {
  ...(process.env.CE_STATIC ? { output: "export" as const } : {}),
  pageExtensions: process.env.CE_STATIC ? ["tsx", "ts", "jsx", "js"] : ["server.ts", "tsx", "ts", "jsx", "js"],
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
