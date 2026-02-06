<template>
  <div class="dashboard">
    <n-space vertical :size="16" fill class="dashboard-space">
      <div class="stats-row">
        <div class="stat-card orange">
          <div class="stat-icon">
            <n-icon :size="28"><Folder /></n-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.totalProjects }}</div>
            <div class="stat-label">项目</div>
          </div>
        </div>
        <div class="stat-card blue">
          <div class="stat-icon">
            <n-icon :size="28"><GitCommit /></n-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.totalReviews }}</div>
            <div class="stat-label">审查</div>
          </div>
        </div>
        <div class="stat-card green">
          <div class="stat-icon">
            <n-icon :size="28"><Star /></n-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ formatScore(stats.averageScore) }}</div>
            <div class="stat-label">平均分</div>
          </div>
        </div>
        <div class="stat-card purple">
          <div class="stat-icon">
            <n-icon :size="28"><People /></n-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.totalDevelopers }}</div>
            <div class="stat-label">开发者</div>
          </div>
        </div>
      </div>

      <n-card :bordered="false" size="small" class="projects-card">
        <template #header>
          <div class="card-header">
            <span>项目列表</span>
            <n-input
              v-model:value="searchText"
              placeholder="搜索..."
              clearable
              style="width: 180px"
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
            <n-grid :cols="3" :x-gap="16" :y-gap="16" responsive="screen">
              <n-grid-item v-for="project in projects" :key="project.id">
                <ProjectCard
                  :project="project"
                  @click="goToProject(project.id)"
                />
              </n-grid-item>
            </n-grid>

            <div class="pagination-wrapper">
              <n-pagination
                v-model:page="pagination.page"
                v-model:page-size="pagination.pageSize"
                :item-count="pagination.total"
                @update:page="handlePageChange"
                @update:page-size="handlePageSizeChange"
              />
            </div>
          </div>

          <n-empty
            v-if="!loading && projects.length === 0"
            description="暂无项目"
          />
        </n-spin>
      </n-card>
    </n-space>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useMessage } from "naive-ui";
import { Search, Folder, GitCommit, Star, People } from "@vicons/ionicons5";
import ProjectCard from "@/components/projects/ProjectCard.vue";
import { useProjectStore } from "@/stores/projects";
import { reviewApi } from "@/api/review";

const router = useRouter();
const projectStore = useProjectStore();
const message = useMessage();

const loading = ref(false);
const searchText = ref("");

const stats = ref({
  totalProjects: 0,
  totalReviews: 0,
  averageScore: 0,
  totalDevelopers: 0,
});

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

const loadStats = async () => {
  try {
    // 使用统计 API 获取概览数据（包含 MR 和 Push 的总数）
    const response = await reviewApi.getStatistics({
      dimension: "overview",
      days: 30,
    });

    if (response?.data) {
      stats.value.totalReviews = response.data.total_reviews || 0;
      stats.value.averageScore = response.data.avg_score || 0;
      stats.value.totalDevelopers = response.data.active_authors || 0;
    }
  } catch (error) {
    console.error("Failed to load stats:", error);
  }
};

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
    stats.value.totalProjects = projectStore.pagination.total;
  } catch (error) {
    message.error("加载失败");
  } finally {
    loading.value = false;
  }
};

let searchTimer = null;
const handleSearch = () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    pagination.value.page = 1;
    loadProjects();
  }, 300);
};

const handlePageChange = (page) => {
  pagination.value.page = page;
  loadProjects();
};

const handlePageSizeChange = (pageSize) => {
  pagination.value.pageSize = pageSize;
  pagination.value.page = 1;
  loadProjects();
};

const goToProject = (projectId) => {
  router.push(`/project/${projectId}`);
};

onMounted(async () => {
  await Promise.all([loadStats(), loadProjects()]);
  message.success("加载成功");
});
</script>

<style scoped>
.dashboard {
  padding: 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.dashboard :deep(.n-space) {
  width: 100% !important;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.dashboard :deep(.n-space-item) {
  width: 100% !important;
}

.dashboard :deep(.n-space-item:first-child) {
  flex-shrink: 0;
}

.dashboard :deep(.n-space-item:last-child) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.projects-card {
  height: 100%;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.projects-card :deep(.n-card__content) {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.stats-row {
  margin-bottom: 0;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border-radius: 10px;
  background: white;
}

.stat-icon {
  width: 42px;
  height: 42px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
}

.stat-card.orange {
  background: linear-gradient(135deg, #fff7ed 0%, #ffedd5 100%);
}
.stat-card.orange .stat-icon {
  background: #f97316;
  color: white;
}

.stat-card.blue {
  background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%);
}
.stat-card.blue .stat-icon {
  background: #3b82f6;
  color: white;
}

.stat-card.green {
  background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
}
.stat-card.green .stat-icon {
  background: #22c55e;
  color: white;
}

.stat-card.purple {
  background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%);
}
.stat-card.purple .stat-icon {
  background: #8b5cf6;
  color: white;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #1f2937;
  line-height: 1.2;
}

.stat-label {
  font-size: 12px;
  color: #6b7280;
  margin-top: 2px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header span {
  font-size: 15px;
  font-weight: 600;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 12px;
  padding-bottom: 12px;
}

@media (max-width: 1024px) {
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .stats-row {
    grid-template-columns: 1fr;
  }

  .stat-card {
    padding: 12px;
  }
}

.dashboard :deep(.n-card) {
  width: 100%;
}
</style>
