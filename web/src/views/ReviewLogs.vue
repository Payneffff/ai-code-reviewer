<template>
  <div class="review-logs">
    <div class="page-header">
      <n-tabs
        v-model:value="filters.type"
        @update:value="handleTypeChange"
        size="small"
      >
        <n-tab name="push">Push</n-tab>
        <n-tab name="mr">Merge Request</n-tab>
        <n-tab name="file">文件</n-tab>
      </n-tabs>
    </div>

    <n-card :bordered="false" size="small">
      <n-space :size="12">
        <n-select
          v-model:value="filters.status"
          @update:value="fetchLogs"
          clearable
          placeholder="状态"
          style="width: 120px"
          :options="statusOptions"
        />
        <n-select
          v-model:value="filters.author"
          placeholder="作者"
          clearable
          @update:value="fetchLogs"
          style="width: 150px"
          :options="authorOptions"
        />
        <n-select
          v-model:value="filters.project"
          placeholder="项目"
          clearable
          @update:value="fetchLogs"
          style="width: 180px"
          :options="projectOptions"
        />
        <n-button @click="resetFilters">重置</n-button>
      </n-space>
    </n-card>

    <n-card
      v-if="selectedLogs.length > 0"
      :bordered="false"
      size="small"
      class="batch-card"
    >
      <n-space>
        <span>已选 {{ selectedLogs.length }}</span>
        <n-button
          type="success"
          size="small"
          @click="handleBatchProcess"
          :loading="batchLoading"
        >
          标记已处理
        </n-button>
        <n-button size="small" @click="clearSelection">取消</n-button>
      </n-space>
    </n-card>

    <n-card :bordered="false" size="small">
      <n-spin :show="loading">
        <n-data-table
          v-if="logs.length > 0"
          :data="logs"
          :columns="columns"
          :row-key="(row) => row.id"
          :pagination="paginationConfig"
          :checked-row-keys="checkedRowKeys"
          @update:checked-row-keys="handleSelectionChange"
          size="small"
        />
        <n-empty v-if="!loading && logs.length === 0" description="暂无数据" />
      </n-spin>
    </n-card>

    <ReviewDetailDialog
      v-model="detailDialogVisible"
      :detail="currentDetail"
      :detail-type="filters.type"
      @processed="fetchLogs"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, h } from "vue";
import { reviewApi } from "@/api/review";
import { useMessage, useDialog, NTag, NButton } from "naive-ui";
import { Checkmark, OpenOutline } from "@vicons/ionicons5";
import ReviewDetailDialog from "@/components/ReviewDetailDialog.vue";

const message = useMessage();
const dialog = useDialog();

const logs = ref([]);
const authors = ref([]);
const projects = ref([]);
const loading = ref(false);
const batchLoading = ref(false);
const detailDialogVisible = ref(false);
const currentDetail = ref(null);
const selectedLogs = ref([]);
const checkedRowKeys = ref([]);

const pagination = ref({
  page: 1,
  pageSize: 20,
  total: 0,
});

const filters = ref({
  type: "push",
  status: "",
  author: "",
  project: "",
});

const statusOptions = [
  { label: "未处理", value: "pending" },
  { label: "已处理", value: "processed" },
];

const authorOptions = computed(() =>
  authors.value.map((author) => ({ label: author, value: author })),
);

const projectOptions = computed(() =>
  projects.value.map((project) => ({ label: project, value: project })),
);

const paginationConfig = computed(() => ({
  page: pagination.value.page,
  pageSize: pagination.value.pageSize,
  pageSizes: [10, 20, 50],
  showSizePicker: true,
  itemCount: pagination.value.total,
  onChange: (page) => {
    pagination.value.page = page;
    fetchLogs();
  },
  onUpdatePageSize: (pageSize) => {
    pagination.value.pageSize = pageSize;
    pagination.value.page = 1;
    fetchLogs();
  },
}));

