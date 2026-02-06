<template>
  <div class="chat-review">
    <!-- 顶部导航 -->
    <n-page-header @back="goBack" title="返回项目详情">
      <template #title>
        <span class="page-title">对话审查 - {{ project?.name }}</span>
      </template>
      <template #extra>
        <n-space>
          <n-select
            v-model:value="selectedBranch"
            placeholder="选择分支"
            @update:value="onBranchChange"
            :options="branchOptions"
            style="width: 150px"
          />
          <n-button @click="showSessionDialog" :render-icon="renderIcon(TimeOutline)">
            历史会话
          </n-button>
          <n-button
            @click="exportChat"
            :render-icon="renderIcon(DownloadOutline)"
            :disabled="messages.length === 0"
          >
            导出对话
          </n-button>
          <n-button @click="startNewChat" :render-icon="renderIcon(AddOutline)">
            新建对话
          </n-button>
        </n-space>
      </template>
    </n-page-header>

    <!-- 主内容区 - 聊天界面 -->
    <div class="chat-container">
      <n-card class="chat-card">
        <!-- 消息显示区域 -->
        <div class="messages-container">
          <n-scrollbar ref="scrollbarRef" style="max-height: calc(100vh - 300px)">
            <div class="messages">
              <!-- 欢迎消息 -->
              <div
                v-if="messages.length === 0 && !streaming"
                class="message assistant"
              >
                <div class="message-content">
                  <div
                    class="message-text markdown-content"
                    v-html="renderMarkdown(welcomeMessage)"
                  />
                </div>
              </div>

              <!-- 历史消息和当前对话 -->
              <div
                v-for="(msg, index) in messages"
                :key="index"
                :class="['message', msg.role]"
              >
                <div class="message-content">
                  <div class="message-header" v-if="msg.role === 'assistant'">
                    <n-icon :component="ChatbubblesOutline" />
                    <span class="role-name">AI 助手</span>
                    <n-button
                      text
                      :render-icon="renderIcon(CopyOutline)"
                      @click="copyToClipboard(msg.content)"
                    />
                  </div>
                  <div class="message-header" v-else>
                    <n-icon :component="PersonOutline" />
                    <span class="role-name">你</span>
                  </div>
                  <div
                    class="message-text markdown-content"
                    v-html="renderMarkdown(msg.content)"
                  />
                </div>
              </div>

              <!-- 流式消息 -->
              <div v-if="streamingMessage" class="message assistant">
                <div class="message-content">
                  <div class="message-header">
                    <n-icon :component="ChatbubblesOutline" />
                    <span class="role-name">AI 助手</span>
                  </div>
                  <div
                    class="message-text markdown-content"
                    v-html="renderMarkdown(streamingMessage)"
                  />
                  <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>

              <!-- 加载中 -->
              <div
                v-if="streaming && !streamingMessage"
                class="message assistant"
              >
                <div class="message-content">
                  <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                  <div class="loading-text">AI 正在思考...</div>
                </div>
              </div>
            </div>
          </n-scrollbar>
        </div>

        <!-- 输入区域 -->
        <div class="input-container">
          <n-input
            v-model:value="userInput"
            type="textarea"
            :autosize="{ minRows: 3, maxRows: 8 }"
            placeholder="请输入你的问题...（Shift + Enter 换行，Enter 发送）"
            @keydown.enter.exact="sendMessage"
            :disabled="streaming"
          />
          <div class="input-actions">
            <n-space>
              <span class="input-hint">{{ userInput.length }} 字符</span>
              <n-button
                type="primary"
                @click="sendMessage"
                :loading="streaming"
                :disabled="!userInput.trim()"
              >
                发送
              </n-button>
            </n-space>
          </div>
        </div>
      </n-card>
    </div>

    <!-- 历史会话对话框 -->
    <n-modal v-model:show="sessionDialogVisible" preset="card" title="历史会话" style="width: 60%">
      <n-empty v-if="sessions.length === 0" description="暂无历史会话" />
      <n-timeline v-else>
        <n-timeline-item
          v-for="(session, index) in sessions"
          :key="session.session_id"
          :time="formatTimestamp(session.updated_at)"
          :title="session.title"
        >
          <n-card size="small">
            <div class="session-item">
              <h4>{{ session.title }}</h4>
              <n-space>
                <n-tag size="small">{{ session.branch || "未指定分支" }}</n-tag>
                <n-tag size="small" type="info">
                  {{ session.message_count }} 条消息
                </n-tag>
                <n-button
                  text
                  type="primary"
                  :render-icon="renderIcon(ChatbubblesOutline)"
                  @click="loadSession(session)"
                >
                  加载会话
                </n-button>
              </n-space>
            </div>
          </n-card>
        </n-timeline-item>
      </n-timeline>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, computed, h } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useDialog, useMessage, NIcon } from "naive-ui";
