import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
const proxy = {
  "/api": {
    target: process.env.API_PROXY_TARGET || "http://127.0.0.1:8000",
    changeOrigin: true,
  },
};
// Allow only this sandbox's platform-managed preview hostname. Localhost and
// IP addresses retain Vite's built-in handling; no global host/CORS bypass.
const sandboxId = process.env.E2B_SANDBOX_ID;
const allowedHosts = sandboxId ? [`5173-${sandboxId}.e2b.app`] : [];
const previewServer = {
  host: "0.0.0.0",
  port: 5173,
  strictPort: true,
  allowedHosts,
  proxy,
};
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { ...previewServer },
  preview: { ...previewServer },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes("node_modules")) return;
          if (
            /recharts|d3-|victory-vendor|@reduxjs|redux|immer|reselect/.test(id)
          )
            return "charts";
          if (id.includes("lucide-react")) return "icons";
          return "vendor";
        },
      },
    },
  },
});
