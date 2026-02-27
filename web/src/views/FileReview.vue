<template>
  <div class="file-review">
    <div class="page-header">
      <div class="header-left">
        <n-button text @click="goBack">
          <template #icon>
            <n-icon><ArrowBack /></n-icon>
          </template>
          返回
        </n-button>
        <span class="title">文件审查 - {{ project?.name }}</span>
      </div>
      <n-space>
        <n-button @click="goToHistory"> 历史 </n-button>
        <n-button :disabled="chatMessages.length === 0" @click="exportResults"> 导出 </n-button>
      </n-space>
    </div>

    <div class="main-content">
      <div class="left-panel">
        <n-card size="small">
          <template #header>
            <div class="card-header">
              <span>选择文件</span>
              <n-tag v-if="selectedFiles.length > 0" type="info" size="small">
                {{ selectedFiles.length }}/5
              </n-tag>
            </div>
          </template>

          <n-select
            v-model:value="selectedBranch"
            placeholder="分支"
            :options="branchOptions"
            style="margin-bottom: 12px"
            @update:value="onBranchChange"
          />

          <n-input
            v-model:value="searchKeyword"
            placeholder="搜索文件..."
            clearable
            style="margin-bottom: 12px"
          >
            <template #prefix>
              <n-icon><Search /></n-icon>
            </template>
          </n-input>

          <div class="file-tree-wrapper">
            <n-tree
              :data="filteredFileTreeData"
              :node-props="treeNodeProps"
              :show-irrelevant-nodes="false"
              :checkable="true"
              :on-load="handleLoad"
              :checked-keys="checkedKeys"
              key-field="path"
              children-field="children"
              label-field="name"
              :render-label="renderTreeLabel"
              :cascade="true"
              expand-on-click
              @update:checked-keys="handleCheck"
            />
          </div>

          <div class="action-bar">
            <n-button
              type="primary"
              :disabled="selectedFiles.length === 0 || reviewing"
              :loading="reviewing"
              @click="startReview"
            >
              开始审查 ({{ selectedFiles.length }})
            </n-button>
            <n-button v-if="reviewing" type="error" @click="handleCancelReview">
              取消审查
            </n-button>
            <n-button :disabled="selectedFiles.length === 0 || reviewing" @click="clearSelection">
              清空
            </n-button>
          </div>
        </n-card>
      </div>

      <div class="right-panel">
        <n-card size="small">
          <template #header>
            <div class="card-header">
              <div class="header-left">
                <span>审查结果</span>
                <!-- 队列状态 -->
                <n-tag
                  v-if="queueStatus.active_count > 0"
                  :type="
                    queueStatus.active_count >= queueStatus.max_concurrent ? 'error' : 'warning'
                  "
                  size="small"
                  style="margin-left: 12px"
                >
                  系统负载: {{ queueStatus.active_count }}/{{ queueStatus.max_concurrent }}
                  <span v-if="queueStatus.queue_size > 0">
                    (排队: {{ queueStatus.queue_size }})
                  </span>
                </n-tag>
              </div>
              <n-space v-if="chatMessages.length > 0 || errorMessages.length > 0">
                <n-tag type="success" size="small"> {{ chatMessages.length }} 成功 </n-tag>
                <n-tag v-if="errorMessages.length > 0" type="error" size="small">
                  {{ errorMessages.length }} 失败
                </n-tag>
              </n-space>
            </div>
          </template>

          <div class="result-list">
            <div
              v-if="chatMessages.length === 0 && errorMessages.length === 0 && !reviewing"
              class="empty"
            >
              <n-empty description="选择文件后开始审查" />
            </div>

            <div v-for="(msg, index) in chatMessages" :key="index" class="result-item success">
              <div class="result-header">
                <span class="file-name">{{ getFileName(msg.file_path) }}</span>
                <n-space>
                  <n-tag v-if="getFileTiming(msg.file_path)" size="small" type="info">
                    {{ formatDuration(getFileTiming(msg.file_path)) }}
                  </n-tag>
                  <n-tag :type="getScoreType(msg.score)" size="small">
                    {{ msg.score?.toFixed(1) || '-' }}分
                  </n-tag>
                </n-space>
              </div>
              <div class="result-content">
                <MarkdownRenderer :content="msg.content" />
              </div>
            </div>

            <div
              v-for="(msg, index) in errorMessages"
              :key="'error-' + index"
              class="result-item error"
            >
              <div class="result-header">
                <span class="file-name">{{ getFileName(msg.file_path) }}</span>
                <n-tag type="error" size="small"> 失败 </n-tag>
              </div>
              <div class="result-content error-text">
                {{ msg.error }}
              </div>
            </div>

            <div v-if="reviewing" class="result-item loading">
              <div class="loading-content">
                <div class="loading-header">
                  <n-spin size="small" />
                  <span>
                    {{ retryStatus.isRetrying ? '网络重连中...' : 'AI 审查中...' }}
                    ({{ reviewProgress.current }}/{{ reviewProgress.total }})
                  </span>
                </div>
                <n-progress
                  v-if="reviewProgress.total > 0"
                  type="line"
                  :percentage="Math.round((reviewProgress.current / reviewProgress.total) * 100)"
                  :show-indicator="false"
                  :height="4"
                  :status="retryStatus.isRetrying ? 'warning' : 'default'"
                  style="margin-top: 8px"
                />
                <div v-if="reviewProgress.currentFile" class="current-file">
                  正在审查: {{ getFileName(reviewProgress.currentFile) }}
                </div>
                <div v-if="retryStatus.isRetrying" class="retry-info">
                  <n-alert type="warning" :show-icon="false" size="small">
                    网络中断，正在重试连接 ({{ retryStatus.retryCount }}/{{
                      retryStatus.maxRetries
                    }})
                  </n-alert>
                </div>
              </div>
            </div>
          </div>
        </n-card>
      </div>
    </div>

    <n-modal v-model:show="previewVisible" preset="card" style="width: 80%; max-width: 1200px" title="文件预览">
      <template #header>
        <div class="preview-header">
          <span>{{ getFileName(previewFilePath) }}</span>
          <n-tag size="small" type="info">{{ previewFilePath }}</n-tag>
        </div>
      </template>
      <n-spin :show="previewLoading">
        <div class="preview-content">
          <pre v-if="previewContent">{{ previewContent }}</pre>
          <n-empty v-else description="文件内容为空" />
        </div>
      </n-spin>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, computed, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/projects'
