<template>
  <div class="review-logs">
    <div class="page-header">
      <n-tabs v-model:value="filters.type" size="small" @update:value="handleTypeChange">
        <n-tab name="push"> 推送 </n-tab>
        <n-tab name="mr"> 合并请求 </n-tab>
        <n-tab name="file"> 文件 </n-tab>
      </n-tabs>
    </div>

    <n-card :bordered="false" size="small">
      <!-- 基础筛选 -->
      <n-space :size="12" class="mb-3">
        <n-select
          v-model:value="filters.status"
          clearable
          placeholder="状态"
          style="width: 120px"
          :options="statusOptions"
          @update:value="fetchLogs"
        />
        <n-select
          v-model:value="filters.author"
          placeholder="作者"
          clearable
          style="width: 150px"
          :options="authorOptions"
          @update:value="fetchLogs"
        />
        <n-select
          v-model:value="filters.project"
          placeholder="项目"
          clearable
          style="width: 180px"
          :options="projectOptions"
          @update:value="fetchLogs"
        />
        <n-input
          v-model:value="filters.branch"
          placeholder="分支"
          clearable
          style="width: 150px"
          @update:value="fetchLogs"
        />
        <n-button @click="resetFilters"> 重置 </n-button>

        <!-- 日期预设 -->
        <n-divider vertical />
        <n-space>
          <n-text depth="3">快速筛选:</n-text>
          <n-button-group size="small">
            <n-button
              v-for="preset in datePresets"
              :key="preset.key"
              @click="applyDatePreset(preset)"
              :type="activeDatePreset === preset.key ? 'primary' : 'default'"
            >
              {{ preset.label }}
            </n-button>
          </n-button-group>
        </n-space>

        <!-- 日期范围 -->
        <n-divider vertical />
        <n-space>
          <n-text depth="3">日期范围:</n-text>
          <n-date-picker
            v-model:value="dateRange"
            type="daterange"
            clearable
            size="small"
            style="width: 280px"
            @update:value="handleDateChange"
          />
        </n-space>

        <!-- 高级筛选按钮 (暂时隐藏) -->
        <template v-if="false">
          <n-divider vertical />
          <n-button size="small" @click="showAdvancedFilter = !showAdvancedFilter">
            {{ showAdvancedFilter ? '收起' : '高级筛选' }}
            <template #icon>
              <n-icon><FilterOutline /></n-icon>
            </template>
          </n-button>
        </template>
      </n-space>

      <!-- 高级筛选面板 (暂时隐藏) -->
      <n-collapse-transition v-if="false">
        <div v-show="showAdvancedFilter" class="advanced-filter-panel">
          <n-divider />
          <n-grid :cols="24" :x-gap="12">
            <n-gi :span="8">
              <n-text depth="3">关键词搜索</n-text>
              <n-input
                v-model:value="advancedFilters.searchKeyword"
                placeholder="搜索项目名称、分支、标题..."
                clearable
                @update:value="handleAdvancedFilterChange"
              >
                <template #prefix>
                  <n-icon><SearchOutline /></n-icon>
                </template>
              </n-input>
            </n-gi>
            <n-gi :span="8">
              <n-text depth="3">问题类型</n-text>
              <n-select
                v-model:value="advancedFilters.issueType"
                clearable
                placeholder="全部类型"
                :options="issueTypeOptions"
                @update:value="fetchLogs"
              />
            </n-gi>
            <n-gi :span="8">
              <n-text depth="3">严重程度</n-text>
              <n-select
                v-model:value="advancedFilters.severity"
                clearable
                placeholder="全部程度"
                :options="severityOptions"
                @update:value="fetchLogs"
              />
            </n-gi>
            <n-gi :span="12">
              <n-checkbox v-model:checked="advancedFilters.hasCritical">
                仅包含严重问题
              </n-checkbox>
            </n-gi>
            <n-gi :span="12">
              <n-space>
                <n-text depth="3">排序:</n-text>
                <n-select
                  v-model:value="advancedFilters.sortBy"
                  style="width: 120px"
                  :options="sortByOptions"
                  @update:value="fetchLogs"
                />
                <n-button-group size="small">
                  <n-button
                    :type="advancedFilters.sortOrder === 'desc' ? 'primary' : 'default'"
                    @click="advancedFilters.sortOrder = 'desc'; fetchLogs()"
                  >
                    降序
                  </n-button>
                  <n-button
                    :type="advancedFilters.sortOrder === 'asc' ? 'primary' : 'default'"
                    @click="advancedFilters.sortOrder = 'asc'; fetchLogs()"
                  >
                    升序
                  </n-button>
                </n-button-group>
              </n-space>
            </n-gi>
          </n-grid>
        </div>
      </n-collapse-transition>
    </n-card>

    <!-- 批量操作卡片 -->
    <n-card v-if="selectedLogs.length > 0" :bordered="false" size="small" class="batch-card">
      <n-space>
        <span>已选 {{ selectedLogs.length }} 条</span>
        <n-divider vertical />
        <n-button type="success" size="small" :loading="batchLoading.markProcessed" @click="handleBatchMarkProcessed">
          标记已处理
        </n-button>
        <n-button size="small" :loading="batchLoading.export" @click="handleBatchExport">
          导出
        </n-button>
        <n-button size="small" :loading="batchLoading.recheck" @click="handleBatchRecheck">
          重新审查
        </n-button>
        <n-button size="small" @click="clearSelection"> 取消 </n-button>
      </n-space>
    </n-card>

    <!-- 数据表格 -->
    <n-card :bordered="false" size="small">
      <n-spin :show="loading">
        <n-data-table
          v-if="logs.length > 0"
          :data="logs"
          :columns="columns"
          :row-key="row => row.id"
          :pagination="paginationConfig"
          :checked-row-keys="checkedRowKeys"
          remote
          size="small"
          @update:checked-row-keys="handleSelectionChange"
        />
        <n-empty v-if="!loading && logs.length === 0" description="暂无数据" />
      </n-spin>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, h } from 'vue'
