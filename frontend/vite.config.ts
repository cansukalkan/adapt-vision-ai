import { defineConfig } from "vitest/config";

// Geliştirme sırasında (npm run dev) /api istekleri yerel FastAPI'ye yönlendirilir.
// Demo/üretimde build çıktısı (dist/) doğrudan FastAPI tarafından sunulur.
export default defineConfig({
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
    chunkSizeWarningLimit: 800,
    rollupOptions: {
      // Dört sayfa: Muayene (/), Ajanlar (/ajanlar/), Deneyler (/deneyler/), Proje (/proje/). 3D kodu yalnız Ajanlar'da yüklenir.
      input: { muayene: "index.html", ajanlar: "ajanlar/index.html", deneyler: "deneyler/index.html", proje: "proje/index.html" },
    },
  },
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
