<template>
  <div class="issue-list">
    <!-- 筛选器 -->
    <n-card class="filter-card mb-4" :bordered="false">
      <n-form inline :model="filters" @submit.prevent="handleSearch">
        <n-form-item label="问题类型">
          <n-select
            v-model:value="filters.issue_type"
            placeholder="全部"
            clearable
            style="width: 150px"
            :options="issueTypeOptions"
          />
        </n-form-item>

        <n-form-item label="严重程度">
          <n-select
            v-model:value="filters.severity"
            placeholder="全部"
            clearable
            style="width: 120px"
            :options="severityOptions"
          />
        </n-form-item>

        <n-form-item label="误报状态">
          <n-select
            v-model:value="filters.is_false_positive"
            placeholder="全部"
            clearable
            style="width: 120px"
            :options="falsePositiveOptions"
          />
        </n-form-item>

        <n-form-item label="项目名称">
          <n-input
            v-model:value="filters.project_name"
            placeholder="输入项目名"
            clearable
            style="width: 150px"
          />
        </n-form-item>

        <n-form-item label="分支">
          <n-input
            v-model:value="filters.branch"
            placeholder="输入分支名"
            clearable
            style="width: 150px"
          />
        </n-form-item>

        <n-form-item label="作者">
          <n-input
            v-model:value="filters.author"
            placeholder="输入作者"
            clearable
            style="width: 120px"
          />
        </n-form-item>

        <n-form-item>
          <n-space>
            <n-button type="primary" @click="handleSearch">
              <template #icon>
                <n-icon :component="SearchOutline" />
              </template>
              查询
            </n-button>
            <n-button @click="handleReset">
              <template #icon>
                <n-icon :component="RefreshOutline" />
              </template>
              重置
            </n-button>
          </n-space>
        </n-form-item>
      </n-form>
    </n-card>

    <!-- 统计卡片 -->
    <n-grid :cols="24" :x-gap="16" class="mb-4">
      <n-gi :span="6">
        <n-card :bordered="false" hoverable>
          <n-statistic label="总问题数" :value="stats.total" />
        </n-card>
      </n-gi>
      <n-gi :span="6">
        <n-card :bordered="false" hoverable>
          <n-statistic label="误报率" :value="stats.false_positive_rate">
            <template #suffix> % </template>
          </n-statistic>
        </n-card>
      </n-gi>
      <n-gi :span="12">
        <n-card :bordered="false" hoverable>
          <div class="severity-distribution">
            <span class="label">严重程度分布：</span>
            <n-space :size="8">
              <n-tag v-if="stats.by_severity.critical" type="error" size="small">
                严重: {{ stats.by_severity.critical }}
              </n-tag>
              <n-tag v-if="stats.by_severity.high" type="warning" size="small">
                高: {{ stats.by_severity.high }}
              </n-tag>
              <n-tag v-if="stats.by_severity.medium" type="info" size="small">
                中: {{ stats.by_severity.medium }}
              </n-tag>
            </n-space>
          </div>
        </n-card>
      </n-gi>
    </n-grid>

    <!-- 问题列表 -->
    <n-spin :show="loading" description="加载中...">
      <!-- 空状态 -->
      <n-empty v-if="!loading && issues.length === 0" description="暂无问题数据" />

      <!-- 问题卡片列表 -->
      <div v-else>
        <IssueCard v-for="issue in issues" :key="issue.id" :issue="issue" @updated="loadData" />
      </div>
    </n-spin>

    <!-- 分页 -->
    <n-pagination
      v-if="total > 0"
      class="pagination"
      :page-count="Math.ceil(total / filters.page_size)"
      :page-size="filters.page_size"
      :page="filters.page"
      :page-sizes="[10, 20, 50, 100]"
      show-size-picker
      @update:page="handlePageChange"
      @update:page-size="handleSizeChange"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useMessage } from 'naive-ui'
import { SearchOutline, RefreshOutline } from '@vicons/ionicons5'
import IssueCard from './IssueCard.vue'
import { issuesApi } from '@/api/issues'

const props = defineProps({
  reviewLogId: {
    type: Number,
    default: undefined
  }
})

const message = useMessage()

const issueTypeOptions = [
  { label: '安全', value: 'security' },
  { label: 'Bug', value: 'bug' },
  { label: '性能', value: 'performance' },
  { label: '代码异味', value: 'code_smell' },
  { label: '最佳实践', value: 'best_practice' }
]

const severityOptions = [
  { label: '严重', value: 'critical' },
  { label: '高', value: 'high' },
  { label: '中', value: 'medium' },
  { label: '低', value: 'low' },
  { label: '提示', value: 'info' }
]

const falsePositiveOptions = [
  { label: '仅显示误报', value: true },
  { label: '排除误报', value: false }
]

const loading = ref(false)
const issues = ref([])
const total = ref(0)
const stats = ref({
  total: 0,
  by_type: {},
  by_severity: {},
  false_positive_rate: 0
})

const filters = reactive({
  review_log_id: props.reviewLogId,
  issue_type: null,
  severity: null,
  is_false_positive: null,
  project_name: null,
  branch: null,
  author: null,
  page: 1,
  page_size: 20
})

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    // 加载问题列表
    const data = await issuesApi.getIssues({
      review_log_id: filters.review_log_id,
      issue_type: filters.issue_type || undefined,
      severity: filters.severity || undefined,
      is_false_positive: filters.is_false_positive !== null ? filters.is_false_positive : undefined,
      project_name: filters.project_name || undefined,
      branch: filters.branch || undefined,
      author: filters.author || undefined,
      page: filters.page,
      page_size: filters.page_size
    })
    issues.value = data.data
    total.value = data.total

    // 加载统计数据
    const data2 = await issuesApi.getStats()
    stats.value = data2.data
  } catch (error) {
    message.error('加载失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// 查询
const handleSearch = () => {
  filters.page = 1
  loadData()
}

// 重置
const handleReset = () => {
  filters.issue_type = null
  filters.severity = null
  filters.is_false_positive = null
  filters.project_name = null
  filters.branch = null
  filters.author = null
  filters.page = 1
  loadData()
}

// 分页大小改变
const handleSizeChange = size => {
  filters.page_size = size
  filters.page = 1
  loadData()
}

// 页码改变
const handlePageChange = page => {
  filters.page = page
  loadData()
}

onMounted(() => {
  loadData()
})

// 暴露方法供外部调用
defineExpose({
  loadData,
  refresh: loadData
})
</script>

<style scoped>
.issue-list {
  padding: 16px;
}

.filter-card {
  background: #f5f7fa;
}

.pagination {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}

.severity-distribution {
  display: flex;
  align-items: center;
  gap: 8px;
}

.severity-distribution .label {
  font-weight: 500;
  color: #606266;
}

.mb-4 {
  margin-bottom: 16px;
}
</style>
