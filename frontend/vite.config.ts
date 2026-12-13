/// <reference types="vitest" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the browser calls /api on the Vite server, which forwards to
// FastAPI. Same-origin requests mean no CORS setup is needed locally.
const apiTarget = process.env.API_PROXY_TARGET ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": apiTarget } },
  preview: { proxy: { "/api": apiTarget } },
  test: { include: ["src/**/*.test.ts"], environment: "node" },
});