import {
  TimeOutline,
  DownloadOutline,
  AddOutline,
  ChatbubblesOutline,
  PersonOutline,
  CopyOutline,
  DocumentTextOutline,
} from "@vicons/ionicons5";
import { projectApi } from "@/api/projects";
import { fileReviewApi } from "@/api/fileReview";
import { chatReviewApi } from "@/api/chatReview";
import MarkdownIt from "markdown-it";
import hljs from "highlight.js";
import "highlight.js/styles/github-dark.css";

function renderIcon(icon) {
  return () => h(NIcon, null, { default: () => h(icon) });
}

// Markdown 渲染器
const md = new MarkdownIt({
  highlight: function (str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(str, { language: lang, ignoreIllegals: true }).value}</code></pre>`;
      } catch (__) {}
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(str)}</code></pre>`;
  },
});

const route = useRoute();
const router = useRouter();
const dialog = useDialog();
const message = useMessage();
const projectId = ref(parseInt(route.params.id));
const project = ref(null);
const branches = ref([]);
const selectedBranch = ref("");
const sessions = ref([]);
const currentSessionId = ref(null);
const messages = ref([]);
const userInput = ref("");
const streaming = ref(false);
const streamingMessage = ref("");
const sessionDialogVisible = ref(false);
const scrollbarRef = ref(null);

// 分支选项
const branchOptions = computed(() => {
  return branches.value.map(branch => ({
    label: branch.name,
    value: branch.name
  }));
});

// 欢迎消息
const welcomeMessage = computed(() => {
  if (!project.value) return "";

  return `你好！我是代码审查助手 🤖

当前项目：**${project.value.name}**
命名空间：${project.value.namespace}
默认分支：${project.value.default_branch}

我可以帮助你：
- 🔍 分析代码逻辑和架构
- 💡 识别潜在问题
- ✨ 提供改进建议
- 📚 回答代码相关问题

请开始提问吧！`;
});

// 加载项目信息
const loadProject = async () => {
  try {
    const data = await projectApi.getDetail(projectId.value);
    project.value = data;

    // 设置默认分支
    if (data.default_branch) {
      selectedBranch.value = data.default_branch;
    }
  } catch (error) {
    message.error("加载项目信息失败");
    console.error(error);
  }
};

// 加载分支列表
const loadBranches = async () => {
  try {
    const data = await fileReviewApi.getBranches(projectId.value);
    branches.value = data.branches || [];
  } catch (error) {
    console.error("加载分支失败:", error);
  }
};

// 加载会话列表
const loadSessions = async () => {
  try {
    const data = await chatReviewApi.getSessions(projectId.value);
    sessions.value = data.sessions || [];
  } catch (error) {
    console.error("加载会话列表失败:", error);
  }
};

// 创建新会话
const createNewSession = async () => {
  try {
    const data = await chatReviewApi.createSession(projectId.value, {
      branch: selectedBranch.value,
    });
    currentSessionId.value = data.session_id;
    messages.value = [];
    return data.session_id;
  } catch (error) {
    message.error("创建会话失败");
    console.error(error);
    throw error;
  }
};

