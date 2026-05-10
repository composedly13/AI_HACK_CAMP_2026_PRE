// frontend/vite.config.ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [
    react(),
    // 플러그인 목록에 Tailwind를 추가.
    tailwindcss(),
  ],
  server: {
    host: "0.0.0.0",
    port: 5173,
    watch: {
      usePolling: true, // 👈 도커에서 파일 변화를 강제로 계속 감시하게 만드는 옵션입니다!
    },
    proxy: {
      "/api": {
        target: "http://app:8000",
        changeOrigin: true,
        // 아래 rewrite 부분을 꼭 추가해 주세요!
        // '/api/beds'라고 요청하면 백엔드에는 '/beds'라고 보내주는 마법입니다.
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
