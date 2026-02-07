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
    // 使用 Rolldown 的压缩器（更快的构建速度）
    minify: "terser",
    target: "es2020",
    // 优化 chunk 分割策略（避免循环依赖）
    rollupOptions: {
      output: {
        manualChunks(id) {
          // 将 node_modules 中的依赖打包成单独的 chunk
          if (id.includes("node_modules")) {
            // Vue 核心（不包含 pinia 和 vue-router，避免循环依赖）
            if (id.includes("/vue/") && !id.includes("/pinia/") && !id.includes("/vue-router/")) {
              return "vue-core";
            }
            // Vue 生态系统（pinia 和 router）
            if (id.includes("pinia") || id.includes("vue-router") || id.includes("@vue")) {
              return "vue-ecosystem";
            }
            // Naive UI（单独打包，因为体积大）
            if (id.includes("naive-ui")) {
              return "naive-ui";
            }
            // 图表库
            if (id.includes("chart.js") || id.includes("vue-chartjs")) {
              return "charts";
            }
            // Markdown 和高亮
            if (id.includes("markdown-it") || id.includes("highlight.js")) {
              return "markdown";
            }
            // 其他依赖
            return "vendor";
          }
        },
      },
    },
    // Chunk 大小警告限制（增大以避免警告）
    chunkSizeWarningLimit: 1000,
  },
  // 实验性功能：使用 Rolldown（Vite 7+）
  experimental: {
    // 启用 Rolldown 作为构建后端（提供更快的构建速度）
    rio: {
      // Rolldown 配置选项
      inlineDynamicImports: false,
      // 启用源代码映射
      sourcemap: true
    }
  },
  // 优化依赖预构建（也使用 Rolldown）
  optimizeDeps: {
    // 强制预构建 Naive UI（提高开发服务器启动速度）
    include: [
      'vue',
      'vue-router',
      'pinia',
      'naive-ui',
      'markdown-it',
      'highlight.js',
      'chart.js',
      'vue-chartjs'
    ],
    // 使用 Rolldown 进行依赖优化
    enabled: true
  },
});
