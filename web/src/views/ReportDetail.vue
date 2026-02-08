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
        <MarkdownRenderer
          v-if="report"
          :content="report.report_content"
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
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useMessage } from 'naive-ui'
import { ArrowBack } from '@vicons/ionicons5'
import { reportsApi } from '@/api/reports'
import logger from '@/utils/logger'
import { formatTimestamp } from '@/utils/format'
import { getReportTypeLabel } from '@/constants/report'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'

const router = useRouter()
const route = useRoute()
const message = useMessage()

const report = ref(null)
const loading = ref(false)
const copying = ref(false)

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
</style>
