import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const root = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  build: { rollupOptions: { output: { entryFileNames: "[name].js" } } },
  resolve: {
    alias: {
      "@shared": path.resolve(root, "src/shared"),
    },
  },
});
