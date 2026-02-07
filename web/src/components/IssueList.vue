<template>
  <div class="issue-list">
    <!-- 筛选器 -->
    <el-card class="filter-card mb-4" shadow="never">
      <el-form :inline="true" :model="filters" @submit.prevent="handleSearch">
        <el-form-item label="问题类型">
          <el-select v-model="filters.issue_type" placeholder="全部" clearable style="width: 150px">
            <el-option label="安全" value="security" />
            <el-option label="Bug" value="bug" />
            <el-option label="性能" value="performance" />
            <el-option label="代码异味" value="code_smell" />
            <el-option label="最佳实践" value="best_practice" />
          </el-select>
        </el-form-item>

        <el-form-item label="严重程度">
          <el-select v-model="filters.severity" placeholder="全部" clearable style="width: 120px">
            <el-option label="严重" value="critical" />
            <el-option label="高" value="high" />
            <el-option label="中" value="medium" />
            <el-option label="低" value="low" />
            <el-option label="提示" value="info" />
          </el-select>
        </el-form-item>

        <el-form-item label="误报状态">
          <el-select v-model="filters.is_false_positive" placeholder="全部" clearable style="width: 120px">
            <el-option label="仅显示误报" :value="true" />
            <el-option label="排除误报" :value="false" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 统计卡片 -->
    <el-row :gutter="16" class="mb-4">
      <el-col :span="6">
        <el-card shadow="hover">
          <el-statistic title="总问题数" :value="stats.total" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <el-statistic title="误报率" :value="stats.false_positive_rate" suffix="%" />
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <div class="severity-distribution">
            <span class="label">严重程度分布：</span>
            <el-tag size="small" type="danger" v-if="stats.by_severity.critical">
              严重: {{ stats.by_severity.critical }}
            </el-tag>
            <el-tag size="small" type="warning" v-if="stats.by_severity.high">
              高: {{ stats.by_severity.high }}
            </el-tag>
            <el-tag size="small" type="info" v-if="stats.by_severity.medium">
              中: {{ stats.by_severity.medium }}
            </el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 问题列表 -->
    <div v-loading="loading" element-loading-text="加载中...">
      <!-- 空状态 -->
      <el-empty
        v-if="!loading && issues.length === 0"
        description="暂无问题数据"
      />

      <!-- 问题卡片列表 -->
      <div v-else>
        <IssueCard
          v-for="issue in issues"
          :key="issue.id"
          :issue="issue"
          @updated="loadData"
        />
      </div>
    </div>

    <!-- 分页 -->
    <el-pagination
      v-if="total > 0"
      class="pagination"
      background
      layout="total, sizes, prev, pager, next, jumper"
      :total="total"
      :page-size="filters.page_size"
      :current-page="filters.page"
      :page-sizes="[10, 20, 50, 100]"
      @size-change="handleSizeChange"
      @current-change="handlePageChange"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Refresh } from '@element-plus/icons-vue'
import IssueCard from './IssueCard.vue'
import { issuesApi, type Issue, type IssueStats } from '@/api/issues'

interface Filters {
  review_log_id?: number
  issue_type?: string
  severity?: string
  is_false_positive?: boolean
  page: number
  page_size: number
}

const props = defineProps<{
  reviewLogId?: number
}>()

const loading = ref(false)
const issues = ref<Issue[]>([])
const total = ref(0)
const stats = ref<IssueStats>({
  total: 0,
  by_type: {},
  by_severity: {},
  false_positive_rate: 0
})

const filters = reactive<Filters>({
  review_log_id: props.reviewLogId,
  issue_type: undefined,
  severity: undefined,
  is_false_positive: undefined,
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
      issue_type: filters.issue_type,
      severity: filters.severity,
      is_false_positive: filters.is_false_positive,
      page: filters.page,
      page_size: filters.page_size
    })
    issues.value = data
    total.value = data.length // 注意：这里假设API返回的是全部数据，实际应该有total字段

    // 加载统计数据
    stats.value = await issuesApi.getStats()
  } catch (error) {
    ElMessage.error('加载失败')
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
  filters.issue_type = undefined
  filters.severity = undefined
  filters.is_false_positive = undefined
  filters.page = 1
  loadData()
}

// 分页大小改变
const handleSizeChange = (size: number) => {
  filters.page_size = size
  filters.page = 1
  loadData()
}

// 页码改变
const handlePageChange = (page: number) => {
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

.issue-card {
  margin-bottom: 16px;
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