const columns = computed(() => {
  const base = [
    { type: "selection" },
    { title: "项目", key: "project_name", width: 150, ellipsis: true },
    { title: "作者", key: "author", width: 100 },
  ];

  if (filters.value.type !== "file") {
    const branchKey =
      filters.value.type === "push" ? "branch" : "source_branch";
    base.push({ title: "分支", key: branchKey, width: 120, ellipsis: true });
  }

  base.push({
    title: "分数",
    key: "score",
    width: 80,
    render: (row) => {
      const score = row.score?.toFixed(1) || "-";
      const num = parseFloat(score);
      let type = "default";
      if (!isNaN(num)) {
        if (num >= 80) type = "success";
        else if (num >= 60) type = "warning";
        else type = "error";
      }
      return h(NTag, { type, size: "small" }, { default: () => score });
    },
  });

  base.push({
    title: "状态",
    key: "status",
    width: 80,
    render: (row) => {
      const processed = row.status === "processed";
      return h(
        NTag,
        { type: processed ? "success" : "warning", size: "small" },
        { default: () => (processed ? "已处理" : "未处理") },
      );
    },
  });

  base.push({
    title: "时间",
    key: "time",
    width: 150,
    render: (row) => row.updated_at,
  });

  base.push({
    title: "操作",
    key: "actions",
    width: 80,
    render: (row) =>
      h(
        NButton,
        {
          size: "small",
          text: true,
          type: "primary",
          onClick: () => showDetail(row),
        },
        { default: () => "详情" },
      ),
  });

  return base;
});

const fetchLogs = async () => {
  loading.value = true;
  try {
    const params = {
      type: filters.value.type,
      page: pagination.value.page,
      page_size: pagination.value.pageSize,
      ...(filters.value.status && { status: filters.value.status }),
      ...(filters.value.author && {
        [filters.value.type === "file" ? "user_ids" : "authors"]:
          filters.value.author,
      }),
      ...(filters.value.project && { project_names: filters.value.project }),
    };

    const data = await reviewApi.getLogs(params);
    if (data.data) {
      logs.value = data.data;
      pagination.value.total = data.total || 0;
    }
  } catch (error) {
    message.error("加载失败");
  } finally {
    loading.value = false;
  }
};

const fetchFilterOptions = async () => {
  try {
    const data = await reviewApi.getFilterOptions({ type: filters.value.type });
    authors.value = data.authors || [];
    projects.value = data.projects || [];
  } catch (error) {
    console.error("获取筛选选项失败:", error);
  }
};

const handleTypeChange = () => {
  filters.value.author = "";
  filters.value.project = "";
  pagination.value.page = 1;
  fetchFilterOptions();
  fetchLogs();
};

const resetFilters = () => {
  filters.value = { type: "push", status: "", author: "", project: "" };
  pagination.value.page = 1;
  fetchLogs();
};

const handleSelectionChange = (keys) => {
  checkedRowKeys.value = keys;
  selectedLogs.value = logs.value.filter((log) => keys.includes(log.id));
};

const clearSelection = () => {
  selectedLogs.value = [];
  checkedRowKeys.value = [];
};

const handleBatchProcess = async () => {
  const pending = selectedLogs.value.filter(
    (log) => log.status !== "processed",
  );
  if (pending.length === 0) {
    message.warning("没有待处理的记录");
    return;
  }

  dialog.warning({
    title: "确认",
    content: `确定标记 ${pending.length} 条为已处理？`,
    positiveText: "确定",
    negativeText: "取消",
    onPositiveClick: async () => {
      batchLoading.value = true;
      let success = 0;
      for (const log of pending) {
        try {
          await reviewApi.updateLogStatus(log.id, {
            type: filters.value.type,
            status: "processed",
          });
          success++;
        } catch (error) {
          console.error(`处理失败: ${log.id}`);
        }
      }
      message.success(`成功处理 ${success} 条`);
      clearSelection();
      fetchLogs();
      batchLoading.value = false;
    },
  });
};

const formatDate = (timestamp) => {
  if (!timestamp) return "-";
  const ts = typeof timestamp === "string" ? parseInt(timestamp) : timestamp;
  if (isNaN(ts)) return "-";
  return new Date(ts * 1000).toLocaleString("zh-CN");
};

const showDetail = async (log) => {
  detailDialogVisible.value = true;
  currentDetail.value = null;
  try {
    const data = await reviewApi.getLogDetail(log.id, {
      type: filters.value.type,
    });
    currentDetail.value = data;
  } catch (error) {
    message.error("获取详情失败");
    detailDialogVisible.value = false;
  }
};

onMounted(() => {
  fetchLogs();
  fetchFilterOptions();
});
</script>

<style scoped>
.review-logs {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-header {
  margin-bottom: 8px;
  flex-shrink: 0;
}

.batch-card {
  margin-bottom: 8px;
  flex-shrink: 0;
}
</style>
