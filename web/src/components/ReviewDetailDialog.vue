<template>
  <el-dialog
    v-model="visible"
    title="审查详情"
    width="80%"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <div v-if="detail" v-loading="loading">
      <!-- 基本信息 -->
      <el-descriptions :column="2" border>
        <el-descriptions-item label="项目名称">
          {{ detail.project_name }}
        </el-descriptions-item>
        <el-descriptions-item label="作者/用户">
          {{ detail.author || detail.user_id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailType !== 'file'" label="分支">
          {{ detail.source_branch || detail.branch || '-' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detail.target_branch" label="目标分支">
          {{ detail.target_branch }}
        </el-descriptions-item>
        <el-descriptions-item label="时间">
          {{ detail.updated_at || detail.created_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="分数">
          <el-tag :type="getScoreType(detail.score)">
            {{ detail.score?.toFixed(1) || '-' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="detail.url" label="链接" :span="2">
          <el-link :href="detail.url" target="_blank" type="primary">
            {{ detail.url }}
            <el-icon><Right /></el-icon>
          </el-link>
        </el-descriptions-item>
        <!-- 文件审查特有: 新增/删除行数 -->
        <el-descriptions-item v-if="detailType === 'file' && detail.additions !== undefined" label="新增行数">
          {{ detail.additions || 0 }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailType === 'file' && detail.deletions !== undefined" label="删除行数">
          {{ detail.deletions || 0 }}
        </el-descriptions-item>
        <!-- 状态信息 -->
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(detail.status)">
            {{ getStatusText(detail.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="detail.processed_by" label="处理人">
          {{ detail.processed_by }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detail.process_note" label="处理备注" :span="2">
          {{ detail.process_note }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- 文件审查特有: 文件列表 -->
      <div v-if="detailType === 'file' && detail.file_paths && detail.file_paths.length > 0" style="margin-top: 20px;">
        <h4>审查文件</h4>
        <el-space wrap>
          <el-tag v-for="file in detail.file_paths" :key="file" style="margin: 5px;">
            {{ file }}
          </el-tag>
        </el-space>
      </div>

      <!-- 提交信息 -->
      <div v-if="detail.commit_messages" style="margin-top: 20px;">
        <h4>提交信息</h4>
        <div class="commit-messages">{{ formatCommitMessages(detail.commit_messages) }}</div>
      </div>

      <!-- 审查结果 -->
      <div style="margin-top: 20px;">
        <h4>审查结果</h4>
        <div class="review-content markdown-content" v-html="renderMarkdown(detail.review_result)"></div>
      </div>

      <!-- 处理表单 -->
      <div v-if="detail.status !== 'processed'" style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e4e7ed;">
        <h4>标记为已处理</h4>
        <el-form :model="processForm" label-width="80px">
          <el-form-item label="备注">
            <el-input
              v-model="processForm.note"
              type="textarea"
              :rows="3"
              placeholder="请输入处理备注（可选）"
            />
          </el-form-item>
        </el-form>
      </div>
    </div>

    <template #footer>
      <el-space>
        <el-button @click="handleClose">关闭</el-button>
        <el-button
          v-if="detail && detail.url"
          type="info"
          @click="openUrl(detail.url)"
        >
          查看源链接
        </el-button>
        <el-button type="primary" @click="exportDetail" :icon="Download">导出</el-button>
        <el-button
          v-if="detail && detail.status !== 'processed'"
          type="success"
          @click="handleProcessReview"
          :loading="processLoading"
        >
          标记为已处理
        </el-button>
      </el-space>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { Right, Download } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { reviewApi } from '@/api/review'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import 'highlight.js/styles/github-dark.css'

// Markdown 渲染器
const md = new MarkdownIt({
  highlight: function (str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(str, { language: lang, ignoreIllegals: true }).value}</code></pre>`
      } catch (__) {}
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(str)}</code></pre>`
  }
})

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  detail: {
    type: Object,
    default: null
  },
  detailType: {
    type: String,
    default: 'mr' // 'mr', 'push', 'file', 'history'
  }
})

const emit = defineEmits(['update:modelValue', 'processed'])

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

const loading = ref(false)
const processLoading = ref(false)
const processForm = ref({
  note: ''
})

// 当详情改变时，重置备注表单
watch(() => props.detail, () => {
  processForm.value.note = ''
})

const handleClose = () => {
  visible.value = false
}

const openUrl = (url) => {
  if (url) {
    window.open(url, '_blank')
  }
}

const getScoreType = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 'info'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

const getStatusType = (status) => {
  if (status === 'processed') return 'success'
  return 'warning'  // pending
}

const getStatusText = (status) => {
  if (status === 'processed') return '已处理'
  return '未处理'
}

const handleProcessReview = async () => {
  if (!props.detail) return

  processLoading.value = true
  try {
    await reviewApi.updateLogStatus(props.detail.id, {
      type: props.detailType,
      status: 'processed',
      process_note: processForm.value.note
    })

    ElMessage.success('已标记为已处理')

    // 关闭弹窗
    visible.value = false

    // 通知父组件刷新列表
    emit('processed')
  } catch (error) {
    console.error('更新状态失败:', error)
    ElMessage.error('更新状态失败')
  } finally {
    processLoading.value = false
  }
}

const renderMarkdown = (content) => {
  if (!content) return ''
  return md.render(content)
}

const formatCommitMessages = (messages) => {
  if (!messages) return '-'
  try {
    if (typeof messages === 'string') {
      // 尝试解析 JSON
      const parsed = JSON.parse(messages)
      if (Array.isArray(parsed)) {
        return parsed.map(m => `- ${m.message || m}`).join('\n')
      }
      return messages
    }
    if (Array.isArray(messages)) {
      return messages.map(m => `- ${m.message || m}`).join('\n')
    }
    return messages
  } catch {
    return messages
  }
}

const exportDetail = () => {
  if (!props.detail) return

  const detail = props.detail
  const content = `# 审查详情

## 基本信息
- 项目: ${detail.project_name || '-'}
- 作者/用户: ${detail.author || detail.user_id || '-'}
- 分支: ${detail.source_branch || detail.branch || '-'}
${detail.target_branch ? `- 目标分支: ${detail.target_branch}` : ''}
- 时间: ${detail.updated_at || detail.created_at || '-'}
- 分数: ${detail.score?.toFixed(1) || '-'}
${detail.url ? `- 链接: ${detail.url}` : ''}

${detail.file_paths && detail.file_paths.length > 0 ? `
## 审查文件
${detail.file_paths.map(f => `- ${f}`).join('\n')}
` : ''}

${detail.commit_messages ? `
## 提交信息
${formatCommitMessages(detail.commit_messages)}
` : ''}

## 审查结果

${detail.review_result || '无'}
`

  const blob = new Blob([content], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `review-detail-${props.detailType}-${Date.now()}.md`
  link.click()
  URL.revokeObjectURL(url)

  // 使用 ElMessage 提示（需要导入）
  if (window.ElMessage) {
    window.ElMessage.success('导出成功')
  }
}
</script>

<style scoped>
/* 弹窗标题样式 */
:deep(.el-dialog__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
  margin-right: 0;
}

:deep(.el-dialog__title) {
  color: white;
  font-weight: 600;
  font-size: 18px;
}

:deep(.el-dialog__headerbtn .el-dialog__close) {
  color: white;
}

:deep(.el-dialog__headerbtn:hover .el-dialog__close) {
  color: #f0f0f0;
}

:deep(.el-dialog__body) {
  padding: 24px;
  max-height: 70vh;
  overflow-y: auto;
}

/* 描述列表样式优化 */
:deep(.el-descriptions) {
  border-radius: 8px;
  overflow: hidden;
}

:deep(.el-descriptions__header) {
  background-color: #f5f7fa;
  padding: 16px 20px;
  margin-bottom: 0;
}

:deep(.el-descriptions__title) {
  font-weight: 600;
  color: #303133;
}

:deep(.el-descriptions__label) {
  background-color: #fafafa;
  font-weight: 500;
  color: #606266;
  width: 100px;
}

:deep(.el-descriptions__content) {
  color: #303133;
}

/* 标签样式 */
:deep(.el-tag) {
  border-radius: 12px;
  padding: 0 12px;
  height: 26px;
  line-height: 24px;
  font-weight: 500;
}

/* 文件列表样式 */
h4 {
  color: #303133;
  font-weight: 600;
  margin: 24px 0 12px 0;
  padding-left: 12px;
  border-left: 4px solid #409eff;
}

/* 提交信息样式 */
.commit-messages {
  white-space: pre-wrap;
  word-wrap: break-word;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e7ed 100%);
  padding: 16px;
  border-radius: 8px;
  font-size: 14px;
  color: #606266;
  border-left: 4px solid #67c23a;
}

/* 审查结果样式 */
.review-content {
  min-height: 100px;
  background: #fafafa;
  border-radius: 8px;
  padding: 20px;
  border: 1px solid #e4e7ed;
}

/* 处理表单样式 */
:deep(.el-form-item__label) {
  font-weight: 500;
  color: #606266;
}

:deep(.el-textarea__inner) {
  border-radius: 6px;
  resize: vertical;
}

/* 按钮样式 */
:deep(.el-button) {
  border-radius: 6px;
  padding: 10px 20px;
}

/* Markdown 内容样式 */
.markdown-content :deep(h1),
.markdown-content :deep(h2),
.markdown-content :deep(h3),
.markdown-content :deep(h4) {
  margin: 20px 0 12px 0;
  font-weight: 600;
  color: #303133;
}

.markdown-content :deep(h1) {
  font-size: 24px;
  border-bottom: 2px solid #409eff;
  padding-bottom: 8px;
}

.markdown-content :deep(h2) {
  font-size: 20px;
  border-bottom: 1px solid #dcdfe6;
  padding-bottom: 6px;
}

.markdown-content :deep(h3) {
  font-size: 18px;
  color: #409eff;
}

.markdown-content :deep(h4) {
  font-size: 16px;
}

.markdown-content :deep(p) {
  margin: 12px 0;
  line-height: 1.8;
  color: #606266;
}

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 12px 0;
  padding-left: 24px;
  line-height: 1.8;
}

.markdown-content :deep(li) {
  margin: 6px 0;
}

.markdown-content :deep(code) {
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  background-color: #f4f4f5;
  padding: 2px 8px;
  border-radius: 4px;
  color: #f56c6c;
}

.markdown-content :deep(pre) {
  margin: 16px 0;
  padding: 16px;
  background: linear-gradient(135deg, #1e1e1e 0%, #2d2d2d 100%);
  border-radius: 8px;
  overflow-x: auto;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.markdown-content :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: #d4d4d4;
  font-size: 13px;
  line-height: 1.6;
}

.markdown-content :deep(blockquote) {
  margin: 16px 0;
  padding: 12px 20px;
  border-left: 4px solid #409eff;
  background: linear-gradient(135deg, #ecf5ff 0%, #f5f7fa 100%);
  color: #606266;
  border-radius: 0 8px 8px 0;
}

.markdown-content :deep(table) {
  margin: 16px 0;
  border-collapse: collapse;
  width: 100%;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.markdown-content :deep(table th),
.markdown-content :deep(table td) {
  border: 1px solid #e4e7ed;
  padding: 12px 16px;
  text-align: left;
}

.markdown-content :deep(table th) {
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e7ed 100%);
  font-weight: 600;
  color: #303133;
}

.markdown-content :deep(table tr:nth-child(even)) {
  background-color: #fafafa;
}

.markdown-content :deep(img) {
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.markdown-content :deep(a) {
  color: #409eff;
  text-decoration: none;
  font-weight: 500;
}

.markdown-content :deep(a:hover) {
  text-decoration: underline;
  color: #66b1ff;
}

/* 滚动条样式 */
:deep(.el-dialog__body::-webkit-scrollbar) {
  width: 8px;
}

:deep(.el-dialog__body::-webkit-scrollbar-track) {
  background: #f1f1f1;
  border-radius: 4px;
}

:deep(.el-dialog__body::-webkit-scrollbar-thumb) {
  background: #c0c4cc;
  border-radius: 4px;
}

:deep(.el-dialog__body::-webkit-scrollbar-thumb:hover) {
  background: #909399;
}
</style>
