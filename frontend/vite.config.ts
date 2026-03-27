import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/ingest": "http://127.0.0.1:8000",
      "/graph": "http://127.0.0.1:8000",
      "/jobs": "http://127.0.0.1:8000",
      "/recommendations": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
      "/export": "http://127.0.0.1:8000",
    },
  },
});
