<template>
  <div class="file-review">
    <div class="page-header">
      <div class="header-left">
        <n-button text @click="goBack">
          <template #icon
            ><n-icon><ArrowBack /></n-icon
          ></template>
          返回
        </n-button>
        <span class="title">文件审查 - {{ project?.name }}</span>
      </div>
      <n-space>
        <n-button @click="showHistoryDialog">历史</n-button>
        <n-button @click="exportResults" :disabled="chatMessages.length === 0"
          >导出</n-button
        >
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
            @update:value="onBranchChange"
            :options="branchOptions"
            style="margin-bottom: 12px"
          />

          <n-input
            v-model:value="searchKeyword"
            placeholder="搜索文件..."
            clearable
            style="margin-bottom: 12px"
          >
            <template #prefix
              ><n-icon><Search /></n-icon
            ></template>
          </n-input>

          <div class="file-tree-wrapper">
            <n-tree
              :data="filteredFileTreeData"
              :node-props="treeNodeProps"
              :show-irrelevant-nodes="false"
              :checkable="true"
              :on-load="handleLoad"
              :checked-keys="checkedKeys"
              @update:checked-keys="handleCheck"
              key-field="path"
              children-field="children"
              label-field="name"
              :render-label="renderTreeLabel"
              :cascade="true"
              style="max-height: calc(100vh - 340px); overflow: auto"
            />
          </div>

          <div class="action-bar">
            <n-button
              type="primary"
              @click="startReview"
              :disabled="selectedFiles.length === 0"
              :loading="reviewing"
            >
              开始审查 ({{ selectedFiles.length }})
            </n-button>
            <n-button
              @click="clearSelection"
              :disabled="selectedFiles.length === 0"
            >
              清空
            </n-button>
          </div>
        </n-card>
      </div>

      <div class="right-panel">
        <n-card size="small">
          <template #header>
            <div class="card-header">
              <span>审查结果</span>
              <n-space
                v-if="chatMessages.length > 0 || errorMessages.length > 0"
              >
                <n-tag type="success" size="small"
                  >{{ chatMessages.length }} 成功</n-tag
                >
                <n-tag
                  v-if="errorMessages.length > 0"
                  type="error"
                  size="small"
                >
                  {{ errorMessages.length }} 失败
                </n-tag>
              </n-space>
            </div>
          </template>

          <div class="result-list">
            <div
              v-if="
                chatMessages.length === 0 &&
                errorMessages.length === 0 &&
                !reviewing
              "
              class="empty"
            >
              <n-empty description="选择文件后开始审查" />
            </div>

            <div
              v-for="(msg, index) in chatMessages"
              :key="index"
              class="result-item success"
            >
              <div class="result-header">
                <span class="file-name">{{ getFileName(msg.file_path) }}</span>
                <n-tag :type="getScoreType(msg.score)" size="small">
                  {{ msg.score?.toFixed(1) || "-" }}分
                </n-tag>
              </div>
              <div
                class="result-content"
                v-html="renderMarkdown(msg.content)"
              />
            </div>

            <div
              v-for="(msg, index) in errorMessages"
              :key="'error-' + index"
              class="result-item error"
            >
              <div class="result-header">
                <span class="file-name">{{ getFileName(msg.file_path) }}</span>
                <n-tag type="error" size="small">失败</n-tag>
              </div>
              <div class="result-content error-text">{{ msg.error }}</div>
            </div>

            <div v-if="reviewing" class="result-item loading">
              <n-spin size="small" />
              <span>AI 审查中...</span>
            </div>
          </div>
        </n-card>
      </div>
    </div>

    <n-modal
      v-model:show="historyDialogVisible"
      preset="card"
      title="历史记录"
      style="width: 60%"
    >
      <n-spin :show="historyLoading">
        <n-timeline v-if="reviewHistory.length > 0">
          <n-timeline-item
            v-for="(item, index) in reviewHistory"
            :key="item.id || index"
            :time="formatDate(item.created_at)"
            :title="item.project_name"
          >
            <n-card size="small">
              <div class="history-item">
                <div class="history-header">
                  <n-tag size="small" type="info"
                    >用户：{{ item.user_id }}</n-tag
                  >
                  <n-tag size="small">分支：{{ item.branch }}</n-tag>
                  <n-tag :type="getScoreType(item.score)" size="small">
                    {{ item.score?.toFixed(1) || "-" }}分
                  </n-tag>
                </div>
                <div class="history-files">
                  <n-tag
                    v-for="file in (item.file_paths || []).slice(0, 3)"
                    :key="file"
                    size="small"
                    style="margin: 2px"
                  >
                    {{ file }}
                  </n-tag>
                  <n-tag
                    v-if="(item.file_paths || []).length > 3"
                    size="small"
                    type="info"
                  >
                    +{{ (item.file_paths || []).length - 3 }} 更多
                  </n-tag>
                </div>
                <n-button
                  size="small"
                  text
                  type="primary"
                  @click="showHistoryDetail(item)"
                >
                  查看详情
                </n-button>
              </div>
            </n-card>
          </n-timeline-item>
        </n-timeline>
        <n-empty v-else description="暂无历史记录" />
      </n-spin>
    </n-modal>

    <ReviewDetailDialog
      v-model="historyDetailDialogVisible"
      :detail="currentHistoryDetail"
      :detail-type="'history'"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, h } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useProjectStore } from "@/stores/projects";
