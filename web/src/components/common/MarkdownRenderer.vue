<template>
  <div
    class="markdown-renderer"
    v-html="renderedContent"
  />
</template>

<script setup>
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import DOMPurify from 'dompurify'
import 'highlight.js/styles/github-dark.css'

const props = defineProps({
  // Markdown 内容
  content: {
    type: String,
    default: ''
  },
  // 代码高亮主题（可选）
  highlightTheme: {
    type: String,
    default: 'github-dark'
  }
})

// Markdown 渲染器实例
const md = new MarkdownIt({
  html: true, // 启用 HTML 标签
  linkify: true, // 自动转换 URL 为链接
  typographer: true, // 启用排版优化
  highlight (str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(str, { language: lang, ignoreIllegals: true }).value}</code></pre>`
      } catch (_) {
        // 忽略高亮错误
      }
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(str)}</code></pre>`
  }
})

// 渲染后的内容（使用 DOMPurify 防止 XSS 攻击）
const renderedContent = computed(() => {
  if (!props.content) return ''
  const rawHtml = md.render(props.content)
  // 使用 DOMPurify 清理 HTML，防止 XSS 攻击
  return DOMPurify.sanitize(rawHtml)
})
</script>

<style scoped>
.markdown-renderer {
  /* 容器样式 */
}

/* Markdown 内容样式 */
.markdown-renderer :deep(h1),
.markdown-renderer :deep(h2),
.markdown-renderer :deep(h3),
.markdown-renderer :deep(h4) {
  margin: 16px 0 8px 0;
  font-weight: 600;
}

.markdown-renderer :deep(h1) {
  font-size: 24px;
  border-bottom: 1px solid #e4e7ed;
  padding-bottom: 8px;
}

.markdown-renderer :deep(h2) {
  font-size: 20px;
  border-bottom: 1px solid #e4e7ed;
  padding-bottom: 6px;
}

.markdown-renderer :deep(h3) {
  font-size: 18px;
}

.markdown-renderer :deep(h4) {
  font-size: 16px;
}

.markdown-renderer :deep(h5) {
  font-size: 14px;
}

.markdown-renderer :deep(h6) {
  font-size: 13px;
}

.markdown-renderer :deep(p) {
  margin: 8px 0;
  line-height: 1.6;
}

.markdown-renderer :deep(ul),
.markdown-renderer :deep(ol) {
  margin: 8px 0;
  padding-left: 24px;
  line-height: 1.6;
}

.markdown-renderer :deep(li) {
  margin: 4px 0;
}

.markdown-renderer :deep(code) {
  font-family: "Consolas", "Monaco", "Courier New", monospace;
  font-size: 13px;
  background-color: #f4f4f5;
  padding: 2px 6px;
  border-radius: 3px;
}

.markdown-renderer :deep(pre) {
  margin: 12px 0;
  padding: 12px;
  background-color: #1e1e1e;
  border-radius: 4px;
  overflow-x: auto;
}

.markdown-renderer :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: #d4d4d4;
}

.markdown-renderer :deep(blockquote) {
  margin: 12px 0;
  padding: 8px 16px;
  border-left: 4px solid #409eff;
  background-color: #f4f4f5;
  color: #606266;
}

.markdown-renderer :deep(table) {
  margin: 12px 0;
  border-collapse: collapse;
  width: 100%;
}

.markdown-renderer :deep(table th),
.markdown-renderer :deep(table td) {
  border: 1px solid #e4e7ed;
  padding: 8px 12px;
  text-align: left;
}

.markdown-renderer :deep(table th) {
  background-color: #f5f7fa;
  font-weight: 600;
}

.markdown-renderer :deep(table tr:hover) {
  background-color: #f5f7fa;
}

.markdown-renderer :deep(img) {
  max-width: 100%;
  height: auto;
}

.markdown-renderer :deep(a) {
  color: #409eff;
  text-decoration: none;
}

.markdown-renderer :deep(a:hover) {
  text-decoration: underline;
}

.markdown-renderer :deep(hr) {
  margin: 16px 0;
  border: none;
  border-top: 1px solid #e4e7ed;
}

/* 深色模式适配（可选） */
@media (prefers-color-scheme: dark) {
  .markdown-renderer :deep(code) {
    background-color: #3a3a3a;
    color: #e0e0e0;
  }

  .markdown-renderer :deep(blockquote) {
    background-color: #2a2a2a;
    color: #a0a0a0;
    border-left-color: #64b4ff;
  }
}
</style>
