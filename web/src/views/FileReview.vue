<template>
  <div class="file-review">
    <!-- 顶部导航 -->
    <n-page-header @back="goBack" title="返回项目详情">
      <template #title>
        <span class="page-title">文件审查 - {{ project?.name }}</span>
      </template>
      <template #extra>
        <n-space>
          <n-button @click="showHistoryDialog" :render-icon="renderIcon(TimeOutline)">
            历史记录
          </n-button>
          <n-button
            @click="exportResults"
            :render-icon="renderIcon(DownloadOutline)"
            :disabled="chatMessages.length === 0"
          >
            导出结果
          </n-button>
        </n-space>
      </template>
    </n-page-header>

    <!-- 主内容区 - 左右分栏 -->
    <n-row :gutter="20" class="main-content">
      <!-- 左侧: 分支选择 + 文件树 -->
      <n-col :span="12">
        <n-card>
          <template #header>
            <div class="card-header">
              <span>选择文件</span>
              <n-tag v-if="selectedFiles.length > 0" type="info" size="small">
                已选 {{ selectedFiles.length }}/5
              </n-tag>
            </div>
          </template>

          <!-- 分支选择器 -->
          <n-select
            v-model:value="selectedBranch"
            placeholder="请选择分支"
            @update:value="onBranchChange"
            :loading="branchesLoading"
            :options="branchOptions"
            style="margin-bottom: 16px"
          />

          <!-- 文件搜索 -->
          <n-input
            v-model:value="searchKeyword"
            placeholder="搜索文件..."
            clearable
            style="margin-bottom: 16px"
            @input="handleSearch"
          >
            <template #prefix>
              <n-icon :component="SearchOutline" />
            </template>
            <template #suffix>
              <n-button text @click="expandAllNodes" :render-icon="renderIcon(FolderOpenOutline)">
                展开所有
              </n-button>
            </template>
          </n-input> 
          <!-- 文件树 -->
          <div class="file-tree-wrapper">
            <n-tree
              ref="fileTreeRef"
              :data="filteredFileTreeData"
              :node-props="treeNodeProps"
              :show-irrelevant-nodes="false"
              :expand-on-click="false"
              :checkable="true"
              :on-load="handleLoad"
              :checked-keys="checkedKeys"
              @update:checked-keys="handleCheck"
              key-field="path"
              children-field="children"
              label-field="name"
              :render-label="renderTreeLabel"
              :cascade="true"
              class="file-tree"
            />
          </div>

          <!-- 操作按钮 -->
          <div class="action-buttons">
            <n-button
              type="primary"
              @click="startReview"
              :disabled="selectedFiles.length === 0 || selectedFiles.length > 5"
              :loading="reviewing"
            >
              开始审查 ({{ selectedFiles.length }}/5)
            </n-button>
            <n-button @click="clearSelection">清空</n-button>
          </div>
        </n-card>
      </n-col>

      <!-- 右侧: AI 聊天界面 -->
      <n-col :span="12">
        <n-card>
          <template #header>
            <div class="card-header">
              <span>AI 审查结果</span>
              <n-space
                v-if="chatMessages.length > 0 || errorMessages.length > 0"
              >
                <n-tag type="success" size="small">成功 {{ chatMessages.length }}</n-tag>
                <n-tag type="error" v-if="errorMessages.length > 0" size="small">
                  失败 {{ errorMessages.length }}
                </n-tag>
              </n-space>
            </div>
          </template>

          <!-- 聊天消息区域 -->
          <div class="chat-container">
            <n-scrollbar style="max-height: calc(100vh - 420px)">
              <div class="messages">
                <!-- 用户消息 -->
                <div
                  v-if="chatMessages.length > 0 || errorMessages.length > 0"
                  class="message user"
                >
                  <div class="message-content">
                    <div class="message-text">
                      请审查以下 {{ selectedFiles.length }} 个文件：
                      <ul>
                        <li v-for="file in selectedFiles" :key="file">
                          {{ getFileName(file) }}
                        </li>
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
                      <n-icon :component="DocumentTextOutline" />
                      <span class="file-name" :title="msg.file_path">
                        {{ getFileName(msg.file_path) }}
                      </span>
                      <n-tag :type="getScoreType(msg.score)" size="small">
                        {{ msg.score?.toFixed(1) || "-" }}分
                      </n-tag>
                      <n-button
                        text
                        :render-icon="renderIcon(CopyOutline)"
                        @click="copyToClipboard(msg.content)"
                      />
                    </div>
                    <div
                      class="message-text markdown-content"
                      v-html="renderMarkdown(msg.content)"
                    />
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
                      <n-icon :component="WarningOutline" />
                      <span class="file-name" :title="msg.file_path">
                        {{ getFileName(msg.file_path) }}
                      </span>
                      <n-button
                        text
                        :render-icon="renderIcon(RefreshOutline)"
                        @click="retryReview(msg)"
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
                <div
                  v-if="
                    chatMessages.length === 0 &&
                    errorMessages.length === 0 &&
                    !reviewing
                  "
                  class="empty-state"
                >
                  <n-empty description="请在左侧选择文件并开始审查" />
                </div>
              </div>
            </n-scrollbar>
          </div>
        </n-card>
      </n-col>
    </n-row>

    <!-- 历史记录对话框 -->
    <n-modal v-model:show="historyDialogVisible" preset="card" title="审查历史记录" style="width: 70%">
      <n-spin :show="historyLoading">
        <n-timeline v-if="reviewHistory.length > 0">
          <n-timeline-item
            v-for="(item, index) in reviewHistory"
            :key="item.id || index"
            :time="item.created_at"
            :title="item.project_name"
          >
            <n-card size="small">
              <div class="history-item">
                <div class="history-header">
                  <span><strong>项目：</strong>{{ item.project_name }}</span>
                  <n-tag size="small" type="info">用户：{{ item.user_id }}</n-tag>
                  <n-tag size="small" type="warning">分支：{{ item.branch }}</n-tag>
                </div>
                <div class="history-files">
                  <strong>审查文件：</strong>
                  <div style="margin-top: 8px">
                    <n-tag
                      v-for="file in item.file_paths"
                      :key="file"
                      size="small"
                      style="margin: 2px"
                    >
                      {{ file }}
                    </n-tag>
                  </div>
                </div>
                <div class="history-stats">
                  <n-tag :type="getScoreType(item.score)">
                    分数：{{ item.score?.toFixed(1) || "-" }}分
                  </n-tag>
                  <n-button
                    type="primary"
                    size="small"
                    text
                    @click="showHistoryDetail(item)"
                    style="margin-left: 8px"
                  >
                    查看详情
                  </n-button>
                </div>
              </div>
            </n-card>
          </n-timeline-item>
        </n-timeline>
        <n-empty v-else description="暂无历史记录" />
      </n-spin>
    </n-modal>

    <!-- 历史记录详情对话框 -->
    <ReviewDetailDialog
      v-model="historyDetailDialogVisible"
      :detail="currentHistoryDetail"
      :detail-type="'history'"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, watch, h, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useProjectStore } from "@/stores/projects";
