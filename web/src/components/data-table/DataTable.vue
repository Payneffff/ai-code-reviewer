<template>
  <div class="data-table-container">
    <n-data-table
      :data="reviewStore.logs"
      :loading="reviewStore.loading"
      :row-key="(row) => row.id || row.project_name + row.author + row.updated_at"
      :columns="columns"
      :striped="true"
      size="small"
      :pagination="pagination"
    />
  </div>
</template>

<script setup>
import { computed, h, ref } from "vue";
import { useFilterStore } from "@/stores/filter";
import { useReviewStore } from "@/stores/review";
import { NButton, NTag } from "naive-ui";
import { IconOpen } from "@vicons/ionicons5";

const filterStore = useFilterStore();
const reviewStore = useReviewStore();

const currentPage = ref(1);
const pageSize = ref(20);

const formatTime = (timestamp) => {
  if (!timestamp) return "-";
  const date = new Date(timestamp * 1000);
  return date.toLocaleString("zh-CN");
};

const openUrl = (url) => {
  window.open(url, "_blank");
};

const pagination = computed(() => ({
  page: currentPage.value,
  pageSize: pageSize.value,
  pageSizes: [10, 20, 50, 100],
  showSizePicker: true,
  itemCount: reviewStore.total,
  onChange: (page) => {
    currentPage.value = page;
    reviewStore.fetchLogs({
      page,
      page_size: pageSize.value,
    });
  },
  onUpdatePageSize: (size) => {
    pageSize.value = size;
    currentPage.value = 1;
    reviewStore.fetchLogs({
      page: 1,
      page_size: size,
    });
  },
}));

const columns = computed(() => {
  const baseColumns = [
    {
      title: "项目名",
      key: "project_name",
      width: 200,
      ellipsis: {
        tooltip: true,
      },
    },
    {
      title: "作者",
      key: "author",
      width: 120,
      ellipsis: {
        tooltip: true,
      },
    },
    {
      title: filterStore.reviewType === "push" ? "分支" : "源分支",
      key: filterStore.reviewType === "push" ? "branch" : "source_branch",
      width: 180,
      ellipsis: {
        tooltip: true,
      },
    },
    {
      title: "更新时间",
      key: "updated_at",
      width: 180,
      render: (row) => formatTime(row.updated_at),
    },
    {
      title: "提交信息",
      key: "commit_messages",
      width: 300,
      ellipsis: {
        tooltip: true,
      },
    },
    {
      title: "代码变更",
      key: "changes",
      width: 120,
      render: (row) => {
        if (row.additions || row.deletions) {
          return h("span", null, [
            h("span", { style: { color: "#13c2c2" } }, `+${row.additions || 0}`),
            h("span", { style: { color: "#f5222d" } }, ` / -${row.deletions || 0}`),
          ]);
        }
        return "-";
      },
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
        return h(NTag, { type, size: "small", bordered: false }, { default: () => score });
      },
    },
  ];

  // MR 类型显示目标分支和链接
  if (filterStore.reviewType === "mr") {
    baseColumns.splice(3, 0, {
      title: "目标分支",
      key: "target_branch",
      width: 180,
      ellipsis: {
        tooltip: true,
      },
    });

    baseColumns.push({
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
            {
              icon: () => h(IconOpen),
              default: () => "查看",
            }
          );
        }
        return "-";
      },
    });
  }

  return baseColumns;
});
</script>

<style scoped>
.data-table-container {
  padding: 1rem;
  background: white;
  border-radius: 8px;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
}
</style>
