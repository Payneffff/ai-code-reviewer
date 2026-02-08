<template>
  <div class="file-review-history">
    <n-page-header
      title="返回"
      @back="goBack"
    >
      <template #title>
        <div class="flex items-center">
          <span class="text-large font-600">文件审查历史 - {{ project?.name }}</span>
        </div>
      </template>
    </n-page-header>

    <n-divider />

    <n-card
      :bordered="false"
      size="small"
    >
      <n-spin :show="loading">
        <n-timeline v-if="reviewHistory.length > 0">
          <n-timeline-item
            v-for="(item, index) in reviewHistory"
            :key="item.id || index"
            :time="formatDate(item.created_at)"
          >
            <n-card size="small">
              <div class="history-item">
                <div class="history-header">
                  <n-space>
                    <n-tag
                      size="small"
                      type="info"
                    >
                      用户：{{ item.user_id }}
                    </n-tag>
                    <n-tag size="small">
                      分支：{{ item.branch }}
                    </n-tag>
                    <n-tag
                      :type="getScoreType(item.score)"
                      size="small"
                    >
                      {{ item.score?.toFixed(1) || "-" }}分
                    </n-tag>
                    <n-tag
                      :type="item.status === 'processed' ? 'success' : 'warning'"
                      size="small"
                    >
                      {{ item.status === 'processed' ? '已处理' : '未处理' }}
                    </n-tag>
                  </n-space>
                </div>
                <div class="history-files">
                  <n-tag
                    v-for="file in (item.file_paths || []).slice(0, 5)"
                    :key="file"
                    size="small"
                    style="margin: 2px"
                  >
                    {{ file }}
                  </n-tag>
                  <n-tag
                    v-if="(item.file_paths || []).length > 5"
                    size="small"
                    type="info"
                  >
                    +{{ (item.file_paths || []).length - 5 }} 更多
                  </n-tag>
                </div>
                <div class="history-actions">
                  <n-button
                    size="small"
                    type="primary"
                    @click="goToDetail(item.id)"
                  >
                    查看详情
                  </n-button>
                </div>
              </div>
            </n-card>
          </n-timeline-item>
        </n-timeline>
        <n-empty
          v-else
          description="暂无历史记录"
        />
      </n-spin>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/projects'
import { fileReviewApi } from '@/api/fileReview'
import { useMessage } from 'naive-ui'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const message = useMessage()

const project = ref(null)
const loading = ref(false)
const reviewHistory = ref([])

const formatDate = (ts) => {
  if (!ts) return '-'
  return new Date(ts * 1000).toLocaleString('zh-CN')
}

const getScoreType = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 'default'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'error'
}

const loadHistory = async () => {
  loading.value = true
  reviewHistory.value = []
  try {
    const pid = parseInt(route.params.id)
    const resp = await fileReviewApi.getFileReviewLogs(pid, { limit: 100 })
    reviewHistory.value = resp.data || []
  } catch (error) {
    message.error('加载历史失败')
  } finally {
    loading.value = false
  }
}

const goToDetail = (logId) => {
  router.push({
    name: 'ReviewDetail',
    params: { id: logId },
    query: { type: 'file' }
  })
}

const goBack = () => {
  router.push({
    name: 'FileReview',
    params: { id: route.params.id }
  })
}

onMounted(async () => {
  const pid = parseInt(route.params.id)
  await projectStore.fetchProjectComplete(pid)
  project.value = projectStore.currentProject
  await loadHistory()
})
</script>

<style scoped>
.file-review-history {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.file-review-history :deep(.n-page-header) {
  padding: 12px 24px;
  flex-shrink: 0;
}

.file-review-history :deep(.n-divider) {
  margin: 0;
  flex-shrink: 0;
}

.file-review-history > div:not([class*="n-"]) {
  padding: 16px 24px;
}

.history-item {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.history-header {
  display: flex;
  align-items: center;
}

.history-files {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.history-actions {
  display: flex;
  gap: 8px;
  padding-top: 4px;
}

.flex {
  display: flex;
}

.items-center {
  align-items: center;
}

.text-large {
  font-size: 16px;
}

.font-600 {
  font-weight: 600;
}
</style>