import { fileReviewApi } from "@/api/fileReview";
import { useMessage, NIcon } from "naive-ui";
import {
  DocumentTextOutline,
  FolderOutline,
  WarningOutline,
  TimeOutline,
  DownloadOutline,
  SearchOutline,
  FolderOpenOutline,
  CopyOutline,
  RefreshOutline,
} from "@vicons/ionicons5";
import MarkdownIt from "markdown-it";
import hljs from "highlight.js";
import ReviewDetailDialog from "@/components/ReviewDetailDialog.vue";

function renderIcon(icon) {
  return () => h(NIcon, null, { default: () => h(icon) });
}

// Markdown 渲染器
const md = new MarkdownIt({
  highlight: function (str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(str, { language: lang }).value;
      } catch (__) {}
    }
    return "";
  },
});

// Import highlight.js styles
import "highlight.js/styles/github-dark.css";

const route = useRoute();
const router = useRouter();
const projectStore = useProjectStore();
const message = useMessage();

// 数据
const project = ref(null);
const branches = ref([]);
const selectedBranch = ref("");
const branchesLoading = ref(false);
const fileTreeData = ref([]);
const filteredFileTreeData = ref([]);
const selectedFiles = ref([]);
const reviewing = ref(false);
const chatMessages = ref([]);
const errorMessages = ref([]);
const searchKeyword = ref("");
const historyDialogVisible = ref(false);
const reviewHistory = ref([]);
const historyDetailDialogVisible = ref(false);
const currentHistoryDetail = ref(null);
const historyLoading = ref(false);
const checkedKeys = ref([]);