import { fileReviewApi } from '@/api/fileReview'
import { useMessage } from 'naive-ui'
import { ArrowBack, Search } from '@vicons/ionicons5'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import logger from '@/utils/logger'
import { getScoreType } from '@/utils/common'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const message = useMessage()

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
const checkedKeys = ref([])
const branchCache = ref({})
const fileTreeCache = ref({})
// 审查进度状态
const reviewProgress = ref({
  current: 0,
  total: 0,
  currentFile: ''
})
// 重连状态
const retryStatus = ref({
  isRetrying: false,
  retryCount: 0,
  maxRetries: 3
})
// 取消函数
const cancelReview = ref(null)
// 审查时间统计
const fileTimings = ref([]) // [{file, startTime, endTime, duration}]
const reviewStartTime = ref(null)
// 队列状态
const queueStatus = ref({
  queue_size: 0,
  active_count: 0,
  max_concurrent: 3,
  estimated_wait_seconds: 0,
  completed_count: 0,
  total_count: 0
})
let queuePollingTimer = null

const branchOptions = computed(() => branches.value.map(b => ({ label: b.name, value: b.name })))

const previewVisible = ref(false)
const previewContent = ref('')
const previewFilePath = ref('')
const previewLoading = ref(false)

const treeNodeProps = ({ option }) => ({
  class: option.type === 'blob' ? 'tree-node-file' : 'tree-node-dir'
})

const handlePreviewFile = async filePath => {
  previewFilePath.value = filePath
  previewVisible.value = true
  previewLoading.value = true
  previewContent.value = ''
  try {
    const pid = parseInt(route.params.id)
    const resp = await fileReviewApi.getFileContent(pid, {
      branch: selectedBranch.value,
      file_path: filePath
    })
    previewContent.value = resp.data?.content || ''
  } catch (error) {
    message.error('获取文件内容失败')
    previewContent.value = '// 获取文件内容失败'
  } finally {
    previewLoading.value = false
  }
}

const renderTreeLabel = ({ option }) => {
  const children = [
    h('span', { class: option.type === 'tree' ? 'icon-folder' : 'icon-doc' }),
    h('span', { style: 'margin-left: 4px' }, option.name)
  ]
  if (option.type === 'blob') {
    children.push(
      h(
        'span',
        {
          class: 'preview-icon',
          onClick: e => {
            e.stopPropagation()
            handlePreviewFile(option.path)
          }
        },
        '👁'
      )
    )
  }
  return h('span', { class: 'tree-node' }, children)
}

const getFileName = path => (path ? path.split('/').pop() : '')