import { useRouter } from 'vue-router'
import { reviewApi } from '@/api/review'
import { useMessage, useDialog, NTag, NButton, NDropdown } from 'naive-ui'
import { Checkmark, OpenOutline, FilterOutline, SearchOutline } from '@vicons/ionicons5'
import { formatTimestamp } from '@/utils/format'

const router = useRouter()
const message = useMessage()
const dialog = useDialog()

const logs = ref([])
const authors = ref([])
const projects = ref([])
const loading = ref(false)
const selectedLogs = ref([])
const checkedRowKeys = ref([])
const showAdvancedFilter = ref(false)

const batchLoading = ref({
  markProcessed: false,
  export: false,
  recheck: false
})

const pagination = ref({
  page: 1,
  pageSize: 20,
  total: 0
})

const filters = ref({
  type: 'push',
  status: null,
  author: null,
  project: null,
  branch: null,
  dateRange: null
})

const advancedFilters = ref({
  searchKeyword: '',
  issueType: null,
  severity: null,
  hasCritical: false,
  sortBy: 'created_at',
  sortOrder: 'desc'
})

// 日期预设
const datePresets = ref([
  { key: 'today', label: '今天', start_date: new Date(), end_date: new Date() },
  { key: 'week', label: '本周', start_date: getWeekStart(), end_date: new Date() },
  { key: 'month', label: '本月', start_date: getMonthStart(), end_date: new Date() },
  { key: 'quarter', label: '本季度', start_date: getQuarterStart(), end_date: new Date() }
])

const activeDatePreset = ref(null)
const dateRange = ref(null)

// 辅助函数
function getWeekStart() {
  const now = new Date()
  const day = now.getDay()
  const diff = now.getDate() - day
  return new Date(now.setDate(diff))
}

function getMonthStart() {
  const now = new Date()
  return new Date(now.getFullYear(), now.getMonth(), 1)
}

function getQuarterStart() {
  const now = new Date()
  const month = now.getMonth()
  const quarter = Math.floor(month / 3)
  return new Date(now.getFullYear(), quarter * 3, 1)
}

// 选项配置
const statusOptions = [
  { label: '未处理', value: 'pending' },
  { label: '已处理', value: 'processed' },
  { label: '已忽略', value: 'ignored' },
  { label: '有争议', value: 'disputed' }
]

