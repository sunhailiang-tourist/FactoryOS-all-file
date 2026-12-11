/**
 * Vite 构建配置。
 * 作用：开发服务器与代理到 ARW API。
 * 关联：后端默认 :8787。
 */
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5177,
    proxy: {
      "/health": "http://127.0.0.1:8787",
      "/api": "http://127.0.0.1:8787",
    },
  },
});