import { fileReviewApi } from "@/api/fileReview";
import { useMessage, NIcon } from "naive-ui";
import { ArrowBack, Search } from "@vicons/ionicons5";
import MarkdownIt from "markdown-it";
import hljs from "highlight.js";
import "highlight.js/styles/github-dark.css";
import ReviewDetailDialog from "@/components/ReviewDetailDialog.vue";

const md = new MarkdownIt({
  highlight: (str, lang) => {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(str, { language: lang }).value;
      } catch (__) {}
    }
    return "";
  },
});

const route = useRoute();
const router = useRouter();
const projectStore = useProjectStore();
const message = useMessage();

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
const branchCache = ref({});
const fileTreeCache = ref({});

const branchOptions = computed(() =>
  branches.value.map((b) => ({ label: b.name, value: b.name })),
);

const treeNodeProps = ({ option }) => ({
  class: option.type === "blob" ? "tree-node-file" : "tree-node-dir",
});

const renderTreeLabel = ({ option }) => {
  return h("span", { class: "tree-node" }, [
    h("span", { class: option.type === "tree" ? "icon-folder" : "icon-doc" }),
    h("span", { style: "margin-left: 4px" }, option.name),
  ]);
};

const formatDate = (ts) => {
  if (!ts) return "-";
  return new Date(ts * 1000).toLocaleString("zh-CN");
};

const getFileName = (path) => (path ? path.split("/").pop() : "");
const getScoreType = (score) => {
  if (typeof score !== "number" || isNaN(score)) return "default";
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "error";
};

const renderMarkdown = (content) => md.render(content || "");

const loadBranches = async () => {
  branchesLoading.value = true;
  try {
    const pid = parseInt(route.params.id);
    const cacheKey = `project_${pid}_branches`;
    if (branchCache.value[cacheKey]) {
      branches.value = branchCache.value[cacheKey];
    } else {
      const resp = await fileReviewApi.getBranches(pid);
      branches.value = resp.branches || [];
      branchCache.value[cacheKey] = branches.value;
    }
    if (!project.value) project.value = projectStore.currentProject;
    selectedBranch.value =
      project.value?.default_branch || branches.value[0]?.name;
    if (selectedBranch.value) await loadRootFileTree();
  } catch (error) {
    message.error("加载分支失败");
  } finally {
    branchesLoading.value = false;
  }
};

const handleLoad = async (node) => {
  if (!node.isLeaf) {
    try {
      const pid = parseInt(route.params.id);
      const cacheKey = `project_${pid}_branch_${selectedBranch.value}_path_${node.key}`;
      let items = fileTreeCache.value[cacheKey];
      if (!items) {
        const resp = await fileReviewApi.getFileTree(pid, {
          branch: selectedBranch.value,
          path: node.key,
        });
        items = resp.file_tree || [];
        fileTreeCache.value[cacheKey] = items;
      }
      node.children = items.map((i) => ({
        ...i,
        key: i.path,
        label: i.name,
        isLeaf: i.type === "blob",
        children: undefined,
      }));
    } catch (error) {
      node.children = [];
    }
  }
};

