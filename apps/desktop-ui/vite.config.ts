import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Tauri v2 drives this config in two modes:
 * - `npm run dev` serves on the fixed port declared in `src-tauri/tauri.conf.json`
 *   (`strictPort`, so a busy port fails loudly instead of silently moving);
 * - `npm run build` writes the static bundle the shell embeds (`build.outDir`).
 *
 * `src-tauri/**` is excluded from the watcher so the Rust build's own target
 * churn cannot trigger a frontend reload loop.
 */
export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
    watch: { ignored: ["**/src-tauri/**"] },
  },
  envPrefix: ["VITE_", "TAURI_ENV_"],
  build: {
    outDir: "dist",
    emptyOutDir: true,
    target: "es2021",
  },
});
