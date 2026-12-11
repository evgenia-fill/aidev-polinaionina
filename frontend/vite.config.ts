import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Прокси на backend для локальной разработки: фронт ходит на /api/v1,
// Vite перенаправляет запросы на FastAPI (см. README).
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
      "/uploads": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