const issueTypeOptions = [
  { label: 'Bug', value: 'bug' },
  { label: '安全', value: 'security' },
  { label: '性能', value: 'performance' },
  { label: '代码异味', value: 'code_smell' },
  { label: '最佳实践', value: 'best_practice' }
]

const severityOptions = [
  { label: 'Critical', value: 'critical' },
  { label: 'High', value: 'high' },
  { label: 'Medium', value: 'medium' },
  { label: 'Low', value: 'low' },
  { label: 'Info', value: 'info' }
]

const sortByOptions = [
  { label: '创建时间', value: 'created_at' },
  { label: '更新时间', value: 'updated_at' },
  { label: '评分', value: 'score' },
  { label: '项目名称', value: 'project_name' }
]

const authorOptions = computed(() =>
  authors.value.map(author => ({ label: author, value: author }))
)

const projectOptions = computed(() =>
  projects.value.map(project => ({ label: project, value: project }))
)

const paginationConfig = computed(() => ({
  page: pagination.value.page,
  pageSize: pagination.value.pageSize,
  pageSizes: [10, 20, 50, 100],
  showSizePicker: true,
  itemCount: pagination.value.total,
  onChange: page => {
    pagination.value.page = page
    fetchLogs()
  },
  onUpdatePageSize: pageSize => {
    pagination.value.pageSize = pageSize
    pagination.value.page = 1
    fetchLogs()
  }
}))

const columns = computed(() => {
  const base = [
    { type: 'selection' },
    { title: '项目', key: 'project_name', width: 150, ellipsis: true },
    { title: '作者', key: 'author', width: 100 }
  ]

  const branchKey = filters.value.type === 'mr' ? 'source_branch' : 'branch'
  base.push({ title: '分支', key: branchKey, width: 120, ellipsis: true })

  base.push({
    title: '分数',
    key: 'score',
    width: 80,
    render: row => {
      const score = row.score?.toFixed(1) || '-'
      const num = parseFloat(score)
      let type = 'default'
      if (!isNaN(num)) {
        if (num >= 80) type = 'success'
        else if (num >= 60) type = 'warning'
        else type = 'error'
      }
      return h(NTag, { type, size: 'small' }, { default: () => score })
    }
  })

  base.push({
    title: '状态',
    key: 'status',
    width: 80,
    render: row => {
      const statusMap = {
        pending: { label: '未处理', type: 'warning' },
        processed: { label: '已处理', type: 'success' },
        ignored: { label: '已忽略', type: 'info' },
        disputed: { label: '有争议', type: 'error' }
      }
      const status = statusMap[row.status] || { label: row.status || '未知', type: 'default' }
      return h(NTag, { type: status.type, size: 'small' }, { default: () => status.label })
    }
  })

  base.push({
    title: '时间',
    key: 'time',
    width: 150,
    render: row => formatTimestamp(row.updated_at || row.created_at)
  })

  base.push({
    title: '操作',
    key: 'actions',
    width: 160,
    render: row =>
      h('div', { class: 'flex gap-2' }, [
        h(
          NButton,
          {
            size: 'small',
            onClick: () => showDetail(row)
          },
          { default: () => '详情' }
        ),
        h(
          NButton,
          {
            size: 'small',
            type: 'warning',
            onClick: () => handleMarkAsFalsePositive(row)
          },
          { default: () => '误报' }
        )
      ])
  })

  return base
})

