<template>
  <div class="file-review">
    <!-- 顶部导航 -->
    <el-page-header @back="goBack" title="返回项目详情">
      <template #content>
        <span class="page-title">文件审查 - {{ project?.name }}</span>
      </template>
      <template #extra>
        <el-space>
          <el-button @click="showHistoryDialog" :icon="Clock">历史记录</el-button>
          <el-button @click="exportResults" :icon="Download" :disabled="chatMessages.length === 0">导出结果</el-button>
        </el-space>
      </template>
    </el-page-header>

    <!-- 主内容区 - 左右分栏 -->
    <el-row :gutter="20" class="main-content">
      <!-- 左侧: 分支选择 + 文件树 -->
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>选择文件</span>
              <el-tag v-if="selectedFiles.length > 0" type="info">已选 {{ selectedFiles.length }}/5</el-tag>
            </div>
          </template>

          <!-- 分支选择器 -->
          <el-select
            v-model="selectedBranch"
            placeholder="请选择分支"
            @change="onBranchChange"
            :loading="branchesLoading"
            style="width: 100%; margin-bottom: 16px;"
          >
            <el-option
              v-for="branch in branches"
              :key="branch.name"
              :label="branch.name"
              :value="branch.name"
            />
          </el-select>

          <!-- 文件搜索 -->
          <el-input
            v-model="searchKeyword"
            placeholder="搜索文件..."
            :prefix-icon="Search"
            clearable
            style="margin-bottom: 16px;"
            @input="handleSearch"
          >
            <template #append>
              <el-button :icon="FolderOpened" @click="expandAllNodes">展开所有</el-button>
            </template>
          </el-input>

          <!-- 文件树 -->
          <el-tree
            ref="fileTreeRef"
            :data="filteredFileTreeData"
            :props="treeProps"
            show-checkbox
            node-key="path"
            @check-change="onFileCheck"
            :lazy="true"
            :load="loadTreeNode"
            :expand-on-click-node="false"
            :filter-node-method="filterNode"
            class="file-tree"
          >
            <template #default="{ node, data }">
              <span class="tree-node">
                <el-icon v-if="data.type === 'tree'"><Folder /></el-icon>
                <el-icon v-else><Document /></el-icon>
                <span class="node-label">{{ node.label }}</span>
                <el-tag v-if="data.size" size="small" type="info">{{ formatSize(data.size) }}</el-tag>
              </span>
            </template>
          </el-tree>

          <!-- 操作按钮 -->
          <div class="action-buttons">
            <el-button
              type="primary"
              @click="startReview"
              :disabled="selectedFiles.length === 0 || selectedFiles.length > 5"
              :loading="reviewing"
            >
              开始审查 ({{ selectedFiles.length }}/5)
            </el-button>
            <el-button @click="clearSelection">清空</el-button>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧: AI 聊天界面 -->
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>AI 审查结果</span>
              <el-space v-if="chatMessages.length > 0 || errorMessages.length > 0">
                <el-tag type="success">成功 {{ chatMessages.length }}</el-tag>
                <el-tag type="danger" v-if="errorMessages.length > 0">失败 {{ errorMessages.length }}</el-tag>
              </el-space>
            </div>
          </template>

          <!-- 聊天消息区域 -->
          <div class="chat-container">
            <el-scrollbar ref="scrollbarRef" always>
              <div class="messages">
                <!-- 用户消息 -->
                <div v-if="chatMessages.length > 0 || errorMessages.length > 0" class="message user">
                  <div class="message-content">
                    <div class="message-text">
                      请审查以下 {{ selectedFiles.length }} 个文件：
                      <ul>
                        <li v-for="file in selectedFiles" :key="file">{{ getFileName(file) }}</li>
                      </ul>
                    </div>
                  </div>
                </div>

                <!-- AI 消息（审查结果） -->
                <div
                  v-for="(msg, index) in chatMessages"
                  :key="index"
                  class="message assistant"
                >
                  <div class="message-content">
                    <div class="message-header">
                      <el-icon><Document /></el-icon>
                      <span class="file-name" :title="msg.file_path">{{ getFileName(msg.file_path) }}</span>
                      <el-tag :type="getScoreType(msg.score)" size="small">
                        {{ msg.score?.toFixed(1) || '-' }}分
                      </el-tag>
                      <el-button
                        link
                        :icon="CopyDocument"
                        @click="copyToClipboard(msg.content)"
                        title="复制内容"
                      />
                    </div>
                    <div class="message-text markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>

                <!-- 错误消息 -->
                <div
                  v-for="(msg, index) in errorMessages"
                  :key="'error-' + index"
                  class="message assistant error"
                >
                  <div class="message-content">
                    <div class="message-header">
                      <el-icon><Warning /></el-icon>
                      <span class="file-name" :title="msg.file_path">{{ getFileName(msg.file_path) }}</span>
                      <el-button
                        link
                        :icon="RefreshRight"
                        @click="retryReview(msg)"
                        title="重试"
                      />
                    </div>
                    <div class="message-text error-text">{{ msg.error }}</div>
                  </div>
                </div>

                <!-- 加载中 -->
                <div v-if="reviewing" class="message assistant">
                  <div class="message-content">
                    <div class="typing-indicator">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <div class="loading-text">AI 正在审查中...</div>
                  </div>
                </div>

                <!-- 空状态 -->
                <div v-if="chatMessages.length === 0 && errorMessages.length === 0 && !reviewing" class="empty-state">
                  <el-empty description="请在左侧选择文件并开始审查" :image-size="100" />
                </div>
              </div>
            </el-scrollbar>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 历史记录对话框 -->
    <el-dialog v-model="historyDialogVisible" title="审查历史记录" width="60%">
      <el-timeline>
        <el-timeline-item
          v-for="(item, index) in reviewHistory"
          :key="index"
          :timestamp="formatTimestamp(item.timestamp)"
          placement="top"
        >
          <el-card>
            <div class="history-item">
              <div class="history-header">
                <span><strong>项目：</strong>{{ item.projectName }}</span>
                <el-tag size="small">分支：{{ item.branch }}</el-tag>
              </div>
              <div class="history-files">
                <strong>审查文件：</strong>
                <el-tag v-for="file in item.files" :key="file" size="small" style="margin: 2px;">
                  {{ getFileName(file) }}
                </el-tag>
              </div>
              <div class="history-stats">
                <el-tag type="success">成功 {{ item.successCount }}</el-tag>
                <el-tag type="danger" v-if="item.errorCount > 0">失败 {{ item.errorCount }}</el-tag>
                <el-button
                  v-if="item.results && item.results.length > 0"
                  type="primary"
                  size="small"
                  link
                  @click="showHistoryDetail(item)"
                  style="margin-left: 8px;"
                >
                  查看详情
                </el-button>
              </div>
            </div>
          </el-card>
        </el-timeline-item>
      </el-timeline>
      <div v-if="reviewHistory.length === 0" class="empty-history">
        <el-empty description="暂无历史记录" />
      </div>
    </el-dialog>

    <!-- 历史记录详情对话框 -->
    <ReviewDetailDialog
      v-model="historyDetailDialogVisible"
      :detail="currentHistoryDetail"
      :detail-type="'history'"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/projects'
