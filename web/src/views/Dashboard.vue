<template>
  <div class="dashboard">
    <n-space vertical :size="24" fill style="width: 100%">
      <!-- 统计卡片 -->
      <n-grid :cols="1" :x-gap="16" :y-gap="16" responsive="screen" item-responsive>
        <n-grid-item span="1 s:6 m:6">
          <StatCard
            label="总项目数"
            :value="stats.totalProjects"
            type="primary"
          />
        </n-grid-item>
        <n-grid-item span="1 s:6 m:6">
          <StatCard
            label="总审查数"
            :value="stats.totalReviews"
            type="success"
          />
        </n-grid-item>
        <n-grid-item span="1 s:6 m:6">
          <StatCard
            label="平均分数"
            :value="formatScore(stats.averageScore)"
            type="warning"
          />
        </n-grid-item>
        <n-grid-item span="1 s:6 m:6">
          <StatCard
            label="开发者数"
            :value="stats.totalDevelopers"
            type="info"
          />
        </n-grid-item>
      </n-grid>

      <!-- 项目列表 -->
      <n-card class="project-list-card" :bordered="false">
        <template #header>
          <div class="card-header">
            <span>项目列表</span>
            <n-input
              v-model:value="searchText"
              placeholder="搜索项目..."
              clearable
              style="width: 200px"
              @update:value="handleSearch"
            >
              <template #prefix>
                <n-icon><Search /></n-icon>
              </template>
            </n-input>
          </div>
        </template>

        <n-spin :show="loading">
          <div v-if="!loading && projects.length > 0">
            <n-grid :cols="1" :x-gap="16" :y-gap="16" responsive="screen" item-responsive>
              <n-grid-item
                v-for="project in projects"
                :key="project.id"
                span="1 s:12 m:8"
              >
                <ProjectCard
                  :project="project"
                  @click="goToProject(project.id)"
                />
              </n-grid-item>
            </n-grid>

            <!-- 分页 -->
            <n-pagination
              v-if="pagination.total > 0"
              v-model:page="pagination.page"
              v-model:page-size="pagination.pageSize"
              :page-sizes="[12, 24, 48]"
              :item-count="pagination.total"
              show-size-picker
              style="display: flex; justify-content: center; margin-top: 16px"
              @update:page="handlePageChange"
              @update:page-size="handlePageSizeChange"
            />
          </div>

          <!-- 空状态 -->
          <n-empty
            v-if="!loading && projects.length === 0"
            description="暂无项目数据"
          >
            <template #icon>
              <div>
                <n-icon :size="80" :component="FolderOpen" :style="{ color: '#909399' }" />
              </div>
            </template>
          </n-empty>
        </n-spin>
      </n-card>
    </n-space>
  </div>
</template>

<script setup>
import { ref, onMounted, h } from "vue";
import { useRouter } from "vue-router";
import { useMessage } from "naive-ui";
import { Search, FolderOpen } from "@vicons/ionicons5";
import StatCard from "@/components/common/StatCard.vue";
import ProjectCard from "@/components/projects/ProjectCard.vue";
import { useProjectStore } from "@/stores/projects";
import { useReviewStore } from "@/stores/review";
import { reviewApi } from "@/api/review";

const router = useRouter();
const projectStore = useProjectStore();
const reviewStore = useReviewStore();
const message = useMessage();

const loading = ref(false);
const searchText = ref("");

// 统计数据
const stats = ref({
  totalProjects: 0,
  totalReviews: 0,
  averageScore: 0,
  totalDevelopers: 0,
});

// 项目列表
const projects = ref([]);
const pagination = ref({
  page: 1,
  pageSize: 12,
  total: 0,
});

const formatScore = (score) => {
  if (typeof score !== "number" || isNaN(score)) return "-";
  return score.toFixed(1);
};

// 加载统计数据
const loadStats = async () => {
  try {
    // 获取审查日志统计
    await reviewStore.fetchLogs({ type: "push" });

    stats.value = {
      totalProjects: projectStore.pagination.total || 0,
      totalReviews: reviewStore.total || 0,
      averageScore: reviewStore.averageScore || 0,
      totalDevelopers: 0, // 从 filter options 中获取
    };

    // 获取开发者数量
    const filterOptions = await reviewApi.getFilterOptions({ type: "push" });
    stats.value.totalDevelopers = filterOptions.authors?.length || 0;
  } catch (error) {
    console.error("Failed to load stats:", error);
  }
};

// 加载项目列表
const loadProjects = async () => {
  loading.value = true;
  try {
    await projectStore.fetchProjects({
      page: pagination.value.page,
      page_size: pagination.value.pageSize,
      search: searchText.value || undefined,
    });

    projects.value = projectStore.projects;
    pagination.value = projectStore.pagination;

    // 更新统计中的项目总数
    stats.value.totalProjects = projectStore.pagination.total;
  } catch (error) {
    message.error("加载项目列表失败：" + error.message);
  } finally {
    loading.value = false;
  }
};

// 搜索处理（防抖）
let searchTimer = null;
const handleSearch = () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    pagination.value.page = 1;
    loadProjects();
  }, 500);
};

// 分页处理
const handlePageChange = (page) => {
  pagination.value.page = page;
  loadProjects();
};

const handlePageSizeChange = (pageSize) => {
  pagination.value.pageSize = pageSize;
  pagination.value.page = 1;
  loadProjects();
};

// 跳转到项目详情
const goToProject = (projectId) => {
  router.push(`/project/${projectId}`);
};

// 初始化
onMounted(async () => {
  await Promise.all([loadStats(), loadProjects()]);
  message.success("数据加载成功");
});
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header span {
  font-size: 18px;
  font-weight: 600;
}

.project-list-card {
  min-height: 500px;
}

@media (max-width: 768px) {
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .card-header span {
    font-size: 16px;
  }
}
</style>