// 加载历史会话
const loadSession = async (session) => {
  try {
    const data = await chatReviewApi.getHistory(
      projectId.value,
      session.session_id,
    );
    currentSessionId.value = session.session_id;
    selectedBranch.value = session.branch || selectedBranch.value;
    messages.value = data.messages || [];
    sessionDialogVisible.value = false;

    // 滚动到底部
    await nextTick();
    scrollToBottom();
  } catch (error) {
    message.error("加载会话失败");
    console.error(error);
  }
};

// 发送消息
const sendMessage = async () => {
  const msg = userInput.value.trim();
  if (!msg || streaming.value) return;

  // 如果没有会话，先创建
  if (!currentSessionId.value) {
    await createNewSession();
  }

  // 添加用户消息
  messages.value.push({
    role: "user",
    content: msg,
  });
  userInput.value = "";

  // 滚动到底部
  await nextTick();
  scrollToBottom();

  // 开始流式响应
  streaming.value = true;
  streamingMessage.value = "";

  let cancelStream = null;

  try {
    cancelStream = chatReviewApi.chatStream(
      projectId.value,
      {
        session_id: currentSessionId.value,
        message: msg,
      },
      {
        onChunk: (chunk) => {
          streamingMessage.value += chunk;
          scrollToBottom();
        },
        onDone: () => {
          // 将流式消息添加到消息列表
          if (streamingMessage.value) {
            messages.value.push({
              role: "assistant",
              content: streamingMessage.value,
            });
          }
          streamingMessage.value = "";
          streaming.value = false;

          // 刷新会话列表
          loadSessions();
        },
        onError: (error) => {
          message.error(`发送失败: ${error.message}`);
          streaming.value = false;
          streamingMessage.value = "";
        },
      },
    );
  } catch (error) {
    message.error(`发送失败: ${error.message}`);
    streaming.value = false;
    streamingMessage.value = "";
  }
};

// 新建对话
const startNewChat = async () => {
  dialog.warning({
    title: "提示",
    content: "开始新对话将清空当前聊天记录，确认继续？",
    positiveText: "确定",
    negativeText: "取消",
    onPositiveClick: async () => {
      await createNewSession();
      message.success("已创建新对话");
    },
  });
};

// 分支切换
const onBranchChange = async () => {
  dialog.warning({
    title: "提示",
    content: "切换分支将创建新对话，确认继续？",
    positiveText: "确定",
    negativeText: "取消",
    onPositiveClick: async () => {
      await createNewSession();
    },
    onNegativeClick: () => {
      // 用户取消，恢复原来的分支
      const oldSession = sessions.value.find(
        (s) => s.session_id === currentSessionId.value,
      );
      if (oldSession) {
        selectedBranch.value = oldSession.branch;
      }
    },
  });
};

// 显示会话历史
const showSessionDialog = () => {
  loadSessions();
  sessionDialogVisible.value = true;
};

// 导出对话
const exportChat = () => {
  const content = `# 对话审查记录

项目：${project.value?.name}
分支：${selectedBranch.value}
时间：${new Date().toLocaleString()}

## 对话内容

${messages.value
  .map((msg) => {
    const roleName = msg.role === "user" ? "用户" : "AI 助手";
    return `### ${roleName}\n\n${msg.content}\n`;
  })
  .join("\n---\n\n")}
