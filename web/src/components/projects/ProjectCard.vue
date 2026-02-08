<template>
  <n-card
    class="project-card"
    hoverable
    @click="$emit('click')"
  >
    <template #header>
      <n-space
        align="center"
        :size="12"
      >
        <n-avatar
          :src="project.avatar_url"
          :size="48"
          class="project-avatar"
          round
        >
          <n-icon :size="24">
            <FolderOpen />
          </n-icon>
        </n-avatar>
        <div class="project-header">
          <div class="project-name">
            <n-tooltip placement="top">
              <template #trigger>
                <span>{{ project.name || "未命名项目" }}</span>
              </template>
              {{ project.name || "未命名项目" }}
            </n-tooltip>
          </div>
          <div class="project-namespace">
            {{ project.namespace || "无命名空间" }}
          </div>
        </div>
      </n-space>
    </template>

    <n-space
      vertical
      :size="12"
      style="width: 100%"
    >
      <div class="project-description">
        {{ project.description || "暂无描述" }}
      </div>

      <n-space
        wrap
        :size="8"
      >
        <n-tag
          size="small"
          type="info"
          :bordered="false"
        >
          <template #icon>
            <n-icon><DocumentText /></n-icon>
          </template>
          审查: {{ project.review_count || 0 }}
        </n-tag>
        <n-tag
          size="small"
          :type="getScoreType(project.average_score)"
          :bordered="false"
        >
          <template #icon>
            <n-icon><Star /></n-icon>
          </template>
          {{ formatScore(project.average_score) }}
        </n-tag>
        <n-tag
          size="small"
          type="success"
          :bordered="false"
        >
          <template #icon>
            <n-icon><Person /></n-icon>
          </template>
          {{ project.developer_count || project.developers?.length || 0 }}
        </n-tag>
      </n-space>

      <n-space
        v-if="project.developers && project.developers.length > 0"
        wrap
        :size="6"
      >
        <n-tag
          v-for="dev in project.developers.slice(0, 3)"
          :key="dev"
          size="small"
          type="success"
          :bordered="false"
        >
          {{ dev }}
        </n-tag>
        <n-tag
          v-if="project.developers.length > 3"
          size="small"
          type="info"
          :bordered="false"
        >
          +{{ project.developers.length - 3 }}
        </n-tag>
      </n-space>

      <div
        v-if="project.updated_at"
        class="project-footer"
      >
        <n-icon
          :size="13"
          color="#909399"
        >
          <Time />
        </n-icon>
        <span style="font-size: 12px; color: #909399; margin-left: 4px">
          更新于 {{ formatTime(project.updated_at) }}
        </span>
      </div>
    </n-space>
  </n-card>
</template>

<script setup>
import {
  FolderOpen,
  DocumentText,
  Star,
  Person,
  Time
} from '@vicons/ionicons5'

const props = defineProps({
  project: {
    type: Object,
    required: true
  }
})

defineEmits(['click'])

const formatScore = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return '-'
  return score.toFixed(1)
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
  const now = new Date()
  const diff = Math.floor((now - date) / 1000)

  if (diff < 60) return '刚刚'
  if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`
  if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`
  if (diff < 2592000) return `${Math.floor(diff / 86400)}天前`

  return date.toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.project-card {
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  height: 100%;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}

.project-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.project-avatar {
  background: linear-gradient(135deg, #009688 0%, #33a99e 100%);
  color: white;
  font-weight: 600;
  flex-shrink: 0;
}

.project-header {
  flex: 1;
  min-width: 0;
}

.project-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-namespace {
  font-size: 12px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-description {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  min-height: 42px;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.project-footer {
  display: flex;
  align-items: center;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}
</style>
