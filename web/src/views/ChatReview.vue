<template>
  <div class="chat-review">
    <div class="page-header">
      <div class="header-left">
        <n-button
          text
          @click="goBack"
        >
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
        <n-button @click="showSessionDialog">
          历史
        </n-button>
        <n-button
          :disabled="messages.length === 0"
          @click="exportChat"
        >
          导出
        </n-button>
        <n-button
          type="primary"
          @click="startNewChat"
        >
          新建
        </n-button>
      </n-space>
    </div>

    <div class="chat-container">
      <div class="messages-area">
        <div
          v-if="messages.length === 0 && !streaming"
          class="welcome"
        >
          <n-empty description="开始对话，AI 将帮助你审查代码" />
        </div>

        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="['msg', msg.role]"
        >
          <div class="msg-content">
            <div class="msg-header">
              <span class="role">{{ msg.role === 'assistant' ? 'AI' : '我' }}</span>
            </div>
            <div class="msg-body">
              <MarkdownRenderer :content="msg.content" />
            </div>
          </div>
        </div>

        <div
          v-if="streaming"
          class="msg assistant"
        >
          <div class="msg-content">
            <div class="msg-header">
              <span class="role">AI</span>
            </div>
            <div class="msg-body">
              <MarkdownRenderer :content="streamingMessage || '...'" />
            </div>
          </div>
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
        <n-empty
          v-if="sessions.length === 0"
          description="暂无会话"
        />
        <n-timeline v-else>
          <n-timeline-item
            v-for="session in sessions"
            :key="session.session_id"
            :time="formatTimestamp(session.updated_at)"
            :title="session.title || '未命名对话'"
          >
            <n-card size="small">
              <div class="session-item">
                <n-space>
                  <n-tag size="small">
                    {{ session.branch || '默认' }}
                  </n-tag>
                  <n-tag
                    size="small"
                    type="info"
                  >
                    {{ session.message_count }} 条
                  </n-tag>
                </n-space>
                <n-button
                  size="small"
                  text
                  type="primary"
                  @click="loadSession(session)"
                >
                  加载
                </n-button>
              </div>
            </n-card>
          </n-timeline-item>
        </n-timeline>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMessage, useDialog, NIcon } from 'naive-ui'
import { ArrowBack } from '@vicons/ionicons5'
import { projectApi } from '@/api/projects'
import { fileReviewApi } from '@/api/fileReview'
import { chatReviewApi } from '@/api/chatReview'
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
      // 设置默认分支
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

const loadSession = async (session) => {
  try {
    const response = await chatReviewApi.getHistory(projectId, session.session_id)
    if (response.status === 'SUCCESS') {
      currentSessionId.value = session.session_id
      selectedBranch.value = session.branch || selectedBranch.value
      messages.value = response.data?.messages || []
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

  // 添加思考状态提示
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
        onChunk: (chunk) => {
          // 第一次收到数据时，移除思考状态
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
          // 移除思考状态（如果还在）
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
        onError: (error) => {
          // 移除思考状态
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
    // 移除思考状态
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
  // 添加欢迎消息
  messages.value.push({
    role: 'assistant',
    content: '👋 你好！我是你的代码审查助手。\n\n我可以帮助你：\n- 🔍 审查代码质量和潜在问题\n- 💡 提供优化建议和最佳实践\n- 📖 解释代码逻辑和设计模式\n- 🐛 帮助定位和修复 Bug\n\n请告诉我你的需求，或者直接粘贴代码开始审查！'
  })
  message.success('新对话已创建')
}

const showSessionDialog = () => {
  loadSessions()
  sessionDialogVisible.value = true
}

// 分支切换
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
      // 用户取消，恢复原来的分支
      const oldSession = sessions.value.find(
        (s) => s.session_id === currentSessionId.value,
      )
      if (oldSession) {
        selectedBranch.value = oldSession.branch
      }
    },
  })
}

const exportChat = () => {
  const content = `# 对话记录\n\n项目：${project.value?.name}\n时间：${formatTimestamp(Date.now() / 1000, 'datetime')}\n\n${messages.value.map((m) => `## ${m.role === 'user' ? '用户' : 'AI'}\n\n${m.content}`).join('\n\n---\n\n')}`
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

onMounted(async () => {
  await loadProject()
  await loadBranches()
  currentSessionId.value = await createSession()
  // 添加欢迎消息
  messages.value.push({
    role: 'assistant',
    content: '👋 你好！我是你的代码审查助手。\n\n我可以帮助你：\n- 🔍 审查代码质量和潜在问题\n- 💡 提供优化建议和最佳实践\n- 📖 解释代码逻辑和设计模式\n- 🐛 帮助定位和修复 Bug\n\n请告诉我你的需求，或者直接粘贴代码开始审查！'
  })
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

/* 思考状态样式 */
.msg-content.thinking {
  opacity: 0.7;
  font-style: italic;
  color: #6b7280;
}

/* 加载动画 */
@keyframes pulse {
  0%, 100% {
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
</style>