// 缓存
const branchCache = ref({});
const fileTreeCache = ref({});

// 分支选项
const branchOptions = computed(() => {
  return branches.value.map(branch => ({
    label: branch.name,
    value: branch.name
  }));
});

// Tree 节点属性
const treeNodeProps = ({ option }) => {
  return {
    class: option.type === 'blob' ? 'tree-node-file' : 'tree-node-dir'
  };
};

// 自定义 Tree 节点渲染
const renderTreeLabel = ({ option }) => {
  return h('span', { class: 'tree-node' }, [
    h('span', { class: 'node-icon' }, [
      option.type === 'tree'
        ? h('i', { class: 'icon-folder' })
        : h('i', { class: 'icon-document' })
    ]),
    h('span', { class: 'node-label' }, option.name),
    option.size ? h('span', { class: 'node-size' }, formatSize(option.size)) : null
  ]);
};

// 加载分支列表（带缓存）
const loadBranches = async () => {
  branchesLoading.value = true;
  try {
    const projectId = parseInt(route.params.id);

    // 检查缓存
    const cacheKey = `project_${projectId}_branches`;
    if (branchCache.value[cacheKey]) {
      branches.value = branchCache.value[cacheKey];
    } else {
      const response = await fileReviewApi.getBranches(projectId);
      branches.value = response.branches || [];
      branchCache.value[cacheKey] = branches.value;
    }

    // 默认选择默认分支
    if (!project.value) {
      project.value = projectStore.currentProject;
    }
    selectedBranch.value =
      project.value?.default_branch || branches.value[0]?.name;

    // 加载根目录文件树
    if (selectedBranch.value) {
      await loadRootFileTree();
    }
  } catch (error) {
    message.error("加载分支失败: " + error.message);
  } finally {
    branchesLoading.value = false;
  }
};

// 懒加载文件树节点
const handleLoad = async (node) => { 
  if (!node.isLeaf) {
    try {
      const projectId = parseInt(route.params.id);
      const cacheKey = `project_${projectId}_branch_${selectedBranch.value}_path_${node.key}`;

      let items;
      if (fileTreeCache.value[cacheKey]) {
        items = fileTreeCache.value[cacheKey];
      } else {
        const response = await fileReviewApi.getFileTree(projectId, {
          branch: selectedBranch.value,
          path: node.key,
        });
        items = response.file_tree || [];
        fileTreeCache.value[cacheKey] = items;
      }

      node.children = items.map((item) => ({
        ...item,
        key: item.path,
        label: item.name,
        isLeaf: item.type === "blob",
        children: undefined,
      }));
    } catch (error) {
      message.error("加载文件树失败: " + error.message);
      node.children = [];
    }
  }
};

// 加载根目录文件树
const loadRootFileTree = async () => {
  try {
    const projectId = parseInt(route.params.id);
    const cacheKey = `project_${projectId}_branch_${selectedBranch.value}_path_`;

    let items;
    if (fileTreeCache.value[cacheKey]) {
      items = fileTreeCache.value[cacheKey];
    } else {
      const response = await fileReviewApi.getFileTree(projectId, {
        branch: selectedBranch.value,
        path: "",
      });
      items = response.file_tree || [];
      fileTreeCache.value[cacheKey] = items;
    }

    fileTreeData.value = items.map((item) => ({
      ...item,
      key: item.path,
      label: item.name,
      isLeaf: item.type === "blob",
      children: undefined,
    }));
    filteredFileTreeData.value = fileTreeData.value;
  } catch (error) {
    message.error("加载文件树失败: " + error.message);
  }
};

