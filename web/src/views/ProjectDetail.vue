<template>
  <div class="project-detail">
    <n-space
      vertical
      :size="24"
      fill
      style="width: 100%"
    >
      <!-- 操作按钮 -->
      <n-space>
        <n-button
          size="large"
          :render-icon="() => h(ArrowBack)"
          @click="$router.go(-1)"
        >
          返回
        </n-button>
        <n-button
          type="primary"
          size="large"
          :render-icon="() => h(DocumentText)"
          @click="$router.push({ name: 'FileReview', params: { id: project.id } })"
        >
          文件审查
        </n-button>
        <n-button
          type="success"
          size="large"
          :render-icon="() => h(Chatbubbles)"
          @click="$router.push({ name: 'ChatReview', params: { id: project.id } })"
        >
          对话审查
        </n-button>
        <n-button
          type="warning"
          size="large"
          :render-icon="() => h(Settings)"
          @click="$router.push({ name: 'ProjectConfig', params: { id: project.id } })"
        >
          项目配置
        </n-button>
      </n-space>

      <div v-if="loading">
        <n-spin size="large" />
      </div>

      <div v-else-if="project">
        <n-space
          vertical
          :size="24"
          fill
          style="width: 100%"
        >
          <!-- 项目基本信息 -->
          <n-card
            :bordered="false"
            :title="null"
          >
            <template #header>
              <h3>项目信息</h3>
            </template>
            <n-descriptions
              :column="2"
              bordered
              label-style="width: 120px; font-weight: 600;"
            >
              <n-descriptions-item label="项目名称">
                <strong>{{ project.name || '-' }}</strong>
              </n-descriptions-item>
              <n-descriptions-item label="命名空间">
                <n-tag type="info">
                  {{ project.namespace || '-' }}
                </n-tag>
              </n-descriptions-item>
              <n-descriptions-item label="项目地址">
                <n-a
                  v-if="project.url"
                  :href="project.url"
                  target="_blank"
                  :render-icon="() => h(Link)"
                >
                  {{ project.url }}
                </n-a>
                <span
                  v-else
                  style="color: #909399;"
                >-</span>
              </n-descriptions-item>
              <n-descriptions-item label="默认分支">
                <n-tag type="warning">
                  {{ project.default_branch || '-' }}
                </n-tag>
              </n-descriptions-item>
              <n-descriptions-item
                label="开发者"
                :span="2"
              >
                <n-space
                  v-if="project.developers && project.developers.length > 0"
                  wrap
                >
                  <n-tag
                    v-for="dev in project.developers"
                    :key="dev"
                    type="success"
                  >
                    {{ dev }}
                  </n-tag>
                </n-space>
                <span
                  v-else
                  style="color: #909399;"
                >暂无开发者数据</span>
              </n-descriptions-item>
              <n-descriptions-item
                label="项目描述"
                :span="2"
              >
                <span>{{ project.description || '暂无描述' }}</span>
              </n-descriptions-item>
            </n-descriptions>
          </n-card>

          <!-- 项目统计 -->
          <n-card
            :bordered="false"
            :title="null"
          >
            <template #header>
              <h3>统计数据</h3>
            </template>
            <n-grid
              :cols="4"
              :x-gap="16"
            >
              <n-gi>
                <n-statistic
                  label="审查次数"
                  :value="stats.review_count || 0"
                >
                  <template #suffix>
                    <span style="font-size: 14px; color: #909399;">次</span>
                  </template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic
                  label="平均分数"
                  :value="formatScore(stats.average_score)"
                  :precision="1"
                >
                  <template #suffix>
                    <span style="font-size: 14px; color: #909399;">分</span>
                  </template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic
                  label="总代码行数"
                  :value="stats.total_lines || 0"
                >
                  <template #suffix>
                    <span style="font-size: 14px; color: #909399;">行</span>
                  </template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic
                  label="参与者数"
                  :value="stats.author_count || 0"
                >
                  <template #suffix>
                    <span style="font-size: 14px; color: #909399;">人</span>
                  </template>
                </n-statistic>
              </n-gi>
            </n-grid>
          </n-card>

          <!-- 详细统计 -->
          <n-card
            :bordered="false"
            :title="null"
          >
            <template #header>
              <h3>详细统计</h3>
            </template>
            <n-space
              vertical
              :size="16"
              fill
              style="width: 100%"
            >
              <n-grid
                :cols="3"
                :x-gap="16"
              >
                <n-gi>
                  <n-statistic
                    label="MR 审查"
                    :value="stats.mr_review_count || 0"
                  />
                </n-gi>
                <n-gi>
                  <n-statistic
                    label="Push 审查"
                    :value="stats.push_review_count || 0"
                  />
                </n-gi>
                <n-gi>
                  <n-statistic
                    label="代码增加"
                    :value="stats.total_additions || 0"
                  >
                    <template #prefix>
                      <span style="color: #67c23a;">+</span>
                    </template>
                  </n-statistic>
                </n-gi>
              </n-grid>
              <n-grid
                :cols="1"
                :x-gap="16"
              >
                <n-gi>
                  <n-statistic
                    label="代码删除"
                    :value="stats.total_deletions || 0"
                  >
                    <template #prefix>
                      <span style="color: #f56c6c;">-</span>
                    </template>
                  </n-statistic>
                </n-gi>
              </n-grid>
            </n-space>
          </n-card>

          <!-- 最近审查记录 -->
          <n-card
            :bordered="false"
            :title="null"
          >
            <template #header>
              <div class="card-header">
                <span>最近审查记录</span>
                <n-select
                  v-model:value="reviewType"
                  style="width: 150px"
                  :options="[
                    { label: 'Push 事件', value: 'push' },
                    { label: 'Merge Request', value: 'mr' }
                  ]"
                  @update:value="loadReviews"
                />
              </div>
            </template>

            <n-data-table
              :columns="reviewColumns"
              :data="reviews"
              :loading="reviewsLoading"
              :striped="true"
              :bordered="false"
            />

            <n-pagination
              v-if="reviewPagination.itemCount > 0"
              v-model:page="reviewPagination.page"
              :page-count="Math.ceil(reviewPagination.itemCount / reviewPagination.pageSize)"
              :page-size="reviewPagination.pageSize"
              show-size-picker
              :page-sizes="[10, 20, 50]"
              style="margin-top: 16px; display: flex; justify-content: center"
              @update:page="handlePageChange"
              @update:page-size="handleSizeChange"
            />
          </n-card>
        </n-space>
      </div>

      <!-- 加载状态 - 空状态 -->
      <n-empty
        v-else-if="!loading"
        description="项目不存在"
      >
        <template #icon>
          <div>
            <n-icon :component="Warning" />
          </div>
        </template>
      </n-empty>
    </n-space>
  </div>
