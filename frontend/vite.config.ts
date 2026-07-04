import { defineConfig } from "vite";

// Dev: Vite serves the SPA on :5173 and proxies /api to the FastAPI server.
// Build: `npm run build` emits to dist/, which FastAPI serves at /.
export default defineConfig({
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
});
