<template>
  <div class="chat-review">
    <div class="page-header">
      <div class="header-left">
        <n-button text @click="goBack">
          <template #icon>
            <n-icon><ArrowBack /></n-icon>
          </template>
          返回
        </n-button>
        <span class="title">对话审查 - {{ project?.name }}</span>
      </div>
      <n-space>
        <n-select
          v-model:value="selectedBranch"
          placeholder="选择分支"
          @update:value="onBranchChange"
          :options="branchOptions"
          style="width: 150px"
        />
        <n-input
          v-model:value="searchKeyword"
          placeholder="搜索消息..."
          style="width: 200px"
          @keydown.enter="searchMessages"
        >
          <template #prefix>
            <n-icon><Search /></n-icon>
          </template>
        </n-input>
        <n-button @click="showSessionDialog">历史</n-button>
        <n-button :disabled="messages.length === 0" @click="exportChat">导出</n-button>
        <n-button type="primary" @click="startNewChat">新建</n-button>
      </n-space>
    </div>

    <div class="chat-container">
      <div class="messages-area" @scroll="onMessagesScroll">
        <!-- 搜索结果提示 -->
        <n-alert
          v-if="searchResults.length > 0"
          type="info"
          closable
          @close="clearSearch"
          style="margin: 8px 16px"
        >
          找到 {{ searchResultsCount }} 条结果
        </n-alert>

        <!-- 搜索结果 -->
        <div v-if="searchResults.length > 0" class="search-results">
          <div
            v-for="(msg, index) in searchResults"
            :key="'search-' + index"
            class="search-result-item"
          >
            <div class="msg-content">
              <div class="msg-header">
                <span class="role">{{ msg.role === 'assistant' ? 'AI' : '我' }}</span>
                <span class="time">{{ formatTimestamp(msg.created_at) }}</span>
              </div>
              <div class="msg-body">
                <MarkdownRenderer :content="highlightKeyword(msg.content, searchKeyword)" />
              </div>
            </div>
          </div>
        </div>

        <!-- 正常消息 -->
        <div v-show="searchResults.length === 0">
          <div v-if="messages.length === 0 && !streaming" class="welcome">
            <n-empty description="开始对话，AI 将帮助你审查代码" />
          </div>

          <div v-for="(msg, index) in messages" :key="index" :class="['msg', msg.role]">
            <div class="msg-content">
              <div class="msg-header">
                <span class="role">{{ msg.role === 'assistant' ? 'AI' : '我' }}</span>
              </div>
              <div class="msg-body">
                <MarkdownRenderer :content="msg.content" />
              </div>
            </div>
          </div>

          <div v-if="streaming" class="msg assistant">
            <div class="msg-content">
              <div class="msg-header">
                <span class="role">AI</span>
              </div>
              <div class="msg-body">
                <MarkdownRenderer :content="streamingMessage || '...'" />
              </div>
            </div>
          </div>

          <!-- 加载更多提示 -->
          <div v-if="loadingMore" class="loading-more"><n-spin size="small" /> 加载更多...</div>
        </div>
      </div>

      <div class="input-area">
        <n-input
          v-model:value="userInput"
          type="textarea"
          :autosize="{ minRows: 2, maxRows: 4 }"
          placeholder="输入消息... (Enter 发送，Shift+Enter 换行)"
          :disabled="streaming"
          @keydown.enter.exact.prevent="sendMessage"
        />
        <div class="input-actions">
          <span class="hint">{{ userInput.length }} 字符</span>
          <n-button
            type="primary"
            :loading="streaming"
            :disabled="!userInput.trim()"
            @click="sendMessage"
          >
            发送
          </n-button>
        </div>
      </div>
    </div>

    <n-drawer
      v-model:show="sessionDialogVisible"
      placement="right"
      :width="500"
      class="session-drawer"
    >
      <n-drawer-content title="历史会话" :native-scrollbar="false" :closable="true">
        <!-- 标签过滤 -->
        <div v-if="allTags.length > 0" class="tag-filter">
          <span class="label">标签筛选：</span>
          <n-space>
            <n-tag
              v-for="tag in allTags"
              :key="tag"
              :type="selectedTags.includes(tag) ? 'primary' : 'default'"
              size="small"
              checkable
              :checked="selectedTags.includes(tag)"
              @update:checked="() => filterByTags(tag)"
            >
              {{ tag }}
            </n-tag>
          </n-space>
        </div>

        <n-empty v-if="sessions.length === 0" description="暂无会话" />
        <n-timeline v-else>
          <n-timeline-item
            v-for="session in sessions.filter(s => isSessionMatchTags(s))"
            :key="session.session_id"
            :time="formatTimestamp(session.updated_at)"
            :title="session.title || '未命名对话'"
          >
            <n-card size="small">
              <div class="session-item">
                <div class="session-main">
                  <n-space vertical :size="4">
                    <n-space>
                      <n-tag size="small">{{ session.branch || '默认' }}</n-tag>
                      <n-tag size="small" type="info">{{ session.message_count }} 条</n-tag>
                    </n-space>
                    <!-- 标签显示 -->
                    <n-space v-if="session.tags && session.tags.length > 0" :size="4">
                      <n-tag v-for="tag in session.tags" :key="tag" size="tiny" type="success">
                        {{ tag }}
                      </n-tag>
                    </n-space>
                  </n-space>
                </div>
                <n-space>
                  <n-button size="small" text type="primary" @click="loadSession(session)"
                    >加载</n-button
                  >
                  <n-button size="small" text @click="openTagDialog(session)">标签</n-button>
                </n-space>
              </div>
            </n-card>
          </n-timeline-item>
        </n-timeline>
      </n-drawer-content>
    </n-drawer>

    <!-- 标签编辑对话框 -->
    <n-modal v-model:show="showTagDialog" preset="card" title="编辑标签" style="width: 500px">
      <div class="tag-editor">
        <div class="current-tags">
          <span class="label">当前标签：</span>
          <n-space>
            <n-tag v-for="tag in selectedTags" :key="tag" closable @close="removeTag(tag)">
              {{ tag }}
            </n-tag>
          </n-space>
        </div>

        <div class="add-tag">
          <span class="label">添加标签：</span>
          <n-space>
            <n-input
              v-model:value="newTagInput"
              placeholder="输入新标签"
              @keydown.enter="addTag"
              style="width: 150px"
            />
            <n-button size="small" @click="addTag">添加</n-button>
          </n-space>
        </div>

        <!-- 常用标签建议 -->
        <div v-if="allTags.length > 0" class="tag-suggestions">
          <span class="label">常用标签：</span>
          <n-space>
            <n-tag
              v-for="tag in allTags.filter(t => !selectedTags.includes(t))"
              :key="tag"
              size="small"
              checkable
              :checked="selectedTags.includes(tag)"
              @update:checked="
                checked => {
                  if (checked) {
                    selectedTags.push(tag)
                  }
                }
              "
            >
              {{ tag }}
            </n-tag>
          </n-space>
        </div>
      </div>

      <template #footer>
        <n-space justify="end">
          <n-button @click="showTagDialog = false">取消</n-button>
          <n-button type="primary" @click="saveTags">保存</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMessage, useDialog } from 'naive-ui'
