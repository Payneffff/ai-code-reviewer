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
      <n-space :size="12">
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
        <n-button @click="resetFilters"> 重置 </n-button>
        <!-- Phase 1: 快速筛选 - 日期预设 -->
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
        <!-- Phase 1: 日期范围选择器 -->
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
      </n-space>
    </n-card>

    <n-card v-if="selectedLogs.length > 0" :bordered="false" size="small" class="batch-card">
      <n-space>
        <span>已选 {{ selectedLogs.length }}</span>
        <n-button type="success" size="small" :loading="batchLoading" @click="handleBatchProcess">
          标记已处理
        </n-button>
        <n-button size="small" @click="clearSelection"> 取消 </n-button>
      </n-space>
    </n-card>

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
import { useMessage, useDialog, NTag, NButton } from 'naive-ui'
import { Checkmark, OpenOutline } from '@vicons/ionicons5'
import { formatTimestamp } from '@/utils/format'

const router = useRouter()
const message = useMessage()
const dialog = useDialog()

const logs = ref([])
const authors = ref([])
const projects = ref([])
const loading = ref(false)
const batchLoading = ref(false)
const selectedLogs = ref([])
const checkedRowKeys = ref([])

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
  // Phase 1: 添加日期范围筛选
  dateRange: null,
})

// Phase 1: 日期预设
const datePresets = ref([
  { key: 'today', label: '今天', start_date: new Date(), end_date: new Date() },
  { key: 'week', label: '本周', start_date: getWeekStart(), end_date: new Date() },
  { key: 'month', label: '本月', start_date: getMonthStart(), end_date: new Date() },
  { key: 'quarter', label: '本季度', start_date: getQuarterStart(), end_date: new Date() },
])

const activeDatePreset = ref(null)
const dateRange = ref(null)

// 辅助函数：获取时间范围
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

const statusOptions = [
  { label: '未处理', value: 'pending' },
  { label: '已处理', value: 'processed' }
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

  if (filters.value.type !== 'file') {
    const branchKey = filters.value.type === 'push' ? 'branch' : 'source_branch'
    base.push({ title: '分支', key: branchKey, width: 120, ellipsis: true })
  }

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
      const processed = row.status === 'processed'
      return h(
        NTag,
        { type: processed ? 'success' : 'warning', size: 'small' },
        { default: () => (processed ? '已处理' : '未处理') }
      )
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
    width: 80,
    render: row =>
      h(
        NButton,
        {
          size: 'small',
          text: true,
          type: 'primary',
          onClick: () => showDetail(row)
        },
        { default: () => '详情' }
      )
  })

  return base
})

const fetchLogs = async () => {
  loading.value = true
  try {
    const params = {
      type: filters.value.type,
      page: pagination.value.page,
      page_size: pagination.value.pageSize,
      ...(filters.value.status && { status: filters.value.status }),
      ...(filters.value.author && {
        [filters.value.type === 'file' ? 'user_ids' : 'authors']: filters.value.author
      }),
      ...(filters.value.project && { project_names: filters.value.project })
    }

    const data = await reviewApi.getLogs(params)
    if (data.data) {
      logs.value = data.data
      pagination.value.total = data.total || 0
    }
  } catch (error) {
    message.error('加载失败')
  } finally {
    loading.value = false
  }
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
  pagination.value.page = 1
  fetchFilterOptions()
  fetchLogs()
}

const resetFilters = () => {
  filters.value = { type: 'push', status: null, author: null, project: null, dateRange: null }
  activeDatePreset.value = null
  dateRange.value = null
  pagination.value.page = 1
  fetchLogs()
}

// Phase 1: 日期预设处理
const applyDatePreset = (preset) => {
  activeDatePreset.value = preset.key
  dateRange.value = { start: preset.start_date, end: preset.end_date }
  fetchLogs()
}

const handleDateChange = (value) => {
  if (!value || value.length === 0) {
    filters.value.dateRange = null
  } else {
    filters.value.dateRange = { start: value[0], end: value[1] }
  }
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

const handleBatchProcess = async () => {
  const pending = selectedLogs.value.filter(log => log.status !== 'processed')
  if (pending.length === 0) {
    message.warning('没有待处理的记录')
    return
  }

  dialog.warning({
    title: '确认',
    content: `确定标记 ${pending.length} 条为已处理？`,
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      batchLoading.value = true
      let success = 0
      for (const log of pending) {
        try {
          await reviewApi.updateLogStatus(log.id, {
            type: filters.value.type,
            status: 'processed'
          })
          success++
        } catch (error) {
          console.error(`处理失败: ${log.id}`)
        }
      }
      message.success(`成功处理 ${success} 条`)
      clearSelection()
      fetchLogs()
      batchLoading.value = false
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
</style>
