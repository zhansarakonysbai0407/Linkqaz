import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    cssCodeSplit: false,
    rollupOptions: {
      output: {
        entryFileNames: "assets/index.js",
        chunkFileNames: "assets/chunk-[name]-[hash].js",
        assetFileNames: (assetInfo) => (
          assetInfo.name?.endsWith(".css")
            ? "assets/index.css"
            : "assets/[name]-[hash][extname]"
        ),
      },
    },
  },
});