const loadBranches = async () => {
  branchesLoading.value = true
  try {
    const pid = parseInt(route.params.id)
    const cacheKey = `project_${pid}_branches`
    if (branchCache.value[cacheKey]) {
      branches.value = branchCache.value[cacheKey]
    } else {
      const resp = await fileReviewApi.getBranches(pid)
      branches.value = resp.data || []
      branchCache.value[cacheKey] = branches.value
    }
    if (!project.value) project.value = projectStore.currentProject
    selectedBranch.value = project.value?.default_branch || branches.value[0]?.name
    if (selectedBranch.value) await loadRootFileTree()
  } catch (error) {
    message.error('加载分支失败')
  } finally {
    branchesLoading.value = false
  }
}

const handleLoad = async node => {
  if (!node.isLeaf) {
    try {
      const pid = parseInt(route.params.id)
      const cacheKey = `project_${pid}_branch_${selectedBranch.value}_path_${node.key}`
      let items = fileTreeCache.value[cacheKey]
      if (!items) {
        const resp = await fileReviewApi.getFileTree(pid, {
          branch: selectedBranch.value,
          path: node.key
        })
        items = resp.data || []
        fileTreeCache.value[cacheKey] = items
      }
      node.children = items.map(i => ({
        ...i,
        key: i.path,
        label: i.name,
        isLeaf: i.type === 'blob',
        children: undefined
      }))
    } catch (error) {
      node.children = []
    }
  }
}

const loadRootFileTree = async () => {
  try {
    const pid = parseInt(route.params.id)
    const cacheKey = `project_${pid}_branch_${selectedBranch.value}_path_`
    let items = fileTreeCache.value[cacheKey]
    if (!items) {
      const resp = await fileReviewApi.getFileTree(pid, {
        branch: selectedBranch.value,
        path: ''
      })
      items = resp.data || []
      fileTreeCache.value[cacheKey] = items
    }
    fileTreeData.value = items.map(i => ({
      ...i,
      key: i.path,
      label: i.name,
      isLeaf: i.type === 'blob',
      children: undefined
    }))
    filteredFileTreeData.value = fileTreeData.value
  } catch (error) {
    message.error('加载文件树失败')
  }
}

const onBranchChange = async () => {
  selectedFiles.value = []
  checkedKeys.value = []
  searchKeyword.value = ''
  fileTreeCache.value = {}
  await loadRootFileTree()
}

const handleCheck = keys => {
  checkedKeys.value = keys
  selectedFiles.value = keys.filter(key => {
    const node = findNode(fileTreeData.value, key)
    return node && node.type === 'blob'
  })
  if (selectedFiles.value.length > 5) message.warning('最多5个文件')
}

const findNode = (data, key) => {
  for (const item of data) {
    if (item.key === key) return item
    if (item.children) {
      const found = findNode(item.children, key)
      if (found) return found
    }
  }
  return null
}

const clearSelection = () => {
  checkedKeys.value = []
  selectedFiles.value = []
}

// 取消审查
const handleCancelReview = () => {
  if (cancelReview.value) {
    cancelReview.value()
    cancelReview.value = null
  }
  reviewing.value = false
  reviewProgress.value = { current: 0, total: 0, currentFile: '' }
  retryStatus.value = { isRetrying: false, retryCount: 0, maxRetries: 3 }

  // 清除会话状态
  const sessionKey = `file_review_${route.params.id}`
  localStorage.removeItem(sessionKey)

  message.info('已取消审查')
}

// 检查并恢复会话
const checkAndRestoreSession = () => {
  const sessionKey = `file_review_${route.params.id}`
  const sessionData = localStorage.getItem(sessionKey)

  if (sessionData) {
    try {
      const session = JSON.parse(sessionData)
      const sessionAge = Date.now() - session.timestamp

      // 会话超过 1 小时则不恢复
      if (sessionAge > 3600000) {
        localStorage.removeItem(sessionKey)
        return
      }

      // 提示用户恢复
      const shouldRestore = confirm(
        `检测到未完成的审查会话（${session.selectedFiles.length} 个文件，${Math.round((Date.now() - session.startTime) / 1000)}秒前开始），是否恢复？`
      )

      if (shouldRestore) {
        selectedFiles.value = session.selectedFiles
        selectedBranch.value = session.selectedBranch
        checkedKeys.value = session.selectedFiles
        message.info('已恢复审查会话，请点击开始审查')
      } else {
        localStorage.removeItem(sessionKey)
      }
    } catch (e) {
      console.error('恢复会话失败:', e)
      localStorage.removeItem(sessionKey)
    }
  }
}

