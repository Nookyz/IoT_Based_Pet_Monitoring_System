/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react()],
    server: {
      // In development the browser talks to Vite, which forwards /api to the Backend (no CORS needed).
      proxy: { "/api": env.VITE_BACKEND_URL || "http://localhost:8000" },
    },
    test: {
      environment: "jsdom",
      setupFiles: ["tests/setup.ts"],
      include: ["tests/**/*.test.{ts,tsx}"],
    },
  };
});