// 获取日志数据
const fetchLogs = async () => {
  loading.value = true
  try {
    // 检查是否启用了高级筛选
    const useAdvancedFilter =
      advancedFilters.value.searchKeyword ||
      advancedFilters.value.issueType ||
      advancedFilters.value.severity ||
      advancedFilters.value.hasCritical

    let data
    if (useAdvancedFilter) {
      // 使用高级筛选API
      const params = {
        type: filters.value.type,
        page: pagination.value.page,
        page_size: pagination.value.pageSize,
        ...(filters.value.status && { status: filters.value.status }),
        ...(filters.value.author && {
          [filters.value.type === 'file' ? 'user_ids' : 'authors']: filters.value.author
        }),
        ...(filters.value.project && { project_names: filters.value.project }),
        ...(filters.value.branch && { branch: filters.value.branch }),
        ...(filters.value.dateRange && {
          start_date: formatDate(filters.value.dateRange.start),
          end_date: formatDate(filters.value.dateRange.end)
        }),
        ...(advancedFilters.value.searchKeyword && { search_keyword: advancedFilters.value.searchKeyword }),
        ...(advancedFilters.value.issueType && { issue_type: advancedFilters.value.issueType }),
        ...(advancedFilters.value.severity && { severity: advancedFilters.value.severity }),
        ...(advancedFilters.value.hasCritical != null && { has_critical: advancedFilters.value.hasCritical }),
        sort_by: advancedFilters.value.sortBy,
        sort_order: advancedFilters.value.sortOrder
      }
      data = await reviewApi.filterReviewLogs(params)
    } else {
      // 使用普通筛选API
      const params = {
        type: filters.value.type,
        page: pagination.value.page,
        page_size: pagination.value.pageSize,
        ...(filters.value.status && { status: filters.value.status }),
        ...(filters.value.author && {
          [filters.value.type === 'file' ? 'user_ids' : 'authors']: filters.value.author
        }),
        ...(filters.value.project && { project_names: filters.value.project }),
        ...(filters.value.branch && { branch: filters.value.branch }),
        ...(filters.value.dateRange && {
          start_date: formatDate(filters.value.dateRange.start),
          end_date: formatDate(filters.value.dateRange.end)
        })
      }
      data = await reviewApi.getLogs(params)
    }

    if (data.data) {
      logs.value = data.data || []
      pagination.value.total = data.total || 0
    }
  } catch (error) {
    message.error(error.message || '加载失败')
  } finally {
    loading.value = false
  }
}

// 格式化日期为 YYYY-MM-DD
function formatDate(date) {
  const d = new Date(date)
  const year = d.getFullYear()
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

const fetchFilterOptions = async () => {
  try {
    const data = await reviewApi.getFilterOptions({ type: filters.value.type })
    authors.value = data.data.authors || []
    projects.value = data.data.project_names || []
  } catch (error) {
    console.error('获取筛选选项失败:', error)
  }
}

const handleTypeChange = () => {
  filters.value.author = null
  filters.value.project = null
  advancedFilters.value = {
    searchKeyword: '',
    issueType: null,
    severity: null,
    hasCritical: false,
    sortBy: 'created_at',
    sortOrder: 'desc'
  }
  pagination.value.page = 1
  fetchFilterOptions()
  fetchLogs()
}

const resetFilters = () => {
  filters.value = { type: filters.value.type, status: null, author: null, project: null, branch: null, dateRange: null }
  advancedFilters.value = {
    searchKeyword: '',
    issueType: null,
    severity: null,
    hasCritical: false,
    sortBy: 'created_at',
    sortOrder: 'desc'
  }
  activeDatePreset.value = null
  dateRange.value = null
  pagination.value.page = 1
  fetchLogs()
}

// 日期预设处理
const applyDatePreset = preset => {
  activeDatePreset.value = preset.key
  dateRange.value = { start: preset.start_date, end: preset.end_date }
  fetchLogs()
}

const handleDateChange = value => {
  if (!value || value.length === 0) {
    filters.value.dateRange = null
    activeDatePreset.value = null
  } else {
    filters.value.dateRange = { start: value[0], end: value[1] }
    activeDatePreset.value = null
  }
  fetchLogs()
}

const handleAdvancedFilterChange = () => {
  pagination.value.page = 1
  fetchLogs()
}

const handleSelectionChange = keys => {
  checkedRowKeys.value = keys
  selectedLogs.value = logs.value.filter(log => keys.includes(log.id))
}

const clearSelection = () => {
  selectedLogs.value = []
  checkedRowKeys.value = []
}

// ==================== 批量操作 ====================

// 批量标记已处理（使用新API）
const handleBatchMarkProcessed = async () => {
  if (selectedLogs.value.length === 0) {
    message.warning('请先选择记录')
    return
  }

  dialog.warning({
    title: '确认批量标记',
    content: `确定标记 ${selectedLogs.value.length} 条为已处理？`,
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      batchLoading.value.markProcessed = true
      try {
        const reviews = selectedLogs.value.map(log => ({
          id: log.id,
          type: filters.value.type
        }))

        const response = await reviewApi.batchMarkProcessed({
          reviews,
          status: 'processed',
          note: '批量标记为已处理'
        })

        if (response.data) {
          message.success(`成功标记 ${response.data.success} 条`)
          if (response.data.failed > 0) {
            message.warning(`${response.data.failed} 条失败`)
          }
        }

        clearSelection()
        fetchLogs()
      } catch (error) {
        message.error(error.message || '批量标记失败')
      } finally {
        batchLoading.value.markProcessed = false
      }
    }
  })
}

