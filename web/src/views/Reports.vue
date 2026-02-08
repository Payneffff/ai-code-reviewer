<template>
  <div class="reports-page">
    <div class="page-header">
      <h2>报告中心</h2>
    </div>

    <!-- 筛选器 -->
    <n-card
      :bordered="false"
      size="small"
    >
      <n-space :size="12">
        <n-select
          v-model:value="filters.reportType"
          clearable
          placeholder="报告类型"
          style="width: 120px"
          :options="reportTypeOptions"
          @update:value="fetchReports"
        />
        <n-date-picker
          v-model:value="dateRange"
          type="daterange"
          clearable
          style="width: 280px"
          @update:value="handleDateChange"
        />
        <n-button @click="resetFilters">
          重置
        </n-button>
        <n-button
          type="primary"
          @click="showGenerateModal = true"
        >
          生成报告
        </n-button>
      </n-space>
    </n-card>

    <!-- 报告列表 -->
    <n-card
      :bordered="false"
      size="small"
    >
      <n-spin :show="loading">
        <div
          v-if="reports.length > 0"
          class="report-list"
        >
          <div
            v-for="report in reports"
            :key="report.id"
            class="report-item"
            @click="viewReport(report.id)"
          >
            <div class="report-header">
              <div class="report-title">
                <span
                  class="report-type-badge"
                  :class="`type-${report.report_type}`"
                >
                  {{ getTypeLabel(report.report_type) }}
                </span>
                <span class="report-name">{{ report.report_title }}</span>
              </div>
              <div class="report-actions">
                <n-button
                  size="small"
                  @click.stop="viewReport(report.id)"
                >
                  查看
                </n-button>
                <n-button
                  size="small"
                  @click.stop="downloadReport(report.id)"
                >
                  下载
                </n-button>
              </div>
            </div>
            <div class="report-meta">
              <span>生成时间: {{ formatTime(report.generated_at) }}</span>
              <span v-if="report.summary">
                • MR: {{ report.summary.mr_count || 0 }} 个
              </span>
              <span v-if="report.summary">
                • Push: {{ report.summary.push_count || 0 }} 次
              </span>
              <span v-if="report.summary">
                • 问题: {{ report.summary.issues_count || 0 }} 个
              </span>
            </div>
          </div>
        </div>
        <n-empty
          v-if="!loading && reports.length === 0"
          description="暂无报告数据"
        />
      </n-spin>
    </n-card>

    <!-- 分页 -->
    <n-card
      v-if="total > 0"
      :bordered="false"
      size="small"
    >
      <n-pagination
        v-model:page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :page-count="Math.ceil(total / pagination.pageSize)"
        show-size-picker
        :page-sizes="[10, 20, 50, 100]"
        @update:page="fetchReports"
        @update:page-size="fetchReports"
      />
    </n-card>

    <!-- 生成报告对话框 -->
    <n-modal
      v-model:show="showGenerateModal"
      preset="dialog"
      title="生成报告"
    >
      <n-space vertical>
        <n-select
          v-model:value="generateForm.reportType"
          placeholder="选择报告类型"
          :options="generateTypeOptions"
        />
        <n-alert
          type="info"
          title="提示"
        >
          点击确定后，系统将根据指定的时间范围和数据来源生成报告。
        </n-alert>
      </n-space>
      <template #action>
        <n-space>
          <n-button @click="showGenerateModal = false">
            取消
          </n-button>
          <n-button
            type="primary"
            :loading="generating"
            @click="handleGenerate"
          >
            生成
          </n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useMessage } from 'naive-ui'
import { reportsApi } from '@/api/reports'
import logger from '@/utils/logger'
import { formatTimestamp } from '@/utils/format'
import { REPORT_TYPE_OPTIONS, getReportTypeLabel } from '@/constants/report'

const router = useRouter()
const message = useMessage()

