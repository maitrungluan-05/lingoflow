import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      // In development, proxy API calls to the local backend
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    // Code splitting: each route becomes a separate chunk
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("node_modules")) {
            if (id.includes("react-dom") || id.includes("/react/")) return "vendor";
            if (id.includes("react-router")) return "router";
            if (id.includes("@tanstack")) return "query";
            if (id.includes("framer-motion")) return "motion";
            if (id.includes("recharts")) return "charts";
            if (id.includes("@radix-ui")) return "ui";
          }
          return undefined;
        },
      },
    },
    // Generate source maps for production debugging
    sourcemap: true,
    // Target modern browsers only (matches Vite default)
    target: "esnext",
  },
});