import { fileReviewApi } from '@/api/fileReview'
import { ElMessage } from 'element-plus'
import {
  Document,
  Folder,
  Warning,
  Clock,
  Download,
  Search,
  FolderOpened,
  CopyDocument,
  RefreshRight
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import ReviewDetailDialog from '@/components/ReviewDetailDialog.vue'

// Markdown 渲染器
const md = new MarkdownIt({
  highlight: function (str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(str, { language: lang }).value
      } catch (__) {}
    }
    return ''
  }
})

// Import highlight.js styles
import 'highlight.js/styles/github-dark.css'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

// 数据
const project = ref(null)
const branches = ref([])
const selectedBranch = ref('')
const branchesLoading = ref(false)
const fileTreeData = ref([])
const filteredFileTreeData = ref([])
const selectedFiles = ref([])
const reviewing = ref(false)
const chatMessages = ref([])
const errorMessages = ref([])
const searchKeyword = ref('')
const historyDialogVisible = ref(false)
const reviewHistory = ref([])
const historyDetailDialogVisible = ref(false)
const currentHistoryDetail = ref(null)

// 缓存
const branchCache = ref({})
const fileTreeCache = ref({})

const treeProps = {
  label: 'name',
  children: 'children',
  isLeaf: (data) => data.type === 'blob'
}

