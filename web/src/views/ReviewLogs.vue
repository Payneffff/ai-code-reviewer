<template>
  <div class="review-logs">
    <n-page-header title="代码审查日志" class="page-header" />

    <!-- 筛选器 -->
    <n-card :bordered="false" class="filter-card">
      <n-form inline :model="filters">
        <n-form-item label="类型">
          <n-select
            v-model:value="filters.type"
            @update:value="handleTypeChange"
            style="width: 150px"
            :options="typeOptions"
          />
        </n-form-item>

        <n-form-item label="状态">
          <n-select
            v-model:value="filters.status"
            @update:value="fetchLogs"
            clearable
            style="width: 120px"
            placeholder="全部"
            :options="statusOptions"
          />
        </n-form-item>

        <n-form-item label="作者">
          <n-select
            v-model:value="filters.author"
            placeholder="全部"
            clearable
            @update:value="fetchLogs"
            style="width: 150px"
            :options="authorOptions"
          />
        </n-form-item>

        <n-form-item label="项目">
          <n-select
            v-model:value="filters.project"
            placeholder="全部"
            clearable
            @update:value="fetchLogs"
            style="width: 200px"
            :options="projectOptions"
          />
        </n-form-item>

        <n-form-item>
          <n-button @click="resetFilters">重置</n-button>
        </n-form-item>
      </n-form>
    </n-card>

    <!-- 批量操作栏 -->
    <n-card
      v-if="selectedLogs.length > 0"
      :bordered="false"
      class="batch-action-card"
    >
      <n-space>
        <span class="batch-info">已选择 {{ selectedLogs.length }} 项</span>
        <n-button
          type="success"
          size="small"
          @click="handleBatchProcess"
          :loading="batchLoading"
          :render-icon="() => h(Checkmark)"
        >
          批量标记为已处理
        </n-button>
        <n-button size="small" @click="clearSelection"> 取消选择 </n-button>
      </n-space>
    </n-card>

    <!-- 数据表格 -->
    <n-card :bordered="false" class="table-card">
      <n-spin :show="loading" description="加载中...">
        <n-data-table
          v-if="logs.length > 0"
          :data="logs"
          :columns="columns"
          :row-key="(row) => row.id"
          :pagination="paginationConfig"
          :checked-row-keys="checkedRowKeys"
          @update:checked-row-keys="handleSelectionChange"
        />

        <!-- 空状态 -->
        <n-empty
          v-if="!loading && logs.length === 0"
          description="暂无数据"
          size="huge"
        />
      </n-spin>
    </n-card>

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
import { ref, onMounted, computed, h } from "vue";
import { reviewApi } from "@/api/review";
import { useMessage, useDialog } from "naive-ui";
import { Checkmark, ArrowForward, OpenOutline } from "@vicons/ionicons5";
import { NButton, NTag } from "naive-ui";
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
  totalPages: 0,
});

const filters = ref({
  type: "push",
  status: "",
  author: "",
  project: "",
});

// 类型选项
const typeOptions = [
  { label: "Push 事件", value: "push" },
  { label: "Merge Request", value: "mr" },
  { label: "文件审查", value: "file" },
];

// 状态选项
const statusOptions = [
  { label: "未处理", value: "pending" },
  { label: "已处理", value: "processed" },
];

// 作者选项（动态生成）
const authorOptions = computed(() =>
  authors.value.map((author) => ({ label: author, value: author })),
);

// 项目选项（动态生成）
const projectOptions = computed(() =>
  projects.value.map((project) => ({ label: project, value: project })),
);

