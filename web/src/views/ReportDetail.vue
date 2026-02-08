<template>
  <div class="report-detail-page">
    <div class="page-header">
      <n-button
        text
        @click="goBack"
      >
        <template #icon>
          <n-icon><ArrowBack /></n-icon>
        </template>
        返回
      </n-button>
      <div class="header-info">
        <h2>{{ report?.report_title || '报告详情' }}</h2>
        <div class="header-actions">
          <n-button
            :loading="copying"
            @click="copyContent"
          >
            复制
          </n-button>
          <n-button
            type="primary"
            @click="downloadReport"
          >
            下载 MD
          </n-button>
        </div>
      </div>
    </div>

    <n-card
      v-if="report"
      :bordered="false"
      size="small"
    >
      <!-- 报告元信息 -->
      <div class="report-meta-info">
        <div class="meta-item">
          <span class="label">报告类型:</span>
          <span class="value">{{ getTypeLabel(report.report_type) }}</span>
        </div>
        <div class="meta-item">
          <span class="label">生成时间:</span>
          <span class="value">{{ formatTime(report.generated_at) }}</span>
        </div>
        <div class="meta-item">
          <span class="label">统计范围:</span>
          <span class="value">
            {{ formatTime(report.start_time) }} ~ {{ formatTime(report.end_time) }}
          </span>
        </div>
        <div
          v-if="report.summary"
          class="meta-item"
        >
          <span class="label">统计数据:</span>
          <span class="value">
            MR: {{ report.summary.mr_count || 0 }} 个 •
            Push: {{ report.summary.push_count || 0 }} 次 •
            问题: {{ report.summary.issues_count || 0 }} 个
          </span>
        </div>
      </div>
    </n-card>

    <!-- 报告内容 -->
    <n-card
      :bordered="false"
      size="small"
      class="content-card"
    >
      <n-spin :show="loading">
        <div
          v-if="report"
          class="markdown-content"
          v-html="renderedContent"
        />
        <n-empty
          v-if="!loading && !report"
          description="报告不存在"
        />
      </n-spin>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useMessage } from 'naive-ui'
import { ArrowBack } from '@vicons/ionicons5'
import { reportsApi } from '@/api/reports'
import logger from '@/utils/logger'
import { formatTimestamp } from '@/utils/format'
import { getReportTypeLabel } from '@/constants/report'

const router = useRouter()
const route = useRoute()
const message = useMessage()

const report = ref(null)
const loading = ref(false)
const copying = ref(false)

// 渲染后的 Markdown 内容
const renderedContent = computed(() => {
  if (!report.value || !report.value.report_content) {
    return ''
  }
  // 使用 MarkdownRenderer 组件渲染
  // 这里简化处理，实际应该使用 MarkdownRenderer
  return report.value.report_content
})

// 获取报告类型标签
const getTypeLabel = (type) => getReportTypeLabel(type)

// 格式化时间
const formatTime = (timestamp) => formatTimestamp(timestamp)

// 返回上一页
const goBack = () => {
  router.push({ name: 'Reports' })
}

// 复制内容
const copyContent = async () => {
  if (!report.value) return

  copying.value = true
  try {
    await navigator.clipboard.writeText(report.value.report_content)
    message.success('已复制到剪贴板')
  } catch (error) {
    logger.error('复制失败:', error)
    message.error('复制失败')
  } finally {
    copying.value = false
  }
}

// 下载报告
const downloadReport = async () => {
  if (!report.value) return

  try {
    const blob = await reportsApi.downloadReport(report.value.id)

    // 创建下载链接（使用报告标题作为文件名）
    const filename = `${report.value.report_title.replace(/[^a-zA-Z0-9\u4e00-\u9fa5_-]/g, '_')}.md`
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)

    message.success('下载成功')
  } catch (error) {
    logger.error('下载报告失败:', error)
    message.error('下载报告失败')
  }
}

// 获取报告详情
const fetchReportDetail = async () => {
  const reportId = route.params.id
  loading.value = true
  try {
    report.value = await reportsApi.getReportDetail(reportId)
  } catch (error) {
    logger.error('获取报告详情失败:', error)
    if (error.message === '报告不存在') {
      message.error('报告不存在')
    } else {
      message.error('获取报告详情失败')
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchReportDetail()
})
</script>

<style scoped>
.report-detail-page {
  padding: 20px;
}

.page-header {
  margin-bottom: 16px;
}

.header-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
}

.header-info h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 500;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.report-meta-info {
  display: flex;
  flex-wrap: wrap;
  gap: 24px;
}

.meta-item {
  display: flex;
  gap: 8px;
}

.meta-item .label {
  color: #6b7280;
  font-weight: 500;
}

.meta-item .value {
  color: #111827;
}

.content-card {
  margin-top: 16px;
}

.markdown-content {
  line-height: 1.6;
}

.markdown-content :deep(h1) {
  font-size: 24px;
  font-weight: 600;
  margin-top: 24px;
  margin-bottom: 16px;
  border-bottom: 1px solid #e5e7eb;
  padding-bottom: 8px;
}

.markdown-content :deep(h2) {
  font-size: 20px;
  font-weight: 600;
  margin-top: 20px;
  margin-bottom: 12px;
}

.markdown-content :deep(h3) {
  font-size: 18px;
  font-weight: 600;
  margin-top: 16px;
  margin-bottom: 10px;
}

.markdown-content :deep(p) {
  margin-bottom: 12px;
}

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin-bottom: 12px;
  padding-left: 24px;
}

.markdown-content :deep(li) {
  margin-bottom: 4px;
}

.markdown-content :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 16px;
}

.markdown-content :deep(th),
.markdown-content :deep(td) {
  border: 1px solid #e5e7eb;
  padding: 8px 12px;
  text-align: left;
}

.markdown-content :deep(th) {
  background-color: #f9fafb;
  font-weight: 600;
}

.markdown-content :deep(code) {
  background-color: #f3f4f6;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
}

.markdown-content :deep(pre) {
  background-color: #1f2937;
  color: #f9fafb;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
  margin-bottom: 16px;
}

.markdown-content :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: inherit;
}

.markdown-content :deep(blockquote) {
  border-left: 4px solid #d1d5db;
  padding-left: 16px;
  margin-left: 0;
  color: #6b7280;
  font-style: italic;
}

.markdown-content :deep(hr) {
  border: none;
  border-top: 1px solid #e5e7eb;
  margin: 24px 0;
}
</style>
