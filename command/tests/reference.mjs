// Run with the repository's locked Vite and Chromium.
import { build } from "vite";
import { createRequire } from "node:module";
import { writeFile } from "node:fs/promises";
import path from "node:path";

const [url, w, h, format, dir, ...frames] = process.argv.slice(2);
const root = process.cwd();
const file = "farm.cjs";
await build({
  configFile: false,
  logLevel: "error",
  resolve: { alias: { "@shared": path.resolve("src/shared") } },
  build: {
    outDir: "out/comparison",
    emptyOutDir: false,
    lib: { entry: "src/engine/frame-farm.ts", fileName: () => file, formats: ["cjs"] },
    rollupOptions: { external: [/^node:/, "playwright"] },
  },
});
const { openFarmPage } = createRequire(import.meta.url)(path.resolve(root, "out/comparison", file));
const page = await openFarmPage(
  {
    width: +w,
    height: +h,
    fps: 30,
    background: format === "png" ? "transparent" : "#121623",
  },
  url,
);
try {
  const start = process.hrtime.bigint();
  for (const [index, frame] of frames.entries()) {
    const data = await page.capture(+frame);
    if (dir !== "-") await writeFile(path.join(dir, index + 6 + "." + format), data);
  }
  console.log(String(process.hrtime.bigint() - start));
} finally {
  await page.close();
}
