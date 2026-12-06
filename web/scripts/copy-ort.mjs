// Copies the onnxruntime-web runtime (script + WebAssembly) to public/ort/ for the board page.
// It is loaded as a plain script (window.ort) so the bundler never touches the WebAssembly files.
import { copyFileSync, mkdirSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "..", "node_modules", "onnxruntime-web", "dist");
const dst = join(here, "..", "public", "ort");
const files = ["ort.all.min.js", "ort-wasm-simd-threaded.jsep.mjs", "ort-wasm-simd-threaded.jsep.wasm",
  "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"];
mkdirSync(dst, { recursive: true });
for (const f of files) {
  if (!existsSync(join(src, f))) throw new Error(`onnxruntime-web is missing ${f}: run npm install`);
  copyFileSync(join(src, f), join(dst, f));
}
console.log(`onnxruntime-web -> public/ort (${files.length} files)`);