import { ArrowBack, Search, Close } from '@vicons/ionicons5'
import { projectApi } from '@/api/projects'
import { fileReviewApi } from '@/api/fileReview'
import {
  chatReviewApi,
  getLatestSession,
  searchMessages,
  updateSessionTags,
  getAllTags
} from '@/api/chatReview'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import { formatTimestamp } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const message = useMessage()
const dialog = useDialog()

const projectId = parseInt(route.params.id)
const project = ref(null)
const branches = ref([])
const selectedBranch = ref('')
const sessions = ref([])
const currentSessionId = ref(null)
const messages = ref([])
const userInput = ref('')
const streaming = ref(false)
const streamingMessage = ref('')
const sessionDialogVisible = ref(false)
const searchKeyword = ref('')
const searchResults = ref([])
const searchResultsCount = ref(0)

// 标签相关
const allTags = ref([])
const selectedTags = ref([])
const showTagDialog = ref(false)
const currentEditingSession = ref(null)
const newTagInput = ref('')

// 分页状态
const currentOffset = ref(0)
const hasMoreMessages = ref(true)
const loadingMore = ref(false)
const pageSize = 50

// 分支选项
const branchOptions = computed(() => {
  return branches.value.map(branch => ({
    label: branch.name,
    value: branch.name
  }))
})

const loadProject = async () => {
  try {
    const response = await projectApi.getDetail(projectId)
    if (response.status === 'SUCCESS') {
      project.value = response.data
      if (response.data?.default_branch) {
        selectedBranch.value = response.data.default_branch
      }
    }
  } catch (error) {
    message.error('加载项目失败')
  }
}

const loadBranches = async () => {
  try {
    const response = await fileReviewApi.getBranches(projectId)
    if (response.status === 'SUCCESS') {
      branches.value = response.data?.branches || []
    }
  } catch (error) {
    console.error('加载分支失败')
  }
}