// 分支切换
const onBranchChange = async () => {
  // 清空选择
  selectedFiles.value = [];
  checkedKeys.value = [];
  // 清空搜索
  searchKeyword.value = "";
  // 清除缓存
  fileTreeCache.value = {};
  // 重新加载文件树
  await loadRootFileTree();
};

// 文件搜索
const handleSearch = debounce(() => {
  if (searchKeyword.value) {
    const keyword = searchKeyword.value.toLowerCase();
    filteredFileTreeData.value = filterTreeData(fileTreeData.value, keyword);
  } else {
    filteredFileTreeData.value = fileTreeData.value;
  }
}, 300);

// 递归过滤树数据
const filterTreeData = (data, keyword) => {
  return data.reduce((acc, item) => {
    const nameMatch = item.name.toLowerCase().includes(keyword);
    const hasMatchingChildren = item.children?.length > 0 &&
      filterTreeData(item.children, keyword).length > 0;

    if (nameMatch || hasMatchingChildren) {
      const newItem = { ...item };
      if (item.children) {
        newItem.children = filterTreeData(item.children, keyword);
      }
      acc.push(newItem);
    }
    return acc;
  }, []);
};

// 展开所有节点
const expandAllNodes = () => {
  // Naive UI Tree 组件会自动展开已加载的节点
  message.info("已展开所有已加载的节点");
};

// 处理复选框变化
const handleCheck = (keys) => {
  checkedKeys.value = keys;
  // 只选择文件（不包含目录）
  selectedFiles.value = keys.filter(key => {
    const node = findNodeByKey(fileTreeData.value, key);
    return node && node.type === 'blob';
  });

  // 限制最多5个
  if (selectedFiles.value.length > 5) {
    message.warning("最多只能选择5个文件");
  }
};

// 查找节点
const findNodeByKey = (data, key) => {
  for (const item of data) {
    if (item.key === key) return item;
    if (item.children) {
      const found = findNodeByKey(item.children, key);
      if (found) return found;
    }
  }
  return null;
};

// 清空选择
const clearSelection = () => {
  checkedKeys.value = [];
  selectedFiles.value = [];
};

// 开始审查
const startReview = async () => {
  if (selectedFiles.value.length === 0) {
    message.warning("请至少选择一个文件");
    return;
  }
  if (selectedFiles.value.length > 5) {
    message.warning("最多只能选择5个文件");
    return;
  }

  reviewing.value = true;
  chatMessages.value = [];
  errorMessages.value = [];

  try {
    const projectId = parseInt(route.params.id);
    const response = await fileReviewApi.reviewFiles(projectId, {
      branch: selectedBranch.value,
      file_paths: selectedFiles.value,
    });

    // 分离成功和失败的结果
    response.results.forEach((result) => {
      if (result.error) {
        errorMessages.value.push(result);
      } else {
        chatMessages.value.push(result);
      }
    });

    const successCount = chatMessages.value.length;
    const errorCount = errorMessages.value.length;

    if (errorCount > 0) {
      message.warning(
        `审查完成：成功 ${successCount} 个，失败 ${errorCount} 个`,
      );
    } else {
      message.success(`审查完成！共 ${successCount} 个文件`);
    }
  } catch (error) {
    message.error("审查失败: " + error.message);
  } finally {
    reviewing.value = false;
  }
};

// 重试审查失败的文件
const retryReview = async (failedMsg) => {
  reviewing.value = true;
  try {
    const projectId = parseInt(route.params.id);
    const response = await fileReviewApi.reviewFiles(projectId, {
      branch: selectedBranch.value,
      file_paths: [failedMsg.file_path],
    });

    if (response.results && response.results.length > 0) {
      const result = response.results[0];
      // 从错误列表中移除
      errorMessages.value = errorMessages.value.filter(
        (m) => m.file_path !== failedMsg.file_path,
      );

      if (result.error) {
        errorMessages.value.push(result);
        message.error("重试失败: " + result.error);
      } else {
        chatMessages.value.push(result);
        message.success("重试成功！");
      }
    }
  } catch (error) {
    message.error("重试失败: " + error.message);
  } finally {
    reviewing.value = false;
  }
};