const loadRootFileTree = async () => {
  try {
    const pid = parseInt(route.params.id);
    const cacheKey = `project_${pid}_branch_${selectedBranch.value}_path_`;
    let items = fileTreeCache.value[cacheKey];
    if (!items) {
      const resp = await fileReviewApi.getFileTree(pid, {
        branch: selectedBranch.value,
        path: "",
      });
      items = resp.file_tree || [];
      fileTreeCache.value[cacheKey] = items;
    }
    fileTreeData.value = items.map((i) => ({
      ...i,
      key: i.path,
      label: i.name,
      isLeaf: i.type === "blob",
      children: undefined,
    }));
    filteredFileTreeData.value = fileTreeData.value;
  } catch (error) {
    message.error("加载文件树失败");
  }
};

const onBranchChange = async () => {
  selectedFiles.value = [];
  checkedKeys.value = [];
  searchKeyword.value = "";
  fileTreeCache.value = {};
  await loadRootFileTree();
};

const handleCheck = (keys) => {
  checkedKeys.value = keys;
  selectedFiles.value = keys.filter((key) => {
    const node = findNode(fileTreeData.value, key);
    return node && node.type === "blob";
  });
  if (selectedFiles.value.length > 5) message.warning("最多5个文件");
};

const findNode = (data, key) => {
  for (const item of data) {
    if (item.key === key) return item;
    if (item.children) {
      const found = findNode(item.children, key);
      if (found) return found;
    }
  }
  return null;
};

const clearSelection = () => {
  checkedKeys.value = [];
  selectedFiles.value = [];
};

const startReview = async () => {
  if (selectedFiles.value.length === 0) return message.warning("请选择文件");
  reviewing.value = true;
  chatMessages.value = [];
  errorMessages.value = [];
  try {
    const pid = parseInt(route.params.id);
    const resp = await fileReviewApi.reviewFiles(pid, {
      branch: selectedBranch.value,
      file_paths: selectedFiles.value,
    });
    resp.results.forEach((r) =>
      r.error ? errorMessages.value.push(r) : chatMessages.value.push(r),
    );
    message.success(
      `完成：${chatMessages.value.length} 成功，${errorMessages.value.length} 失败`,
    );
  } catch (error) {
    message.error("审查失败");
  } finally {
    reviewing.value = false;
  }
};

const showHistoryDialog = async () => {
  historyLoading.value = true;
  historyDialogVisible.value = true;
  reviewHistory.value = [];
  try {
    const pid = parseInt(route.params.id);
    const resp = await fileReviewApi.getFileReviewLogs(pid, { limit: 50 });
    reviewHistory.value = resp.data || [];
  } catch (error) {
    message.error("加载历史失败");
  } finally {
    historyLoading.value = false;
  }
};

const showHistoryDetail = (item) => {
  currentHistoryDetail.value = { ...item, updated_at: item.created_at };
  historyDetailDialogVisible.value = true;
};

const exportResults = () => {
  if (chatMessages.value.length === 0) return message.warning("无结果可导出");
  let mdTxt = `# 审查报告\n\n项目：${project.value?.name}\n分支：${selectedBranch.value}\n\n---\n\n`;
  chatMessages.value.forEach((m, i) => {
    mdTxt += `## ${i + 1}. ${getFileName(m.file_path)}\n\n分数：${m.score?.toFixed(1)}\n\n${m.content}\n\n---\n\n`;
  });
  const blob = new Blob([mdTxt], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `review-${Date.now()}.md`;
  a.click();
  URL.revokeObjectURL(url);
  message.success("导出成功");
};

const goBack = () => router.go(-1);

onMounted(async () => {
  const pid = parseInt(route.params.id);
  await projectStore.fetchProjectComplete(pid);
  project.value = projectStore.currentProject;
  await loadBranches();
});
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
  grid-template-columns: 400px 1fr;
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
  gap: 8px;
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
  max-width: 200px;
}

.result-content {
  font-size: 13px;
  line-height: 1.5;
}
.error-text {
  color: #dc2626;
}

.history-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.history-header {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.history-files {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}

.icon-folder::before {
  content: "📁";
}
.icon-doc::before {
  content: "📄";
}

@media (max-width: 768px) {
  .main-content {
    grid-template-columns: 1fr;
    overflow-y: auto;
  }
}
</style>
