<template>
  <div class="project-detail">
    <el-space direction="vertical" :size="24" fill style="width: 100%">
      <!-- 操作按钮 -->
      <el-space>
        <el-button @click="$router.go(-1)" :icon="ArrowLeft" circle size="large">
          返回
        </el-button>
        <el-button
          type="primary"
          @click="$router.push({ name: 'FileReview', params: { id: project.id } })"
          :icon="Document"
          size="large"
        >
          文件审查
        </el-button>
        <el-button
          type="success"
          @click="$router.push({ name: 'ChatReview', params: { id: project.id } })"
          :icon="ChatDotRound"
          size="large"
        >
          对话审查
        </el-button>
        <el-button
          type="warning"
          @click="$router.push({ name: 'ProjectConfig', params: { id: project.id } })"
          :icon="Setting"
          size="large"
        >
          项目配置
        </el-button>
      </el-space>

      <div v-loading="loading">
        <div v-if="project">
          <el-space direction="vertical" :size="24" fill style="width: 100%">
            <!-- 项目基本信息 -->
            <el-card title="项目信息">
              <el-descriptions :column="2" border label-style="width: 120px; font-weight: 600;">
                <el-descriptions-item label="项目名称">
                  <strong>{{ project.name || '-' }}</strong>
                </el-descriptions-item>
                <el-descriptions-item label="命名空间">
                  <el-tag type="info">{{ project.namespace || '-' }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="项目地址">
                  <el-link v-if="project.url" :href="project.url" target="_blank" type="primary">
                    {{ project.url }}
                    <el-icon class="el-icon--right"><IconEpLink /></el-icon>
                  </el-link>
                  <span v-else style="color: #909399;">-</span>
                </el-descriptions-item>
                <el-descriptions-item label="默认分支">
                  <el-tag type="warning">{{ project.default_branch || '-' }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="开发者" :span="2">
                  <el-space v-if="project.developers && project.developers.length > 0" wrap>
                    <el-tag v-for="dev in project.developers" :key="dev" type="success">
                      {{ dev }}
                    </el-tag>
                  </el-space>
                  <span v-else style="color: #909399;">暂无开发者数据</span>
                </el-descriptions-item>
                <el-descriptions-item label="项目描述" :span="2">
                  <span>{{ project.description || '暂无描述' }}</span>
                </el-descriptions-item>
              </el-descriptions>
            </el-card>

            <!-- 项目统计 -->
            <el-card title="统计数据">
              <el-row :gutter="16">
                <el-col :xs="12" :sm="12" :md="6">
                  <el-statistic title="审查次数" :value="stats.review_count || 0">
                    <template #suffix>
                      <span style="font-size: 14px; color: #909399;">次</span>
                    </template>
                  </el-statistic>
                </el-col>
                <el-col :xs="12" :sm="12" :md="6">
                  <el-statistic title="平均分数" :value="formatScore(stats.average_score)" :precision="1">
                    <template #suffix>
                      <span style="font-size: 14px; color: #909399;">分</span>
                    </template>
                  </el-statistic>
                </el-col>
                <el-col :xs="12" :sm="12" :md="6">
                  <el-statistic title="总代码行数" :value="stats.total_lines || 0">
                    <template #suffix>
                      <span style="font-size: 14px; color: #909399;">行</span>
                    </template>
                  </el-statistic>
                </el-col>
                <el-col :xs="12" :sm="12" :md="6">
                  <el-statistic title="参与者数" :value="stats.author_count || 0">
                    <template #suffix>
                      <span style="font-size: 14px; color: #909399;">人</span>
                    </template>
                  </el-statistic>
                </el-col>
              </el-row>
            </el-card>

            <!-- 详细统计 -->
            <el-card title="详细统计">
              <el-space direction="vertical" :size="16" fill style="width: 100%">
                <el-row :gutter="16">
                  <el-col :xs="24" :sm="8" :md="8">
                    <el-statistic title="MR 审查" :value="stats.mr_review_count || 0" />
                  </el-col>
                  <el-col :xs="24" :sm="8" :md="8">
                    <el-statistic title="Push 审查" :value="stats.push_review_count || 0" />
                  </el-col>
                  <el-col :xs="24" :sm="8" :md="8">
                    <el-statistic title="代码增加" :value="stats.total_additions || 0">
                      <template #prefix>
                        <span style="color: #67c23a;">+</span>
                      </template>
                    </el-statistic>
                  </el-col>
                </el-row>
                <el-row :gutter="16">
                  <el-col :xs="24" :sm="8" :md="8">
                    <el-statistic title="代码删除" :value="stats.total_deletions || 0">
                      <template #prefix>
                        <span style="color: #f56c6c;">-</span>
                      </template>
                    </el-statistic>
                  </el-col>
                </el-row>
              </el-space>
            </el-card>

            <!-- 最近审查记录 -->
            <el-card title="最近审查记录">
              <template #header>
                <div class="card-header">
                  <span>最近审查记录</span>
                  <el-select
                    v-model="reviewType"
                    style="width: 150px"
                    @change="loadReviews"
                  >
                    <el-option label="Push 事件" value="push" />
                    <el-option label="Merge Request" value="mr" />
                  </el-select>
                </div>
              </template>

              <el-table
                :data="reviews"
                v-loading="reviewsLoading"
                stripe
                style="width: 100%"
              >
                <el-table-column prop="author" label="作者" width="120" />
                <el-table-column
                  :prop="reviewType === 'mr' ? 'source_branch' : 'branch'"
                  :label="reviewType === 'mr' ? '源分支' : '分支'"
                  width="180"
                  show-overflow-tooltip
                />
                <el-table-column label="更新时间" width="180">
                  <template #default="{ row }">
                    {{ formatTime(row.updated_at) }}
                  </template>
                </el-table-column>
                <el-table-column label="分数" width="100">
                  <template #default="{ row }">
                    <el-tag :type="getScoreType(row.score)" size="small">
                      {{ row.score?.toFixed(1) || '-' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>

              <el-pagination
                v-if="reviewPagination.itemCount > 0"
                v-model:current-page="reviewPagination.page"
                v-model:page-size="reviewPagination.pageSize"
                :page-sizes="[10, 20, 50]"
                :total="reviewPagination.itemCount"
                layout="total, sizes, prev, pager, next, jumper"
                @current-change="handlePageChange"
                @size-change="handleSizeChange"
                style="margin-top: 16px; display: flex; justify-content: center"
              />
            </el-card>
          </el-space>
        </div>

        <!-- 加载状态 - 空状态 -->
        <el-empty v-else-if="!loading" description="项目不存在" :image-size="80">
          <template #image>
            <el-icon :size="80" color="#909399"><IconEpWarning /></el-icon>
          </template>
        </el-empty>
      </div>
    </el-space>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useProjectStore } from '@/stores/projects'
import { projectApi } from '@/api/projects'

const route = useRoute()
const projectStore = useProjectStore()

const loading = ref(true)
const project = ref(null)
const stats = ref({})
const reviews = ref([])
const reviewsLoading = ref(false)
const reviewType = ref('push')

const reviewPagination = ref({
  page: 1,
  pageSize: 10,
  itemCount: 0
})

const formatScore = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 0
  return score
}

const getScoreType = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 'info'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

const formatTime = (timestamp) => {
  if (!timestamp) return '-'
  const date = new Date(timestamp * 1000)
  return date.toLocaleString('zh-CN')
}

// 加载项目详情
const loadProjectDetail = async () => {
  loading.value = true
  try {
    const projectId = parseInt(route.params.id)
    await projectStore.fetchProjectComplete(projectId)

    project.value = projectStore.currentProject
    stats.value = projectStore.stats || {}

    // 加载审查记录
    await loadReviews()
  } catch (error) {
    ElMessage.error('加载项目详情失败：' + error.message)
  } finally {
    loading.value = false
  }
}

// 加载审查记录
const loadReviews = async () => {
  reviewsLoading.value = true
  try {
    const projectId = parseInt(route.params.id)
    const result = await projectApi.getReviews(projectId, {
      type: reviewType.value,
      page: reviewPagination.value.page,
      page_size: reviewPagination.value.pageSize
    })

    reviews.value = result.data || []
    reviewPagination.value.itemCount = result.total || 0
  } catch (error) {
    console.error('Failed to load reviews:', error)
    ElMessage.error('加载审查记录失败')
  } finally {
    reviewsLoading.value = false
  }
}

const handlePageChange = (page) => {
  reviewPagination.value.page = page
  loadReviews()
}

const handleSizeChange = (size) => {
  reviewPagination.value.pageSize = size
  reviewPagination.value.page = 1
  loadReviews()
}

onMounted(() => {
  loadProjectDetail()
})
</script>

<style scoped>
.project-detail {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

:deep(.el-statistic__head) {
  font-size: 14px;
  color: #909399;
}

:deep(.el-statistic__number) {
  font-size: 28px;
  font-weight: 600;
}

:deep(.el-descriptions__label) {
  font-weight: 600 !important;
}
</style>