// 格式化耗时
const formatDuration = ms => {
  if (!ms) return '-'
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(1)}s`
}

// 获取文件耗时
const getFileTiming = filePath => {
  const timing = fileTimings.value.find(t => t.file === filePath)
  return timing?.duration
}

// 轮询队列状态
const startQueuePolling = () => {
  // 立即查询一次
  fetchQueueStatus()

  // 每 3 秒查询一次
  queuePollingTimer = setInterval(fetchQueueStatus, 3000)
}

const fetchQueueStatus = async () => {
  try {
    const status = await fileReviewApi.getQueueStatus()
    queueStatus.value = status.data
  } catch (error) {
    console.error('获取队列状态失败:', error)
  }
}

// 停止轮询
const stopQueuePolling = () => {
  if (queuePollingTimer) {
    clearInterval(queuePollingTimer)
    queuePollingTimer = null
  }
}

const startReview = async () => {
  if (selectedFiles.value.length === 0) return message.warning('请选择文件')

  // 清空之前的取消函数
  if (cancelReview.value) {
    cancelReview.value()
    cancelReview.value = null
  }

  reviewing.value = true
  chatMessages.value = []
  errorMessages.value = []
  reviewProgress.value = { current: 0, total: 0, currentFile: '' }
  retryStatus.value = { isRetrying: false, retryCount: 0, maxRetries: 3 }
  fileTimings.value = []
  reviewStartTime.value = Date.now()

  // 保存会话状态到 localStorage（用于会话恢复）
  const sessionKey = `file_review_${route.params.id}`
  localStorage.setItem(
    sessionKey,
    JSON.stringify({
      selectedFiles: selectedFiles.value,
      selectedBranch: selectedBranch.value,
      startTime: reviewStartTime.value,
      timestamp: Date.now()
    })
  )

  try {
    const pid = parseInt(route.params.id)

    // 使用流式 API
    cancelReview.value = fileReviewApi.reviewFilesStream(
      pid,
      {
        branch: selectedBranch.value,
        file_paths: selectedFiles.value
      },
      {
        onStart: total => {
          reviewProgress.value.total = total
          logger.debug(`开始审查 ${total} 个文件`)
        },
        onProgress: (current, total, filePath) => {
          // 记录文件开始时间
          if (reviewProgress.value.current !== current) {
            const existingTiming = fileTimings.value.find(t => t.file === filePath)
            if (!existingTiming) {
              fileTimings.value.push({
                file: filePath,
                startTime: Date.now(),
                endTime: null,
                duration: null
              })
            }
          }

          reviewProgress.value.current = current
          reviewProgress.value.currentFile = filePath
          logger.debug(`进度: ${current}/${total} - ${filePath}`)
        },
        onResult: (fileIndex, data) => {
          // 记录文件结束时间
          const timing = fileTimings.value.find(t => t.file === data.file_path)
          if (timing) {
            timing.endTime = Date.now()
            timing.duration = timing.endTime - timing.startTime
          }

          if (data.error) {
            errorMessages.value.push(data)
          } else {
            chatMessages.value.push(data)
          }
        },
        onDone: (totalResults, totalErrors) => {
          reviewing.value = false
          reviewProgress.value = { current: 0, total: 0, currentFile: '' }
          retryStatus.value = { isRetrying: false, retryCount: 0, maxRetries: 3 }
          cancelReview.value = null

          // 清除会话状态
          const sessionKey = `file_review_${route.params.id}`
          localStorage.removeItem(sessionKey)

          // 计算总耗时
          const totalDuration = Date.now() - reviewStartTime.value
          const avgDuration =
            fileTimings.value.length > 0
              ? Math.round(
                  fileTimings.value.reduce((sum, t) => sum + (t.duration || 0), 0) /
                    fileTimings.value.length
                )
              : 0

          message.success(
            `完成：${totalResults} 成功，${totalErrors} 失败（总耗时: ${Math.round(totalDuration / 1000)}s，平均: ${avgDuration}ms/文件）`
          )
        },
        onRetrying: (retryCount, maxRetries) => {
          retryStatus.value = {
            isRetrying: true,
            retryCount,
            maxRetries
          }
          message.warning(`网络中断，正在重连... (${retryCount}/${maxRetries})`)
        },
        onError: error => {
          console.error('审查错误:', error)
          message.error(`审查失败: ${error.message}`)
          reviewing.value = false
          reviewProgress.value = { current: 0, total: 0, currentFile: '' }
          retryStatus.value = { isRetrying: false, retryCount: 0, maxRetries: 3 }
          cancelReview.value = null

          // 清除会话状态
          const sessionKey = `file_review_${route.params.id}`
          localStorage.removeItem(sessionKey)
        }
      }
    )
  } catch (error) {
    console.error('启动审查失败:', error)
    message.error('审查失败')
    reviewing.value = false
    reviewProgress.value = { current: 0, total: 0, currentFile: '' }
    retryStatus.value = { isRetrying: false, retryCount: 0, maxRetries: 3 }
    cancelReview.value = null

    // 清除会话状态
    const sessionKey = `file_review_${route.params.id}`
    localStorage.removeItem(sessionKey)
  }
}

const goToHistory = () => {
  router.push({
    name: 'FileReviewHistory',
    params: { id: route.params.id }
  })
}

const exportResults = () => {
  if (chatMessages.value.length === 0) return message.warning('无结果可导出')
  let mdTxt = `# 审查报告\n\n项目：${project.value?.name}\n分支：${selectedBranch.value}\n\n---\n\n`
  chatMessages.value.forEach((m, i) => {
    mdTxt += `## ${i + 1}. ${getFileName(m.file_path)}\n\n分数：${m.score?.toFixed(1)}\n\n${m.content}\n\n---\n\n`
  })
  const blob = new Blob([mdTxt], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `review-${Date.now()}.md`
  a.click()
  URL.revokeObjectURL(url)
  message.success('导出成功')
}