// 数据
const reports = ref([])
const total = ref(0)
const loading = ref(false)
const generating = ref(false)
const showGenerateModal = ref(false)

// 筛选器
const filters = ref({
  reportType: null,
  startDate: null,
  endDate: null
})
const dateRange = ref(null)

// 分页
const pagination = ref({
  page: 1,
  pageSize: 20
})

// 生成表单
const generateForm = ref({
  reportType: 'daily'
})

// 报告类型选项
const reportTypeOptions = [
  { label: '日报', value: 'daily' },
  { label: '周报', value: 'weekly' },
  { label: '月报', value: 'monthly' }
]

const generateTypeOptions = REPORT_TYPE_OPTIONS.filter(opt => opt.value !== null)

// 获取报告类型标签
const getTypeLabel = (type) => getReportTypeLabel(type)

// 格式化时间
const formatTime = (timestamp) => formatTimestamp(timestamp)

// 日期范围变化处理
const handleDateChange = (value) => {
  if (value && value.length === 2) {
    filters.value.startDate = new Date(value[0]).toISOString().split('T')[0]
    filters.value.endDate = new Date(value[1]).toISOString().split('T')[0]
  } else {
    filters.value.startDate = null
    filters.value.endDate = null
  }
  fetchReports()
}

// 重置筛选器
const resetFilters = () => {
  filters.value = {
    reportType: null,
    startDate: null,
    endDate: null
  }
  dateRange.value = null
  pagination.value.page = 1
  fetchReports()
}

// 获取报告列表
const fetchReports = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.value.page,
      page_size: pagination.value.pageSize
    }

    if (filters.value.reportType) {
      params.report_type = filters.value.reportType
    }
    if (filters.value.startDate) {
      params.start_date = filters.value.startDate
    }
    if (filters.value.endDate) {
      params.end_date = filters.value.endDate
    }

    const data = await reportsApi.getReports(params)
    reports.value = data.reports
    total.value = data.total
  } catch (error) {
    logger.error('获取报告列表失败:', error)
    message.error('获取报告列表失败')
  } finally {
    loading.value = false
  }
}

// 查看报告详情
const viewReport = (reportId) => {
  router.push({ name: 'ReportDetail', params: { id: reportId } })
}

// 下载报告
const downloadReport = async (reportId) => {
  try {
    const blob = await reportsApi.downloadReport(reportId)

    // 获取报告标题用于文件名
    const report = reports.value.find(r => r.id === reportId)
    const title = report?.report_title || `report_${reportId}`
    const filename = `${title.replace(/[^a-zA-Z0-9\u4e00-\u9fa5_-]/g, '_')}.md`

    // 创建下载链接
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

// 生成报告
const handleGenerate = async () => {
  generating.value = true
  try {
    const data = await reportsApi.generateReport({
      report_type: generateForm.value.reportType
    })

    message.success(data.message || '报告生成成功')
    showGenerateModal.value = false

    // 刷新列表
    fetchReports()
  } catch (error) {
    logger.error('生成报告失败:', error)
    message.error('生成报告失败')
  } finally {
    generating.value = false
  }
}

onMounted(() => {
  fetchReports()
})
</script>

<style scoped>
.reports-page {
  padding: 20px;
}

.page-header {
  margin-bottom: 16px;
}

.page-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 500;
}

.report-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.report-item {
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.report-item:hover {
  border-color: #18a058;
  background-color: #f9fafb;
}

.report-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.report-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.report-type-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.type-daily {
  background-color: #e0f2fe;
  color: #0369a1;
}

.type-weekly {
  background-color: #fef3c7;
  color: #92400e;
}

.type-monthly {
  background-color: #fce7f3;
  color: #9d174d;
}

.report-name {
  font-weight: 500;
  font-size: 15px;
}

.report-actions {
  display: flex;
  gap: 8px;
}

.report-meta {
  display: flex;
  gap: 12px;
  color: #6b7280;
  font-size: 13px;
}
</style>