</template>

<script setup>
import { ref, onMounted, h, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useMessage } from 'naive-ui'
import { useProjectStore } from '@/stores/projects'
import { projectApi } from '@/api/projects'
import { NTag } from 'naive-ui'
import {
  ArrowBack,
  DocumentText,
  Chatbubbles,
  Settings,
  Link,
  Warning
} from '@vicons/ionicons5'

const route = useRoute()
const message = useMessage()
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

// 审查记录表格列
const reviewColumns = computed(() => [
  {
    title: '作者',
    key: 'author',
    width: 120
  },
  {
    title: reviewType.value === 'mr' ? '源分支' : '分支',
    key: reviewType.value === 'mr' ? 'source_branch' : 'branch',
    width: 180,
    ellipsis: {
      tooltip: true
    }
  },
  {
    title: '更新时间',
    key: 'updated_at',
    width: 180,
    render: (row) => {
      return formatTime(row.updated_at)
    }
  },
  {
    title: '分数',
    key: 'score',
    width: 100,
    render: (row) => {
      return h(NTag, {
        type: getScoreType(row.score),
        size: 'small'
      }, {
        default: () => row.score?.toFixed(1) || '-'
      })
    }
  }
])

const formatScore = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 0
  return score
}

const getScoreType = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 'default'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'error'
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
    message.error('加载项目详情失败:' + error.message)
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
    message.error('加载审查记录失败')
  } finally {
    reviewsLoading.value = false
  }
}

const handlePageChange = (page) => {
  reviewPagination.value.page = page
  loadReviews()
}

const handleSizeChange = (pageSize) => {
  reviewPagination.value.pageSize = pageSize
  reviewPagination.value.page = 1
  loadReviews()
}

onMounted(() => {
  loadProjectDetail()
})
</script>

<style scoped>
.project-detail {
  padding: 16px;
  overflow-y: auto;
  height: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}
</style>