// 加载分支列表（带缓存）
const loadBranches = async () => {
  branchesLoading.value = true
  try {
    const projectId = parseInt(route.params.id)

    // 检查缓存
    const cacheKey = `project_${projectId}_branches`
    if (branchCache.value[cacheKey]) {
      branches.value = branchCache.value[cacheKey]
    } else {
      const response = await fileReviewApi.getBranches(projectId)
      branches.value = response.branches || []
      branchCache.value[cacheKey] = branches.value
    }

    // 默认选择默认分支
    if (!project.value) {
      project.value = projectStore.currentProject
    }
    selectedBranch.value = project.value?.default_branch || branches.value[0]?.name

    // 加载根目录文件树
    if (selectedBranch.value) {
      await loadRootFileTree()
    }
  } catch (error) {
    ElMessage.error('加载分支失败: ' + error.message)
  } finally {
    branchesLoading.value = false
  }
}

// 懒加载文件树节点
const loadTreeNode = async (node, resolve) => {
  if (node.level === 0) {
    // 根节点在分支选择时加载
    resolve([])
  } else {
    // 加载子目录（带缓存）
    try {
      const projectId = parseInt(route.params.id)
      const cacheKey = `project_${projectId}_branch_${selectedBranch.value}_path_${node.data.path}`

      let items
      if (fileTreeCache.value[cacheKey]) {
        items = fileTreeCache.value[cacheKey]
      } else {
        const response = await fileReviewApi.getFileTree(projectId, {
          branch: selectedBranch.value,
          path: node.data.path
        })
        items = response.file_tree || []
        fileTreeCache.value[cacheKey] = items
      }

      const processedItems = items.map(item => ({
        ...item,
        children: item.type === 'tree' ? [] : undefined
      }))

      resolve(processedItems)
    } catch (error) {
      ElMessage.error('加载文件树失败: ' + error.message)
      resolve([])
    }
  }
}

// 加载根目录文件树
const loadRootFileTree = async () => {
  try {
    const projectId = parseInt(route.params.id)
    const cacheKey = `project_${projectId}_branch_${selectedBranch.value}_path_`

    let items
    if (fileTreeCache.value[cacheKey]) {
      items = fileTreeCache.value[cacheKey]
    } else {
      const response = await fileReviewApi.getFileTree(projectId, {
        branch: selectedBranch.value,
        path: ''
      })
      items = response.file_tree || []
      fileTreeCache.value[cacheKey] = items
    }

    fileTreeData.value = items.map(item => ({
      ...item,
      children: item.type === 'tree' ? [] : undefined
    }))
    filteredFileTreeData.value = fileTreeData.value
  } catch (error) {
    ElMessage.error('加载文件树失败: ' + error.message)
  }
}

// 分支切换
const onBranchChange = async () => {
  // 清空选择
  selectedFiles.value = []
  // 清空搜索
  searchKeyword.value = ''
  // 清除缓存
  fileTreeCache.value = {}
  // 重新加载文件树
  await loadRootFileTree()
}

// 文件搜索
const handleSearch = debounce(() => {
  if (searchKeyword.value) {
    const treeRef = fileTreeRef.value
    if (treeRef) {
      treeRef.filter(searchKeyword.value)
    }
  } else {
    filteredFileTreeData.value = fileTreeData.value
  }
}, 300)

// 过滤节点
const filterNode = (value, data) => {
  if (!value) return true
  return data.name.toLowerCase().includes(value.toLowerCase())
}

// 展开所有节点
const expandAllNodes = () => {
  const treeRef = fileTreeRef.value
  if (treeRef) {
    // 展开所有已加载的节点
    const allNodes = treeRef.store.nodesMap
    Object.keys(allNodes).forEach(key => {
      const node = allNodes[key]
      if (node && node.loaded && !node.expanded) {
        node.expand()
      }
    })
  }
}