const loadSessions = async () => {
  try {
    const response = await chatReviewApi.getSessions(projectId)
    if (response.status === 'SUCCESS') {
      sessions.value = response.data?.sessions || []
    }
    // 同时加载所有标签
    loadAllTags()
  } catch (error) {
    console.error('加载会话失败', error)
  }
}

const createSession = async () => {
  try {
    const response = await chatReviewApi.createSession(projectId, {
      branch: selectedBranch.value
    })
    if (response.status === 'SUCCESS') {
      return response.data?.session_id
    }
    throw new Error('创建会话失败')
  } catch (error) {
    message.error('创建会话失败')
    throw error
  }
}

const loadSession = async session => {
  try {
    // 重置分页状态
    currentOffset.value = 0
    hasMoreMessages.value = true

    const response = await chatReviewApi.getHistory(projectId, session.session_id, pageSize, 0)
    if (response.status === 'SUCCESS') {
      currentSessionId.value = session.session_id
      selectedBranch.value = session.branch || selectedBranch.value
      messages.value = response.data?.messages || []

      const pagination = response.data?.pagination || {}
      hasMoreMessages.value = pagination.has_more || false
      currentOffset.value = messages.value.length

      sessionDialogVisible.value = false
    }
  } catch (error) {
    message.error('加载会话失败')
  }
}

const sendMessage = async () => {
  const msg = userInput.value.trim()
  if (!msg || streaming.value) return

  if (!currentSessionId.value) {
    currentSessionId.value = await createSession()
  }

  messages.value.push({ role: 'user', content: msg })
  userInput.value = ''

  streaming.value = true
  streamingMessage.value = ''

  const thinkingMessage = {
    role: 'assistant',
    content: '🤔 思考中...',
    isThinking: true
  }
  messages.value.push(thinkingMessage)

  try {
    chatReviewApi.chatStream(
      projectId,
      { session_id: currentSessionId.value, message: msg },
      {
        onChunk: chunk => {
          if (thinkingMessage.isThinking) {
            const index = messages.value.indexOf(thinkingMessage)
            if (index !== -1) {
              messages.value.splice(index, 1)
              thinkingMessage.isThinking = false
            }
          }
          streamingMessage.value += chunk
        },
        onDone: () => {
          if (thinkingMessage.isThinking) {
            const index = messages.value.indexOf(thinkingMessage)
            if (index !== -1) {
              messages.value.splice(index, 1)
            }
            thinkingMessage.isThinking = false
          }

          if (streamingMessage.value) {
            messages.value.push({ role: 'assistant', content: streamingMessage.value })
          }
          streaming.value = false
          streamingMessage.value = ''
          loadSessions()
        },
        onError: error => {
          if (thinkingMessage.isThinking) {
            const index = messages.value.indexOf(thinkingMessage)
            if (index !== -1) {
              messages.value.splice(index, 1)
            }
          }
          message.error('发送失败: ' + error.message)
          streaming.value = false
          streamingMessage.value = ''
        }
      }
    )
  } catch (error) {
    if (thinkingMessage.isThinking) {
      const index = messages.value.indexOf(thinkingMessage)
      if (index !== -1) {
        messages.value.splice(index, 1)
      }
    }
    message.error('发送失败: ' + error.message)
    streaming.value = false
  }
}

const startNewChat = async () => {
  currentSessionId.value = await createSession()
  messages.value = []
  messages.value.push({
    role: 'assistant',
    content:
      '👋 你好！我是你的代码审查助手。\n\n我可以帮助你：\n- 🔍 审查代码质量和潜在问题\n- 💡 提供优化建议和最佳实践\n- 📖 解释代码逻辑和设计模式\n- 🐛 帮助定位和修复 Bug\n\n请告诉我你的需求，或者直接粘贴代码开始审查！'
  })
  message.success('新对话已创建')
}

const showSessionDialog = () => {
  loadSessions()
  sessionDialogVisible.value = true
}

const onBranchChange = async () => {
  dialog.warning({
    title: '提示',
    content: '切换分支将创建新对话，确认继续？',
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      await startNewChat()
    },
    onNegativeClick: () => {
      const oldSession = sessions.value.find(s => s.session_id === currentSessionId.value)
      if (oldSession) {
        selectedBranch.value = oldSession.branch
      }
    }
  })
}