// 批量导出（使用新API）
const handleBatchExport = async () => {
  if (selectedLogs.value.length === 0) {
    message.warning('请先选择记录')
    return
  }

  // 显示格式选择对话框
  dialog.info({
    title: '选择导出格式',
    content: () => {
      const format = ref('markdown')
      return h('div', [
        h('n-radio-group', { value: format.value, 'onUpdate:value': v => format.value = v }, [
          h('n-space', { vertical: true }, [
            h('n-radio', { value: 'markdown' }, 'Markdown (.md)'),
            h('n-radio', { value: 'json' }, 'JSON (.json)'),
            h('n-radio', { value: 'csv' }, 'CSV (.csv)')
          ])
        ])
      ])
    },
    positiveText: '导出',
    negativeText: '取消',
    onPositiveClick: async () => {
      batchLoading.value.export = true
      try {
        const reviews = selectedLogs.value.map(log => ({
          id: log.id,
          type: filters.value.type
        }))

        const response = await reviewApi.batchExport({
          reviews,
          format: format.value
        })

        if (response.data) {
          const { report, filename, media_type } = response.data.data
          downloadReport(report, filename, media_type)
          message.success('导出成功')
        }
      } catch (error) {
        message.error(error.message || '导出失败')
      } finally {
        batchLoading.value.export = false
      }
    }
  })
}

// 下载报告
const downloadReport = (content, filename, mediaType) => {
  const blob = new Blob([content], { type: media_type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

// 批量重新审查（使用新API）
const handleBatchRecheck = async () => {
  if (selectedLogs.value.length === 0) {
    message.warning('请先选择记录')
    return
  }

  dialog.warning({
    title: '确认批量重新审查',
    content: `确定重新审查 ${selectedLogs.value.length} 条记录？这可能会消耗较多 LLM 资源。`,
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      batchLoading.value.recheck = true
      try {
        const reviews = selectedLogs.value.map(log => ({
          id: log.id,
          type: filters.value.type
        }))

        const response = await reviewApi.batchRecheck({ reviews })

        if (response.data) {
          message.success(`成功提交 ${response.data.success} 条重新审查请求`)
          if (response.data.failed > 0) {
            message.warning(`${response.data.failed} 条失败`)
          }
        }

        clearSelection()
        fetchLogs()
      } catch (error) {
        message.error(error.message || '批量重新审查失败')
      } finally {
        batchLoading.value.recheck = false
      }
    }
  })
}

const showDetail = async log => {
  router.push({
    name: 'ReviewDetail',
    params: { id: log.id },
    query: { type: filters.value.type }
  })
}

// 标记误报
const handleMarkAsFalsePositive = async (log) => {
  const d = h(
    'p',
    { style: 'margin-bottom: 12px;' },
    `确定标记此审查记录为误报吗？标记后，系统会自动创建过滤规则，避免在类似代码中重复报告此类问题。`
  )

  dialog.warning({
    title: '标记误报',
    content: d,
    positiveText: '确定标记',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        // 需要从 log 中获取 issue_id，这里使用 log.id
        await reviewApi.markAsFalsePositive(log.id)
        message.success('已标记为误报并创建过滤规则')
        // 刷新列表
        await fetchLogs()
      } catch (error) {
        message.error(error.message || '标记误报失败')
      }
    }
  })
}

onMounted(() => {
  fetchLogs()
  fetchFilterOptions()
})
</script>

<style scoped>
.review-logs {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  overflow-y: auto;
}

.page-header {
  margin-bottom: 8px;
  flex-shrink: 0;
}

.batch-card {
  margin-bottom: 8px;
  flex-shrink: 0;
}

.advanced-filter-panel {
  padding: 12px 0;
}

.mb-3 {
  margin-bottom: 12px;
}
</style>
