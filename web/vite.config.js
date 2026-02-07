import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { fileURLToPath, URL } from "node:url";
import AutoImport from "unplugin-auto-import/vite";
import Components from "unplugin-vue-components/vite";
import { NaiveUiResolver } from "unplugin-vue-components/resolvers";

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    AutoImport({
      imports: [
        "vue",
        "vue-router",
        "pinia",
        {
          "naive-ui": [
            "useDialog",
            "useMessage",
            "useNotification",
            "useLoadingBar",
          ],
        },
      ],
      dts: "src/auto-imports.d.ts",
    }),
    Components({
      resolvers: [NaiveUiResolver()],
      dts: "src/components.d.ts",
    }),
  ],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    assetsDir: "assets",
    // 使用 esbuild 压缩器（Vite 默认，速度最快）
    minify: "esbuild",
    target: "es2020",
    // 完全禁用 sourcemap（生产环境不需要，大幅提升构建速度）
    sourcemap: false,
    // 禁用 CSS code splitting（减少构建开销）
    cssCodeSplit: false,
    // 禁用压缩大小报告（减少统计开销）
    reportCompressedSize: false,
    // Chunk 大小警告限制
    chunkSizeWarningLimit: 3000,
  },
  // 移除实验性 Rolldown（使用传统 Rollup，更稳定）
  // experimental: { rio: {...} }
});