// 文件选择变化
const onFileCheck = () => {
  const treeRef = fileTreeRef.value
  if (treeRef) {
    const checkedNodes = treeRef.getCheckedNodes()
    // 只选择文件（不包含目录）
    selectedFiles.value = checkedNodes
      .filter(node => node.type === 'blob')
      .map(node => node.path)

    // 限制最多5个
    if (selectedFiles.value.length > 5) {
      ElMessage.warning('最多只能选择5个文件')
    }
  }
}

// 清空选择
const clearSelection = () => {
  const treeRef = fileTreeRef.value
  if (treeRef) {
    treeRef.setCheckedKeys([])
  }
  selectedFiles.value = []
}

// 开始审查
const startReview = async () => {
  if (selectedFiles.value.length === 0) {
    ElMessage.warning('请至少选择一个文件')
    return
  }
  if (selectedFiles.value.length > 5) {
    ElMessage.warning('最多只能选择5个文件')
    return
  }

  reviewing.value = true
  chatMessages.value = []
  errorMessages.value = []

  try {
    const projectId = parseInt(route.params.id)
    const response = await fileReviewApi.reviewFiles(projectId, {
      branch: selectedBranch.value,
      file_paths: selectedFiles.value
    })

    // 分离成功和失败的结果
    response.results.forEach(result => {
      if (result.error) {
        errorMessages.value.push(result)
      } else {
        chatMessages.value.push(result)
      }
    })

    const successCount = chatMessages.value.length
    const errorCount = errorMessages.value.length

    // 保存到历史记录（包含完整的审查结果）
    saveToHistory({
      projectName: project.value?.name,
      branch: selectedBranch.value,
      files: selectedFiles.value,
      successCount,
      errorCount,
      timestamp: Date.now(),
      results: response.results // 保存完整的审查结果
    })

    if (errorCount > 0) {
      ElMessage.warning(`审查完成：成功 ${successCount} 个，失败 ${errorCount} 个`)
    } else {
      ElMessage.success(`审查完成！共 ${successCount} 个文件`)
    }
  } catch (error) {
    ElMessage.error('审查失败: ' + error.message)
  } finally {
    reviewing.value = false
  }
}

// 重试审查失败的文件
const retryReview = async (failedMsg) => {
  reviewing.value = true
  try {
    const projectId = parseInt(route.params.id)
    const response = await fileReviewApi.reviewFiles(projectId, {
      branch: selectedBranch.value,
      file_paths: [failedMsg.file_path]
    })

    if (response.results && response.results.length > 0) {
      const result = response.results[0]
      // 从错误列表中移除
      errorMessages.value = errorMessages.value.filter(m => m.file_path !== failedMsg.file_path)

      if (result.error) {
        errorMessages.value.push(result)
        ElMessage.error('重试失败: ' + result.error)
      } else {
        chatMessages.value.push(result)
        ElMessage.success('重试成功！')
      }
    }
  } catch (error) {
    ElMessage.error('重试失败: ' + error.message)
  } finally {
    reviewing.value = false
  }
}

