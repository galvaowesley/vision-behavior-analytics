import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The backend base URL; the dev server proxies API and WebSocket calls to it.
const BACKEND = process.env.VBA_BACKEND ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: BACKEND, changeOrigin: true },
      "/health": { target: BACKEND, changeOrigin: true },
      "/ws": { target: BACKEND, ws: true, changeOrigin: true },
    },
  },
});