// 复制到剪贴板
const copyToClipboard = async (content) => {
  try {
    await navigator.clipboard.writeText(content);
    message.success("已复制到剪贴板");
  } catch (error) {
    message.error("复制失败");
  }
};

// 渲染 Markdown
const renderMarkdown = (content) => {
  return md.render(content || "");
};

// 获取文件名
const getFileName = (path) => {
  if (!path) return "";
  return path.split("/").pop();
};

// 格式化文件大小
const formatSize = (bytes) => {
  if (!bytes) return "";
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
};

// 获取分数类型
const getScoreType = (score) => {
  if (typeof score !== "number" || isNaN(score)) return "default";
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "error";
};

const showHistoryDialog = async () => {
  historyLoading.value = true;
  historyDialogVisible.value = true;
  reviewHistory.value = [];

  try {
    const projectId = parseInt(route.params.id);
    const response = await fileReviewApi.getFileReviewLogs(projectId, {
      limit: 50,
    });

    if (response.data) {
      reviewHistory.value = response.data;
    }
  } catch (error) {
    console.error("Failed to load history:", error);
    message.error("加载历史记录失败");
  } finally {
    historyLoading.value = false;
  }
};

// 显示历史记录详情
const showHistoryDetail = (item) => {
  // 将 API 返回的数据转换为审查详情组件需要的格式
  currentHistoryDetail.value = {
    ...item,
    // 确保时间格式正确
    updated_at: item.created_at,
  };

  historyDetailDialogVisible.value = true;
};

// 导出结果
const exportResults = () => {
  if (chatMessages.value.length === 0) {
    message.warning("没有可导出的审查结果");
    return;
  }

  let markdown = `# 代码审查报告\n\n`;
  markdown += `**项目**: ${project.value?.name}\n`;
  markdown += `**分支**: ${selectedBranch.value}\n`;
  markdown += `**时间**: ${new Date().toLocaleString("zh-CN")}\n\n`;
  markdown += `---\n\n`;

  chatMessages.value.forEach((msg, index) => {
    markdown += `## ${index + 1}. ${getFileName(msg.file_path)}\n\n`;
    markdown += `**分数**: ${msg.score?.toFixed(1) || "-"}分\n\n`;
    markdown += `${msg.content}\n\n`;
    markdown += `---\n\n`;
  });

  // 添加错误信息
  if (errorMessages.value.length > 0) {
    markdown += `## 审查失败的文件\n\n`;
    errorMessages.value.forEach((msg) => {
      markdown += `- ${getFileName(msg.file_path)}: ${msg.error}\n`;
    });
  }

  // 下载文件
  const blob = new Blob([markdown], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `code-review-${new Date().getTime()}.md`;
  link.click();
  URL.revokeObjectURL(url);

  message.success("导出成功");
};

// 防抖函数
function debounce(fn, delay) {
  let timer = null;
  return function (...args) {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      fn.apply(this, args);
    }, delay);
  };
}

// 返回
const goBack = () => {
  router.go(-1);
};

const fileTreeRef = ref(null);

onMounted(async () => {
  const projectId = parseInt(route.params.id);
  await projectStore.fetchProjectComplete(projectId);
  project.value = projectStore.currentProject;
  await loadBranches();
});

// 监听搜索关键词变化
watch(searchKeyword, (val) => {
  handleSearch();
});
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
.file-tree-wrapper {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.file-tree {
  flex: 1;
  overflow: auto;
  margin-bottom: var(--spacing-lg);
  max-height: calc(100vh - 420px);
  border: 1px solid var(--border-color-lighter);
  border-radius: var(--radius-md);
  padding: var(--spacing-sm);
}

.tree-node {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  flex: 1;
}

.node-icon {
  display: flex;
  align-items: center;
}

.icon-folder::before {
  content: "📁";
}

.icon-document::before {
  content: "📄";
}

.node-label {
  flex: 1;
  font-size: 14px;
}

.node-size {
  font-size: 12px;
  color: var(--text-secondary);
  margin-left: 8px;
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
  font-family: "Consolas", "Monaco", "Courier New", monospace;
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
  0%,
  60%,
  100% {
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
  flex-wrap: wrap;
  gap: 8px;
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
</style>