const paginationConfig = computed(() => ({
  page: pagination.value.page,
  pageSize: pagination.value.pageSize,
  pageSizes: [10, 20, 50, 100],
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
  const baseColumns = [
    { type: "selection" },
    {
      title: "项目",
      key: "project_name",
      width: 200,
      ellipsis: { tooltip: true },
    },
    {
      title: "作者/用户",
      key: "author_user",
      width: 120,
      render: (row) => row.author || row.user_id || "-",
    },
    {
      title: "分数",
      key: "score",
      width: 100,
      render: (row) => {
        const score = row.score?.toFixed(1) || "-";
        const scoreNum = parseFloat(score);
        let type = "default";
        if (!isNaN(scoreNum)) {
          if (scoreNum >= 80) type = "success";
          else if (scoreNum >= 60) type = "warning";
          else if (scoreNum < 60) type = "error";
        }
        return h(
          NTag,
          { type, size: "small", bordered: false },
          { default: () => score },
        );
      },
    },
    {
      title: "状态",
      key: "status",
      width: 100,
      render: (row) => {
        const isProcessed = row.status === "processed";
        return h(
          NTag,
          {
            type: isProcessed ? "success" : "warning",
            size: "small",
            bordered: false,
          },
          {
            default: () => (isProcessed ? "已处理" : "未处理"),
          },
        );
      },
    },
    {
      title: "操作",
      key: "actions",
      width: 100,
      fixed: "right",
      render: (row) => {
        return h(
          NButton,
          {
            size: "small",
            text: true,
            type: "primary",
            onClick: () => handleDetailAction(row),
          },
          { default: () => "查看详情" },
        );
      },
    },
  ];

  // 根据 type 添加不同列
  const branchIndex = 3;
  if (filters.value.type !== "file") {
    baseColumns.splice(branchIndex, 0, {
      title: filters.value.type === "push" ? "分支" : "源分支",
      key: filters.value.type === "push" ? "branch" : "source_branch",
      width: 180,
      ellipsis: { tooltip: true },
    });
  }

  // 时间列
  baseColumns.splice(branchIndex + (filters.value.type !== "file" ? 1 : 0), 0, {
    title: "时间",
    key: "time",
    width: 180,
    render: (row) => formatDate(row.updated_at || row.created_at),
  });

  // 链接列（仅 Push 和 MR）
  if (filters.value.type !== "file") {
    baseColumns.splice(-2, 0, {
      title: "链接",
      key: "url",
      width: 100,
      render: (row) => {
        if (row.url) {
          return h(
            NButton,
            {
              size: "small",
              text: true,
              type: "primary",
              onClick: () => openUrl(row.url),
            },
            { default: () => [h(OpenOutline, { size: 16 }), " 跳转"] },
          );
        }
        return h("span", { style: { color: "#909399" } }, "-");
      },
    });
  }

  return baseColumns;
});

const fetchLogs = async () => {
  loading.value = true;
  try {
    const params = {
      type: filters.value.type,
      page: pagination.value.page,
      page_size: pagination.value.pageSize,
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
      pagination.value.totalPages = data.total_pages || 0;
    }
  } catch (error) {
    console.error("获取日志失败:", error);
    message.error("获取日志失败");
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
  filters.value = {
    type: "push",
    status: "",
    author: "",
    project: "",
  };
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
  if (selectedLogs.value.length === 0) {
    message.warning("请先选择要处理的记录");
    return;
  }

  const pendingLogs = selectedLogs.value.filter(
    (log) => log.status !== "processed",
  );
  if (pendingLogs.length === 0) {
    message.warning("选中的记录已全部处理");
    return;
  }

  dialog.warning({
    title: "批量处理确认",
    content: `确定要将选中的 ${pendingLogs.length} 条记录标记为已处理吗？`,
    positiveText: "确定",
    negativeText: "取消",
    onPositiveClick: async () => {
      batchLoading.value = true;
      let successCount = 0;
      let failCount = 0;

      for (const log of pendingLogs) {
        try {
          await reviewApi.updateLogStatus(log.id, {
            type: filters.value.type,
            status: "processed",
            process_note: "批量处理",
          });
          successCount++;
        } catch (error) {
          console.error(`处理记录 ${log.id} 失败:`, error);
          failCount++;
        }
      }

      if (successCount > 0) {
        message.success(`成功标记 ${successCount} 条记录为已处理`);
      }
      if (failCount > 0) {
        message.error(`${failCount} 条记录处理失败`);
      }

      clearSelection();
      fetchLogs();
      batchLoading.value = false;
    },
  });
};

const formatDate = (timestamp) => {
  if (!timestamp) return "-";
  if (typeof timestamp === "string" && timestamp.includes("-")) {
    return timestamp;
  }
  const ts = typeof timestamp === "string" ? parseInt(timestamp) : timestamp;
  if (isNaN(ts)) return "-";
  return new Date(ts * 1000).toLocaleString("zh-CN");
};

const openUrl = (url) => {
  if (url) {
    window.open(url, "_blank");
  }
};

const handleDetailAction = (row) => {
  showDetail(row);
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
    console.error("获取详情失败:", error);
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
  padding: 20px;
}

.batch-action-card {
  margin-bottom: 16px;
}

.batch-info {
  font-weight: 500;
}
</style>