// 复制到剪贴板
const copyToClipboard = async (content) => {
  try {
    await navigator.clipboard.writeText(content)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

// 渲染 Markdown
const renderMarkdown = (content) => {
  return md.render(content || '')
}

// 获取文件名
const getFileName = (path) => {
  if (!path) return ''
  return path.split('/').pop()
}

// 格式化文件大小
const formatSize = (bytes) => {
  if (!bytes) return ''
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// 获取分数类型
const getScoreType = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 'info'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

// 历史记录相关
const saveToHistory = (record) => {
  const history = getHistory()
  history.unshift(record)
  // 只保留最近 50 条
  if (history.length > 50) {
    history.pop()
  }
  localStorage.setItem('review_history', JSON.stringify(history))
  reviewHistory.value = history
}

const getHistory = () => {
  try {
    const history = localStorage.getItem('review_history')
    return history ? JSON.parse(history) : []
  } catch (error) {
    return []
  }
}

const showHistoryDialog = () => {
  reviewHistory.value = getHistory()
  historyDialogVisible.value = true
}

const formatTimestamp = (timestamp) => {
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN')
}

// 显示历史记录详情
const showHistoryDetail = (item) => {
  // 将历史记录数据转换为审查详情组件需要的格式
  const results = item.results || []

  // 合并所有文件路径
  const filePaths = results.map(r => r.file_path).filter(Boolean)

  // 计算平均分
  const avgScore = results.length > 0
    ? results.reduce((sum, r) => sum + (r.score || 0), 0) / results.length
    : 0

  currentHistoryDetail.value = {
    project_name: item.projectName,
    user_id: '本地用户', // 历史记录是本地的
    branch: item.branch,
    created_at: new Date(item.timestamp).toLocaleString('zh-CN'),
    updated_at: new Date(item.timestamp).toLocaleString('zh-CN'),
    score: avgScore,
    file_paths: filePaths,
    review_result: results.map(r =>
      `## ${getFileName(r.file_path)}\n\n**分数**: ${r.score?.toFixed(1) || '-'}分\n\n${r.content || ''}`
    ).join('\n\n---\n\n')
  }

  historyDetailDialogVisible.value = true
}

// 导出结果
const exportResults = () => {
  if (chatMessages.value.length === 0) {
    ElMessage.warning('没有可导出的审查结果')
    return
  }

  let markdown = `# 代码审查报告\n\n`
  markdown += `**项目**: ${project.value?.name}\n`
  markdown += `**分支**: ${selectedBranch.value}\n`
  markdown += `**时间**: ${new Date().toLocaleString('zh-CN')}\n\n`
  markdown += `---\n\n`

  chatMessages.value.forEach((msg, index) => {
    markdown += `## ${index + 1}. ${getFileName(msg.file_path)}\n\n`
    markdown += `**分数**: ${msg.score?.toFixed(1) || '-'}分\n\n`
    markdown += `${msg.content}\n\n`
    markdown += `---\n\n`
  })

  // 添加错误信息
  if (errorMessages.value.length > 0) {
    markdown += `## 审查失败的文件\n\n`
    errorMessages.value.forEach(msg => {
      markdown += `- ${getFileName(msg.file_path)}: ${msg.error}\n`
    })
  }

  // 下载文件
  const blob = new Blob([markdown], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `code-review-${new Date().getTime()}.md`
  link.click()
  URL.revokeObjectURL(url)

  ElMessage.success('导出成功')
}

// 防抖函数
function debounce(fn, delay) {
  let timer = null
  return function (...args) {
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => {
      fn.apply(this, args)
    }, delay)
  }
}

// 返回
const goBack = () => {
  router.go(-1)
}

const fileTreeRef = ref(null)

onMounted(async () => {
  const projectId = parseInt(route.params.id)
  await projectStore.fetchProjectComplete(projectId)
  project.value = projectStore.currentProject
  await loadBranches()
})

// 监听搜索关键词变化
watch(searchKeyword, (val) => {
  const treeRef = fileTreeRef.value
  if (treeRef) {
    treeRef.filter(val)
  }
})
</script>

<style scoped>
.file-review {
  padding: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-color-page);
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

.main-content {
  flex: 1;
  margin-top: var(--spacing-lg);
  height: calc(100vh - 140px);
}

.main-content .el-col {
  height: 100%;
}

.main-content .el-card {
  height: 100%;
  display: flex;
  flex-direction: column;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color-light);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}

:deep(.el-card__header) {
  padding: var(--spacing-md) var(--spacing-lg);
  background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
  border-bottom: 1px solid var(--border-color-light);
}

:deep(.el-card__body) {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  padding: var(--spacing-lg);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.card-header span {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

/* 文件树样式 */
.file-tree {
  flex: 1;
  overflow: auto;
  margin-bottom: var(--spacing-lg);
  max-height: calc(100vh - 420px);
  border: 1px solid var(--border-color-lighter);
  border-radius: var(--radius-md);
  padding: var(--spacing-sm);
}

:deep(.el-tree-node__content) {
  border-radius: var(--radius-sm);
  transition: all 0.2s ease;
  margin: 2px 0;
}

:deep(.el-tree-node__content:hover) {
  background-color: rgba(64, 158, 255, 0.05);
}

:deep(.el-tree-node.is-current > .el-tree-node__content) {
  background-color: rgba(64, 158, 255, 0.1);
  color: var(--primary-color);
}

.tree-node {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  flex: 1;
}

.node-label {
  flex: 1;
  font-size: 14px;
}

.action-buttons {
  display: flex;
  gap: var(--spacing-sm);
  justify-content: center;
  padding-top: var(--spacing-md);
  border-top: 1px solid var(--border-color-lighter);
}

/* 聊天界面样式 */
.chat-container {
  flex: 1;
  overflow: hidden;
  position: relative;
}

.messages {
  padding: var(--spacing-md);
  min-height: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
}

.message {
  display: flex;
  width: 100%;
  animation: messageSlide 0.3s ease;
}

@keyframes messageSlide {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message.user {
  justify-content: flex-end;
}

.message.assistant {
  justify-content: flex-start;
}

.message-content {
  max-width: 85%;
  padding: var(--spacing-md) var(--spacing-lg);
  border-radius: var(--radius-lg);
  word-wrap: break-word;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  transition: all 0.2s ease;
}

.message-content:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.message.user .message-content {
  background: linear-gradient(135deg, var(--primary-color) 0%, #66b1ff 100%);
  color: white;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-content {
  background: white;
  border: 1px solid var(--border-color-light);
  border-bottom-left-radius: 4px;
}

.message.assistant.error .message-content {
  background: linear-gradient(135deg, #fef0f0 0%, #fde2e2 100%);
  border-color: #fbc4c4;
}

.message-header {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  margin-bottom: var(--spacing-sm);
  padding-bottom: var(--spacing-sm);
  border-bottom: 1px solid var(--border-color-lighter);
  font-weight: 600;
  font-size: 13px;
  color: var(--text-secondary);
}

.file-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.message-text {
  color: var(--text-primary);
  line-height: 1.7;
  font-size: 14px;
}

.message-text.error-text {
  color: var(--color-danger);
}

.markdown-content :deep(pre) {
  background: linear-gradient(135deg, #282c34 0%, #21252b 100%);
  color: #abb2bf;
  padding: var(--spacing-md);
  border-radius: var(--radius-md);
  overflow-x: auto;
  margin: var(--spacing-sm) 0;
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.markdown-content :deep(code) {
  background: var(--bg-color-light);
  padding: 3px 8px;
  border-radius: var(--radius-sm);
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  color: var(--color-danger);
  border: 1px solid var(--border-color-lighter);
}

.markdown-content :deep(pre code) {
  background: transparent;
  padding: 0;
  color: inherit;
  border: none;
}

.markdown-content :deep(p) {
  margin: 8px 0;
}

.markdown-content :deep(h1),
.markdown-content :deep(h2),
.markdown-content :deep(h3) {
  margin: 16px 0 8px 0;
  font-weight: 600;
  color: var(--text-primary);
}

.markdown-content :deep(h1) {
  font-size: 24px;
  border-bottom: 2px solid var(--border-color-light);
  padding-bottom: 8px;
}

.markdown-content :deep(h2) {
  font-size: 20px;
}

.markdown-content :deep(h3) {
  font-size: 16px;
}

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 8px 0;
  padding-left: 24px;
}

.markdown-content :deep(li) {
  margin: 4px 0;
}

.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
}

/* 打字机效果 */
.typing-indicator {
  display: flex;
  gap: 4px;
  padding: var(--spacing-sm);
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: linear-gradient(135deg, var(--primary-color) 0%, #66b1ff 100%);
  border-radius: 50%;
  animation: typing 1.4s infinite ease-in-out;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

.loading-text {
  text-align: center;
  color: var(--text-secondary);
  font-size: 13px;
  margin-top: var(--spacing-xs);
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0) scale(1);
    opacity: 0.7;
  }
  30% {
    transform: translateY(-12px) scale(1.2);
    opacity: 1;
  }
}

/* 历史记录样式 */
.history-item {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
}

.history-files {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.history-stats {
  display: flex;
  gap: var(--spacing-xs);
}

.empty-history {
  padding: var(--spacing-xxl) 0;
}

/* 响应式 */
@media (max-width: 1200px) {
  .main-content .el-col:first-child .el-card,
  .main-content .el-col:last-child .el-card {
    height: auto;
    min-height: 500px;
  }
}

@media (max-width: 768px) {
  .main-content {
    height: auto;
  }

  .main-content .el-col {
    margin-bottom: var(--spacing-md);
  }

  .message-content {
    max-width: 95%;
  }
}
</style>