const exportChat = () => {
  const content = `# 对话记录\n\n项目：${project.value?.name}\n时间：${formatTimestamp(Date.now() / 1000, 'datetime')}\n\n${messages.value.map(m => `## ${m.role === 'user' ? '用户' : 'AI'}\n\n${m.content}`).join('\n\n---\n\n')}`
  const blob = new Blob([content], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `chat-${Date.now()}.md`
  a.click()
  URL.revokeObjectURL(url)
  message.success('导出成功')
}

const goBack = () => {
  router.push({ name: 'ProjectDetail', params: { id: projectId } })
}

// 搜索消息
const searchMessagesFunc = async () => {
  const keyword = searchKeyword.value.trim()
  if (!keyword || !currentSessionId.value) {
    message.warning('请输入搜索关键词')
    return
  }

  try {
    const response = await searchMessages(projectId, currentSessionId.value, keyword)
    if (response.status === 'SUCCESS') {
      searchResults.value = response.data?.messages || []
      searchResultsCount.value = response.data?.count || 0
      if (searchResultsCount.value === 0) {
        message.info('未找到匹配的消息')
      }
    }
  } catch (error) {
    message.error('搜索失败: ' + error.message)
  }
}

// 清除搜索
const clearSearch = () => {
  searchKeyword.value = ''
  searchResults.value = []
  searchResultsCount.value = 0
}

// 加载更多消息（懒加载）
const loadMoreMessages = async () => {
  if (!currentSessionId.value || loadingMore.value || !hasMoreMessages.value) return

  loadingMore.value = true
  try {
    const response = await chatReviewApi.getHistory(
      projectId,
      currentSessionId.value,
      pageSize,
      currentOffset.value + pageSize
    )
    if (response.status === 'SUCCESS') {
      const newMessages = response.data?.messages || []
      const pagination = response.data?.pagination || {}
      messages.value = [...newMessages, ...messages.value]
      currentOffset.value += newMessages.length
      hasMoreMessages.value = pagination.has_more || false
    }
  } catch (error) {
    message.error('加载更多消息失败: ' + error.message)
  } finally {
    loadingMore.value = false
  }
}

// 滚动处理
const onMessagesScroll = event => {
  const { target } = event
  const { scrollTop, scrollHeight, clientHeight } = target

  // 滚动到底部时加载更多
  if (scrollHeight - scrollTop - clientHeight < 100) {
    loadMoreMessages()
  }
}

// 高亮关键词
const highlightKeyword = (content, keyword) => {
  if (!keyword) return content
  const regex = new RegExp(`(${keyword})`, 'gi')
  return content.replace(regex, '<mark>$1</mark>')
}

// ==================== 标签管理 ====================

// 加载所有标签
const loadAllTags = async () => {
  try {
    const response = await getAllTags(projectId)
    if (response.status === 'SUCCESS') {
      allTags.value = response.data?.tags || []
    }
  } catch (error) {
    console.error('加载标签失败', error)
  }
}

// 打开标签编辑对话框
const openTagDialog = session => {
  currentEditingSession.value = session
  // 解析会话的标签
  const sessionTags = session.tags || []
  selectedTags.value = Array.isArray(sessionTags) ? sessionTags : []
  showTagDialog.value = true
}

// 添加标签
const addTag = () => {
  const tag = newTagInput.value.trim()
  if (tag && !selectedTags.value.includes(tag)) {
    selectedTags.value.push(tag)
    newTagInput.value = ''
  }
}

// 删除标签
const removeTag = tag => {
  const index = selectedTags.value.indexOf(tag)
  if (index !== -1) {
    selectedTags.value.splice(index, 1)
  }
}

// 保存标签
const saveTags = async () => {
  if (!currentEditingSession.value) return

  try {
    const response = await updateSessionTags(
      currentEditingSession.value.session_id,
      selectedTags.value
    )
    if (response.status === 'SUCCESS') {
      message.success('标签更新成功')
      showTagDialog.value = false

      // 更新会话列表中的标签
      const session = sessions.value.find(
        s => s.session_id === currentEditingSession.value.session_id
      )
      if (session) {
        session.tags = selectedTags.value
      }

      // 刷新所有标签列表
      loadAllTags()
    }
  } catch (error) {
    message.error('标签更新失败: ' + error.message)
  }
}

// 按标签过滤会话
const filterByTags = tag => {
  if (selectedTags.value.includes(tag)) {
    // 取消选择
    const index = selectedTags.value.indexOf(tag)
    selectedTags.value.splice(index, 1)
  } else {
    // 选择标签
    selectedTags.value.push(tag)
  }
}

// 检查会话是否匹配选中的标签
const isSessionMatchTags = session => {
  if (selectedTags.value.length === 0) return true
  const sessionTags = session.tags || []
  return selectedTags.value.some(tag => sessionTags.includes(tag))
}

onMounted(async () => {
  await loadProject()
  await loadBranches()
  await loadAllTags() // 加载所有标签

  // 尝试加载最新会话
  try {
    const response = await getLatestSession(projectId)
    if (response.status === 'SUCCESS' && response.data?.session) {
      const session = response.data.session
      currentSessionId.value = session.session_id
      selectedBranch.value = session.branch || selectedBranch.value

      // 重置分页状态
      currentOffset.value = 0
      hasMoreMessages.value = true

      // 加载会话历史（分页）
      const historyResponse = await chatReviewApi.getHistory(
        projectId,
        session.session_id,
        pageSize,
        0
      )
      if (historyResponse.status === 'SUCCESS') {
        messages.value = historyResponse.data?.messages || []
        const pagination = historyResponse.data?.pagination || {}
        hasMoreMessages.value = pagination.has_more || false
        currentOffset.value = messages.value.length
      }
    } else {
      // 没有历史会话，创建新的
      currentSessionId.value = await createSession()
      messages.value.push({
        role: 'assistant',
        content:
          '👋 你好！我是你的代码审查助手。\n\n我可以帮助你：\n- 🔍 审查代码质量和潜在问题\n- 💡 提供优化建议和最佳实践\n- 📖 解释代码逻辑和设计模式\n- 🐛 帮助定位和修复 Bug\n\n请告诉我你的需求，或者直接粘贴代码开始审查！'
      })
    }
  } catch (error) {
    console.error('加载会话失败，创建新对话', error)
    currentSessionId.value = await createSession()
    messages.value.push({
      role: 'assistant',
      content:
        '👋 你好！我是你的代码审查助手。\n\n我可以帮助你：\n- 🔍 审查代码质量和潜在问题\n- 💡 提供优化建议和最佳实践\n- 📖 解释代码逻辑和设计模式\n- 🐛 帮助定位和修复 Bug\n\n请告诉我你的需求，或者直接粘贴代码开始审查！'
    })
  }
})
</script>

<style scoped>
.chat-review {
  padding: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 16px;
  border-bottom: 1px solid #e5e7eb;
  height: 46px;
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

.chat-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.messages-area {
  flex: 1;
  overflow: auto;
  padding: 12px 16px;
  min-height: 0;
}

.welcome {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
}

.msg {
  margin-bottom: 10px;
  display: flex;
}

.msg.user {
  justify-content: flex-end;
}

.msg.assistant {
  justify-content: flex-start;
}

.msg-content {
  max-width: 70%;
  padding: 10px 14px;
  border-radius: 10px;
}

.msg.user .msg-content {
  background: #3b82f6;
  color: white;
}

.msg.assistant .msg-content {
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
}

.msg-header {
  font-size: 11px;
  color: #9ca3af;
  margin-bottom: 4px;
}

.msg-body {
  font-size: 14px;
  line-height: 1.5;
  word-break: break-word;
}

/* 加载更多样式 */
.loading-more {
  text-align: center;
  padding: 12px;
  color: #9ca3af;
  font-size: 13px;
}

/* 思考状态样式 */
.msg-content.thinking {
  opacity: 0.7;
  font-style: italic;
  color: #6b7280;
}

/* 加载动画 */
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.thinking {
  animation: pulse 1.5s ease-in-out infinite;
}

.input-area {
  padding: 10px 16px;
  border-top: 1px solid #e5e7eb;
  background: #f9fafb;
  flex-shrink: 0;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 6px;
}

.hint {
  font-size: 12px;
  color: #9ca3af;
}

.session-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 搜索结果样式 */
.search-results {
  padding: 8px 16px;
}

.search-result-item {
  margin-bottom: 12px;
  animation: slideIn 0.3s ease-out;
}

.search-result-item .msg-content {
  border-left: 3px solid #18a058;
  background: #f8f9fa;
}

.search-result-item .time {
  font-size: 11px;
  color: #999;
  margin-left: auto;
}

/* 搜索关键词高亮 */
:deep(mark) {
  background: #ffeb3b;
  padding: 2px 4px;
  border-radius: 2px;
  font-weight: 600;
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* ==================== 标签样式 ==================== */
.tag-filter {
  padding: 12px 16px;
  border-bottom: 1px solid #e5e7eb;
  margin-bottom: 12px;
}

.tag-filter .label {
  font-size: 13px;
  font-weight: 600;
  color: #374151;
  margin-right: 8px;
}

.session-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  width: 100%;
}

.session-main {
  flex: 1;
  min-width: 0;
}

/* 标签编辑对话框 */
.tag-editor {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.current-tags,
.add-tag,
.tag-suggestions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.current-tags .label,
.add-tag .label,
.tag-suggestions .label {
  font-size: 13px;
  font-weight: 600;
  color: #374151;
}
</style>
