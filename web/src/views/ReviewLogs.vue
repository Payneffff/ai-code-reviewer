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

    <!-- 数据表格 -->
    <el-card shadow="never" v-loading="loading" element-loading-text="加载中...">
      <el-table
        v-if="logs.length > 0"
        :data="logs"
        stripe
        style="width: 100%"
      >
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
    <el-dialog
      v-model="detailDialogVisible"
      title="审查详情"
      width="80%"
      :close-on-click-modal="false"
    >
      <div v-if="currentDetail" v-loading="detailLoading">
        <!-- 基本信息 -->
        <el-descriptions :column="2" border>
          <el-descriptions-item label="项目名称">
            {{ currentDetail.project_name }}
          </el-descriptions-item>
          <el-descriptions-item label="作者/用户">
            {{ currentDetail.author || currentDetail.user_id || '-' }}
          </el-descriptions-item>
          <el-descriptions-item v-if="filters.type !== 'file'" label="分支">
            {{ currentDetail.source_branch || currentDetail.branch || '-' }}
          </el-descriptions-item>
          <el-descriptions-item v-if="currentDetail.target_branch" label="目标分支">
            {{ currentDetail.target_branch }}
          </el-descriptions-item>
          <el-descriptions-item label="时间">
            {{ currentDetail.updated_at || currentDetail.created_at || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="分数">
            <el-tag :type="getScoreType(currentDetail.score)">
              {{ currentDetail.score?.toFixed(1) || '-' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item v-if="currentDetail.url" label="链接" :span="2">
            <el-link :href="currentDetail.url" target="_blank" type="primary">
              {{ currentDetail.url }}
              <el-icon><Right /></el-icon>
            </el-link>
          </el-descriptions-item>
          <!-- 文件审查特有: 新增/删除行数 -->
          <el-descriptions-item v-if="filters.type === 'file' && currentDetail.additions !== undefined" label="新增行数">
            {{ currentDetail.additions || 0 }}
          </el-descriptions-item>
          <el-descriptions-item v-if="filters.type === 'file' && currentDetail.deletions !== undefined" label="删除行数">
            {{ currentDetail.deletions || 0 }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 文件审查特有: 文件列表 -->
        <div v-if="filters.type === 'file' && currentDetail.file_paths && currentDetail.file_paths.length > 0" style="margin-top: 20px;">
          <h4>审查文件</h4>
          <el-space wrap>
            <el-tag v-for="file in currentDetail.file_paths" :key="file" style="margin: 5px;">
              {{ file }}
            </el-tag>
          </el-space>
        </div>

        <!-- 提交信息 -->
        <div v-if="currentDetail.commit_messages" style="margin-top: 20px;">
          <h4>提交信息</h4>
          <div class="commit-messages">{{ formatCommitMessages(currentDetail.commit_messages) }}</div>
        </div>

        <!-- 审查结果 -->
        <div style="margin-top: 20px;">
          <h4>审查结果</h4>
          <div class="review-content markdown-content" v-html="renderMarkdown(currentDetail.review_result)"></div>
        </div>
      </div>

      <template #footer>
        <el-space>
          <el-button @click="detailDialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="exportDetail" :icon="Download">导出</el-button>
        </el-space>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { reviewApi } from '@/api/review'
import { ElMessage } from 'element-plus'
import { Right, Download } from '@element-plus/icons-vue'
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

const logs = ref([])
const authors = ref([])
const projects = ref([])
const loading = ref(false)
const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)
const pagination = ref({
  page: 1,
  pageSize: 20,
  total: 0,
  totalPages: 0
})

const filters = ref({
  type: 'push',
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
    author: '',
    project: ''
  }
  pagination.value.page = 1  // 重置到第一页
  fetchLogs()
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

const openUrl = (url) => {
  if (url) {
    window.open(url, '_blank')
  }
}

// 处理"查看详情"按钮点击事件
const handleDetailAction = (row) => {
  // 文件审查：直接打开对话框
  if (filters.value.type === 'file') {
    showDetail(row)
  }
  // Push 和 MR 事件：如果有 URL，直接跳转
  else if ((filters.value.type === 'push' || filters.value.type === 'mr') && row.url) {
    openUrl(row.url)
  } else {
    // 其他情况：打开对话框
    showDetail(row)
  }
}

const showDetail = async (log) => {
  detailLoading.value = true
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
  } finally {
    detailLoading.value = false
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
  if (!currentDetail.value) return

  const content = `# 审查详情

## 基本信息
- 项目: ${currentDetail.value.project_name}
- 作者/用户: ${currentDetail.value.author || currentDetail.value.user_id || '-'}
- 分支: ${currentDetail.value.source_branch || currentDetail.value.branch || '-'}
${currentDetail.value.target_branch ? `- 目标分支: ${currentDetail.value.target_branch}` : ''}
- 时间: ${currentDetail.value.updated_at || currentDetail.value.created_at || '-'}
- 分数: ${currentDetail.value.score?.toFixed(1) || '-'}
${currentDetail.value.url ? `- 链接: ${currentDetail.value.url}` : ''}

${currentDetail.value.file_paths && currentDetail.value.file_paths.length > 0 ? `
## 审查文件
${currentDetail.value.file_paths.map(f => `- ${f}`).join('\n')}
` : ''}

${currentDetail.value.commit_messages ? `
## 提交信息
${formatCommitMessages(currentDetail.value.commit_messages)}
` : ''}

## 审查结果

${currentDetail.value.review_result || '无'}
`

  const blob = new Blob([content], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `review-detail-${filters.value.type}-${Date.now()}.md`
  link.click()
  URL.revokeObjectURL(url)

  ElMessage.success('导出成功')
}

onMounted(() => {
  fetchLogs()
  fetchFilterOptions()
})
</script>

<style scoped>
.review-logs {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.filter-card {
  margin-bottom: 20px;
}

.commit-messages {
  white-space: pre-wrap;
  word-wrap: break-word;
  background-color: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  font-size: 14px;
}

.review-content {
  min-height: 100px;
}

/* Markdown 内容样式 */
.markdown-content :deep(h1),
.markdown-content :deep(h2),
.markdown-content :deep(h3),
.markdown-content :deep(h4) {
  margin: 16px 0 8px 0;
  font-weight: 600;
}

.markdown-content :deep(h1) {
  font-size: 24px;
  border-bottom: 1px solid #e4e7ed;
  padding-bottom: 8px;
}

.markdown-content :deep(h2) {
  font-size: 20px;
  border-bottom: 1px solid #e4e7ed;
  padding-bottom: 6px;
}

.markdown-content :deep(h3) {
  font-size: 18px;
}

.markdown-content :deep(h4) {
  font-size: 16px;
}

.markdown-content :deep(p) {
  margin: 8px 0;
  line-height: 1.6;
}

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 8px 0;
  padding-left: 24px;
  line-height: 1.6;
}

.markdown-content :deep(li) {
  margin: 4px 0;
}

.markdown-content :deep(code) {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  background-color: #f4f4f5;
  padding: 2px 6px;
  border-radius: 3px;
}

.markdown-content :deep(pre) {
  margin: 12px 0;
  padding: 12px;
  background-color: #1e1e1e;
  border-radius: 4px;
  overflow-x: auto;
}

.markdown-content :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: #d4d4d4;
}

.markdown-content :deep(blockquote) {
  margin: 12px 0;
  padding: 8px 16px;
  border-left: 4px solid #409eff;
  background-color: #f4f4f5;
  color: #606266;
}

.markdown-content :deep(table) {
  margin: 12px 0;
  border-collapse: collapse;
  width: 100%;
}

.markdown-content :deep(table th),
.markdown-content :deep(table td) {
  border: 1px solid #e4e7ed;
  padding: 8px 12px;
  text-align: left;
}

.markdown-content :deep(table th) {
  background-color: #f5f7fa;
  font-weight: 600;
}

.markdown-content :deep(img) {
  max-width: 100%;
  height: auto;
}

.markdown-content :deep(a) {
  color: #409eff;
  text-decoration: none;
}

.markdown-content :deep(a:hover) {
  text-decoration: underline;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
  padding: 16px 0;
}
</style>
