import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  // In development, target the local FastAPI server by default (http://localhost:8000),
  // falling back to VITE_API_BASE_URL if explicitly provided.
  const apiTarget = (env.VITE_API_BASE_URL || "http://127.0.0.1:8000")
    .trim()
    .replace(/\/+$/, "");

  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        // Proxy /api and /health through Vite in local dev using VITE_API_BASE_URL
        // so browser requests stay same-origin (avoiding CORS blocks on localhost).
        "/api": {
          target: apiTarget,
          changeOrigin: true,
          secure: true,
        },
        "/health": {
          target: apiTarget,
          changeOrigin: true,
          secure: true,
        },
      },
    },
  };
});
