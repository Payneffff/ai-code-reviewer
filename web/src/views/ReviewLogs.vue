<template>
  <div class="review-logs">
    <el-page-header title="代码审查日志" class="page-header" />

    <!-- 筛选器 -->
    <el-card shadow="never" class="filter-card">
      <el-form :inline="true" :model="filters">
        <el-form-item label="类型">
          <el-select v-model="filters.type" @change="handleTypeChange" style="width: 150px">
            <el-option label="Push 事件" value="push" />
            <el-option label="Merge Request" value="mr" />
            <el-option label="文件审查" value="file" />
          </el-select>
        </el-form-item>

        <el-form-item label="状态">
          <el-select v-model="filters.status" @change="fetchLogs" clearable style="width: 120px" placeholder="全部">
            <el-option label="未处理" value="pending" />
            <el-option label="已处理" value="processed" />
          </el-select>
        </el-form-item>

        <el-form-item label="作者">
          <el-select
            v-model="filters.author"
            placeholder="全部"
            clearable
            @change="fetchLogs"
            style="width: 150px"
          >
            <el-option
              v-for="author in authors"
              :key="author"
              :label="author"
              :value="author"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="项目">
          <el-select
            v-model="filters.project"
            placeholder="全部"
            clearable
            @change="fetchLogs"
            style="width: 200px"
          >
            <el-option
              v-for="project in projects"
              :key="project"
              :label="project"
              :value="project"
            />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 批量操作栏 -->
    <el-card v-if="selectedLogs.length > 0" shadow="never" class="batch-action-card">
      <el-space>
        <span class="batch-info">已选择 {{ selectedLogs.length }} 项</span>
        <el-button type="success" size="small" @click="handleBatchProcess" :loading="batchLoading">
          <el-icon><Check /></el-icon>
          批量标记为已处理
        </el-button>
        <el-button size="small" @click="clearSelection">
          取消选择
        </el-button>
      </el-space>
    </el-card>

    <!-- 数据表格 -->
    <el-card shadow="never" v-loading="loading" element-loading-text="加载中..." class="table-card">
      <el-table
        v-if="logs.length > 0"
        :data="logs"
        stripe
        style="width: 100%"
        @selection-change="handleSelectionChange"
        row-key="id"
      >
        <el-table-column type="selection" width="55" reserve-selection />
        <el-table-column prop="project_name" label="项目" width="200" show-overflow-tooltip />
        <el-table-column label="作者/用户" width="120">
          <template #default="{ row }">
            {{ row.author || row.user_id || '-' }}
          </template>
        </el-table-column>
        <el-table-column
          v-if="filters.type !== 'file'"
          :prop="filters.type === 'push' ? 'branch' : 'source_branch'"
          :label="filters.type === 'push' ? '分支' : '源分支'"
          width="180"
          show-overflow-tooltip
        />
        <el-table-column label="时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.updated_at || row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="分数" width="100">
          <template #default="{ row }">
            <el-tag :type="getScoreType(row.score)" size="small">
              {{ row.score?.toFixed(1) || '-' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          v-if="filters.type !== 'file'"
          label="链接"
          width="100"
        >
          <template #default="{ row }">
            <el-button
              v-if="row.url"
              type="primary"
              size="small"
              link
              :icon="Right"
              @click="openUrl(row.url)"
            >
              跳转
            </el-button>
            <span v-else style="color: #909399;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <!-- Push 和 MR 事件：如果有 URL，显示"查看详情"按钮，点击后跳转 -->
            <!-- 文件审查：显示"查看详情"按钮，点击后打开对话框 -->
            <el-button
              type="primary"
              size="small"
              link
              @click="handleDetailAction(row)"
            >
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div v-if="logs.length > 0" class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>

      <!-- 空状态 -->
      <el-empty
        v-if="!loading && logs.length === 0"
        description="暂无数据"
        :image-size="100"
      />
    </el-card>

    <!-- 审查详情对话框 -->
    <ReviewDetailDialog
      v-model="detailDialogVisible"
      :detail="currentDetail"
      :detail-type="filters.type"
      @processed="fetchLogs"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { reviewApi } from '@/api/review'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Right, Check } from '@element-plus/icons-vue'
import ReviewDetailDialog from '@/components/ReviewDetailDialog.vue'

const logs = ref([])
const authors = ref([])
const projects = ref([])
const loading = ref(false)
const batchLoading = ref(false)
const detailDialogVisible = ref(false)
const currentDetail = ref(null)
const selectedLogs = ref([])
const tableRef = ref(null)
const pagination = ref({
  page: 1,
  pageSize: 20,
  total: 0,
  totalPages: 0
})

const filters = ref({
  type: 'push',
  status: '',
  author: '',
  project: ''
})

const fetchLogs = async () => {
  loading.value = true
  try {
    const params = {
      type: filters.value.type,
      page: pagination.value.page,
      page_size: pagination.value.pageSize,
      ...(filters.value.author && {
        // 文件审查使用 user_ids，其他使用 authors
        [filters.value.type === 'file' ? 'user_ids' : 'authors']: filters.value.author
      }),
      ...(filters.value.project && { project_names: filters.value.project })
    }

    const data = await reviewApi.getLogs(params)

    if (data.data) {
      logs.value = data.data
      pagination.value.total = data.total || 0
      pagination.value.totalPages = data.total_pages || 0
    }
  } catch (error) {
    console.error('获取日志失败:', error)
    ElMessage.error('获取日志失败')
  } finally {
    loading.value = false
  }
}

// 分页处理函数
const handlePageChange = (page) => {
  pagination.value.page = page
  fetchLogs()
}

const handleSizeChange = (pageSize) => {
  pagination.value.pageSize = pageSize
  pagination.value.page = 1
  fetchLogs()
}

const fetchFilterOptions = async () => {
  try {
    const data = await reviewApi.getFilterOptions({ type: filters.value.type })
    authors.value = data.authors || []
    projects.value = data.projects || []
  } catch (error) {
    console.error('获取筛选选项失败:', error)
  }
}

const handleTypeChange = () => {
  // 类型切换时重新获取筛选选项并清空其他筛选
  filters.value.author = ''
  filters.value.project = ''
  pagination.value.page = 1  // 重置到第一页
  fetchFilterOptions()
  fetchLogs()
}

const resetFilters = () => {
  filters.value = {
    type: 'push',
    status: '',
    author: '',
    project: ''
  }
  pagination.value.page = 1  // 重置到第一页
  fetchLogs()
}

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedLogs.value = selection
}

