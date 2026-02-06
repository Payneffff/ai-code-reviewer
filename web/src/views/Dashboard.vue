<template>
  <div class="dashboard">
    <el-space direction="vertical" :size="24" fill style="width: 100%">
      <!-- 统计卡片 -->
      <el-row :gutter="16">
        <el-col :xs="12" :sm="12" :md="6">
          <StatCard
            label="总项目数"
            :value="stats.totalProjects"
            type="primary"
            :icon="IconEpFolderOpened"
          />
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <StatCard
            label="总审查数"
            :value="stats.totalReviews"
            type="success"
            :icon="IconEpDocumentChecked"
          />
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <StatCard
            label="平均分数"
            :value="formatScore(stats.averageScore)"
            type="warning"
            :icon="IconEpStar"
          />
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <StatCard
            label="开发者数"
            :value="stats.totalDevelopers"
            type="info"
            :icon="IconEpUser"
          />
        </el-col>
      </el-row>

      <!-- 项目列表 -->
      <el-card class="project-list-card">
        <template #header>
          <div class="card-header">
            <span>项目列表</span>
            <el-input
              v-model="searchText"
              placeholder="搜索项目..."
              clearable
              style="width: 200px"
              @input="handleSearch"
            >
              <template #prefix>
                <el-icon><IconEpSearch /></el-icon>
              </template>
            </el-input>
          </div>
        </template>

        <div v-loading="loading">
          <div v-if="!loading && projects.length > 0">
            <el-row :gutter="16" :xs="24" :sm="12" :md="8">
              <el-col
                v-for="project in projects"
                :key="project.id"
                :xs="24"
                :sm="12"
                :md="8"
                style="margin-bottom: 16px"
              >
                <ProjectCard
                  :project="project"
                  @click="goToProject(project.id)"
                />
              </el-col>
            </el-row>

            <!-- 分页 -->
            <el-pagination
              v-if="pagination.total > 0"
              v-model:current-page="pagination.page"
              v-model:page-size="pagination.pageSize"
              :page-sizes="[12, 24, 48]"
              :total="pagination.total"
              layout="total, sizes, prev, pager, next, jumper"
              @current-change="handlePageChange"
              @size-change="handlePageSizeChange"
              style="display: flex; justify-content: center; margin-top: 16px"
            />
          </div>

          <!-- 空状态 -->
          <el-empty
            v-if="!loading && projects.length === 0"
            description="暂无项目数据"
            :image-size="80"
          >
            <template #image>
              <el-icon :size="80" color="#909399"><IconEpFolderOpened /></el-icon>
            </template>
          </el-empty>
        </div>
      </el-card>
    </el-space>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import StatCard from "@/components/common/StatCard.vue";
import ProjectCard from "@/components/projects/ProjectCard.vue";
import { useProjectStore } from "@/stores/projects";
import { useReviewStore } from "@/stores/review";
import { reviewApi } from "@/api/review";

// 图标导入
import IconEpFolderOpened from "~icons/ep/folder-opened";
import IconEpDocumentChecked from "~icons/ep/document-checked";
import IconEpStar from "~icons/ep/star";
import IconEpUser from "~icons/ep/user";

const router = useRouter();
const projectStore = useProjectStore();
const reviewStore = useReviewStore();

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
    ElMessage.error("加载项目列表失败：" + error.message);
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
  ElMessage.success("数据加载成功");
});
</script>

<style scoped>
.dashboard {
  padding: 0;
}

/* 卡片头部 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header span {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

/* 项目列表卡片 */
.project-list-card {
  min-height: 500px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color-light);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

:deep(.project-list-card .el-card__header) {
  padding: var(--spacing-lg) var(--spacing-lg);
  border-bottom: 1px solid var(--border-color-light);
  background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
}

:deep(.project-list-card .el-card__body) {
  padding: var(--spacing-lg);
}

/* 搜索输入框 */
:deep(.el-input__wrapper) {
  border-radius: var(--radius-md);
  transition: all 0.3s ease;
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--primary-color) inset;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--primary-color) inset;
}

/* 项目卡片布局 */
:deep(.el-col) {
  margin-bottom: var(--spacing-md);
}

/* 空状态优化 */
:deep(.el-empty) {
  padding: var(--spacing-xxl) 0;
}

:deep(.el-empty__description p) {
  color: var(--text-secondary);
  font-size: 14px;
}

/* 分页器优化 */
:deep(.el-pagination) {
  padding: var(--spacing-md) 0;
  display: flex;
  justify-content: center;
  align-items: center;
}

:deep(.el-pagination button) {
  border-radius: var(--radius-sm);
}

:deep(.el-pagination .el-pager li) {
  border-radius: var(--radius-sm);
  margin: 0 2px;
}

:deep(.el-pagination .el-pager li.is-active) {
  background: linear-gradient(135deg, var(--primary-color) 0%, #66b1ff 100%);
  color: white;
}

/* 加载动画优化 */
:deep(.el-loading-mask) {
  border-radius: var(--radius-lg);
  background-color: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(2px);
}

/* 响应式 */
@media (max-width: 768px) {
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--spacing-sm);
  }

  .card-header span {
    font-size: 16px;
  }

  :deep(.el-input) {
    width: 100% !important;
  }
}
</style>