`;

  const blob = new Blob([content], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `chat-review-${Date.now()}.md`;
  link.click();
  URL.revokeObjectURL(url);

  message.success("导出成功");
};

// 复制到剪贴板
const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
    message.success("已复制到剪贴板");
  } catch (error) {
    message.error("复制失败");
  }
};

// 渲染 Markdown
const renderMarkdown = (content) => {
  return md.render(content);
};

// 滚动到底部
const scrollToBottom = () => {
  if (scrollbarRef.value) {
    const container = scrollbarRef.value.scrollbarInstRef?.containerRef;
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }
};

// 格式化时间戳
const formatTimestamp = (timestamp) => {
  if (!timestamp) return "";
  const date = new Date(timestamp * 1000);
  return date.toLocaleString();
};

// 返回上一页
const goBack = () => {
  router.push({ name: "ProjectDetail", params: { id: projectId.value } });
};

// 初始化
onMounted(async () => {
  await loadProject();
  await loadBranches();

  // 创建初始会话
  await createNewSession();
});
</script>

<style scoped>
.chat-review {
  padding: 0;
  min-height: 100vh;
  background: var(--bg-color-page);
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

.chat-container {
  margin-top: var(--spacing-lg);
}

.chat-card {
  height: calc(100vh - 160px);
  display: flex;
  flex-direction: column;
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.messages-container {
  flex: 1;
  overflow: hidden;
  background: linear-gradient(180deg, var(--bg-color-page) 0%, #ffffff 100%);
}

.messages {
  padding: var(--spacing-lg);
  min-height: 100%;
}

.message {
  margin-bottom: var(--spacing-lg);
  display: flex;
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
  max-width: 75%;
  padding: var(--spacing-md) var(--spacing-lg);
  border-radius: var(--radius-lg);
  position: relative;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  transition: all 0.2s ease;
}

.message-content:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.message.user .message-content {
  background: linear-gradient(135deg, var(--primary-color) 0%, #66b1ff 100%);
  color: white;
}

.message.assistant .message-content {
  background: white;
  color: var(--text-primary);
  border: 1px solid var(--border-color-light);
}

.message-header {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  margin-bottom: var(--spacing-sm);
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: 500;
}

.role-name {
  font-weight: 600;
  font-size: 13px;
}

.message-text {
  line-height: 1.7;
  word-wrap: break-word;
  font-size: 14px;
}

.message.user .message-text {
  color: white;
}

.markdown-content {
  font-size: 14px;
}

.markdown-content :deep(pre) {
  margin: var(--spacing-sm) 0;
  padding: var(--spacing-md);
  background: linear-gradient(135deg, #282c34 0%, #21252b 100%);
  border-radius: var(--radius-md);
  overflow-x: auto;
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.markdown-content :deep(code) {
  font-family: "Consolas", "Monaco", "Courier New", monospace;
  font-size: 13px;
}

.markdown-content :deep(p) {
  margin: 8px 0;
}

.markdown-content :deep(h1),
.markdown-content :deep(h2),
.markdown-content :deep(h3) {
  margin: 16px 0 8px 0;
  font-weight: 600;
  color: inherit;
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

.typing-indicator {
  display: flex;
  gap: 4px;
  margin-top: var(--spacing-sm);
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary-color) 0%, #66b1ff 100%);
  animation: typing 1.4s infinite ease-in-out;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%,
  60%,
  100% {
    transform: translateY(0) scale(1);
    opacity: 0.7;
  }
  30% {
    transform: translateY(-10px) scale(1.2);
    opacity: 1;
  }
}

.loading-text {
  margin-top: var(--spacing-sm);
  font-size: 13px;
  color: var(--text-secondary);
}

.input-container {
  padding: var(--spacing-md) var(--spacing-lg);
  border-top: 1px solid var(--border-color-light);
  background: linear-gradient(180deg, #ffffff 0%, #f8f9fa 100%);
}

.input-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: var(--spacing-sm);
}

.input-hint {
  font-size: 13px;
  color: var(--text-secondary);
  margin-right: auto;
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
}

.session-item h4 {
  margin: 0 0 var(--spacing-sm) 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

/* 响应式 */
@media (max-width: 768px) {
  .chat-card {
    height: calc(100vh - 140px);
  }

  .message-content {
    max-width: 90%;
  }

  .messages {
    padding: var(--spacing-md);
  }
}
</style>