// 清除选择
const clearSelection = () => {
  selectedLogs.value = []
  if (tableRef.value) {
    tableRef.value.clearSelection()
  }
}

// 批量处理
const handleBatchProcess = async () => {
  if (selectedLogs.value.length === 0) {
    ElMessage.warning('请先选择要处理的记录')
    return
  }

  // 过滤出未处理的记录
  const pendingLogs = selectedLogs.value.filter(log => log.status !== 'processed')
  if (pendingLogs.length === 0) {
    ElMessage.warning('选中的记录已全部处理')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要将选中的 ${pendingLogs.length} 条记录标记为已处理吗？`,
      '批量处理确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    batchLoading.value = true
    let successCount = 0
    let failCount = 0

    // 逐个处理
    for (const log of pendingLogs) {
      try {
        await reviewApi.updateLogStatus(log.id, {
          type: filters.value.type,
          status: 'processed',
          process_note: '批量处理'
        })
        successCount++
      } catch (error) {
        console.error(`处理记录 ${log.id} 失败:`, error)
        failCount++
      }
    }

    if (successCount > 0) {
      ElMessage.success(`成功标记 ${successCount} 条记录为已处理`)
    }
    if (failCount > 0) {
      ElMessage.error(`${failCount} 条记录处理失败`)
    }

    // 清除选择并刷新列表
    clearSelection()
    fetchLogs()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量处理失败:', error)
      ElMessage.error('批量处理失败')
    }
  } finally {
    batchLoading.value = false
  }
}

const formatDate = (timestamp) => {
  if (!timestamp) return '-'
  // 检查是否已经是格式化的字符串（YYYY-MM-DD HH:MM:SS）
  if (typeof timestamp === 'string' && timestamp.includes('-')) {
    return timestamp
  }
  // 如果是时间戳（数字或字符串数字），进行转换
  const ts = typeof timestamp === 'string' ? parseInt(timestamp) : timestamp
  if (isNaN(ts)) return '-'
  return new Date(ts * 1000).toLocaleString('zh-CN')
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

const openUrl = (url) => {
  if (url) {
    window.open(url, '_blank')
  }
}

// 处理"查看详情"按钮点击事件
const handleDetailAction = (row) => {
  // 所有类型都通过弹窗查看详情
  showDetail(row)
}

const showDetail = async (log) => {
  detailDialogVisible.value = true
  currentDetail.value = null

  try {
    const data = await reviewApi.getLogDetail(log.id, {
      type: filters.value.type
    })
    currentDetail.value = data
  } catch (error) {
    console.error('获取详情失败:', error)
    ElMessage.error('获取详情失败')
    detailDialogVisible.value = false
  }
}

onMounted(() => {
  fetchLogs()
  fetchFilterOptions()
})
</script>

<style scoped>
.review-logs {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

.page-header {
  margin-bottom: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
  border-radius: 8px;
  color: white;
}

.page-header :deep(.el-page-header__title) {
  color: white;
  font-size: 20px;
  font-weight: 600;
}

.filter-card {
  margin-bottom: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.batch-action-card {
  margin-bottom: 16px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  border: none;
  border-radius: 8px;
}

.batch-action-card :deep(.el-card__body) {
  padding: 12px 20px;
}

.batch-info {
  color: white;
  font-weight: 600;
  font-size: 14px;
}

.table-card {
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.table-card :deep(.el-table) {
  border-radius: 8px;
}

.table-card :deep(.el-table__header) {
  background-color: #f5f7fa;
}

.table-card :deep(.el-table__row) {
  transition: all 0.3s ease;
}

.table-card :deep(.el-table__row:hover) {
  background-color: #ecf5ff;
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
  padding: 16px 0;
}

/* 标签样式优化 */
:deep(.el-tag) {
  border-radius: 12px;
  padding: 0 12px;
  height: 24px;
  line-height: 22px;
  font-weight: 500;
}

/* 按钮样式优化 */
:deep(.el-button--primary) {
  border-radius: 6px;
}

:deep(.el-button--success) {
  border-radius: 6px;
}

/* 空状态样式 */
:deep(.el-empty) {
  padding: 60px 0;
}

:deep(.el-empty__description) {
  color: #909399;
  font-size: 14px;
  margin-top: 16px;
}
</style>
