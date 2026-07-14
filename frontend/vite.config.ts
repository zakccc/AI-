import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// GitHub Pages 可设置为 /仓库名/，本地开发用 /
export default defineConfig({
  plugins: [react()],
  base: process.env.VITE_BASE || "/",
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