const goBack = () => router.go(-1)

onMounted(async () => {
  const pid = parseInt(route.params.id)
  await projectStore.fetchProjectComplete(pid)
  project.value = projectStore.currentProject
  await loadBranches()
  // 检查并恢复会话
  checkAndRestoreSession()
  // 开始轮询队列状态
  startQueuePolling()
})

// 组件卸载时清理队列轮询
onBeforeUnmount(() => {
  stopQueuePolling()
})
</script>

<style scoped>
.file-review {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  height: 44px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.title {
  font-size: 15px;
  font-weight: 600;
}

.main-content {
  display: grid;
  grid-template-columns: minmax(300px, max-content) 1fr;
  gap: 12px;
  flex: 1;
  overflow: hidden;
  padding: 0 16px 16px 16px;
  min-height: 0;
}

.left-panel,
.right-panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.left-panel :deep(.n-card),
.right-panel :deep(.n-card) {
  display: flex;
  flex-direction: column;
  height: 100%;
  margin: 0;
}

.left-panel :deep(.n-card__content),
.right-panel :deep(.n-card__content) {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  flex-shrink: 0;
}

.file-tree-wrapper {
  flex: 1;
  overflow: auto;
  margin: 8px 0;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  padding: 6px;
  min-height: 0;
}

.file-tree-wrapper :deep(.n-tree) {
  max-height: none;
}

.action-bar {
  display: flex;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid #e5e7eb;
  flex-shrink: 0;
}

.result-list {
  flex: 1;
  overflow: auto;
  min-height: 0;
  padding: 4px;
}

.empty {
  padding: 20px;
  display: flex;
  justify-content: center;
  height: 100%;
  align-items: center;
}

.result-item {
  padding: 10px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  margin-bottom: 8px;
}

.result-item.success {
  background: #f0fdf4;
  border-color: #bbf7d0;
}
.result-item.error {
  background: #fef2f2;
  border-color: #fecaca;
}
.result-item.loading {
  display: flex;
  align-items: center;
  background: #fefce8;
  border-color: #fef08a;
  padding: 12px;
}

.loading-content {
  width: 100%;
}

.loading-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.current-file {
  font-size: 12px;
  color: #6b7280;
  margin-top: 4px;
}

.retry-info {
  margin-top: 8px;
}

.retry-info :deep(.n-alert) {
  padding: 6px 10px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.file-name {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 400px;
}

.result-content {
  font-size: 13px;
  line-height: 1.5;
  background-color: #fff;
  border-color: #e5e7eb;
}
.error-text {
  color: #dc2626;
}

.icon-folder::before {
  content: '📁';
}
.icon-doc::before {
  content: '📄';
}

.tree-node {
  display: flex;
  align-items: center;
  gap: 4px;
}

.preview-icon {
  margin-left: 8px;
  cursor: pointer;
  opacity: 0.5;
  transition: opacity 0.2s;
}

.preview-icon:hover {
  opacity: 1;
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.preview-content {
  max-height: 60vh;
  overflow: auto;
  background: #f5f5f5;
  border-radius: 6px;
  padding: 12px;
}

.preview-content pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-all;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  line-height: 1.5;
}

@media (max-width: 768px) {
  .main-content {
    grid-template-columns: 1fr;
    overflow-y: auto;
  }
}
</style>
