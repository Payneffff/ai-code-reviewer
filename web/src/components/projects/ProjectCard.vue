<template>
  <el-card
    class="project-card"
    shadow="hover"
    @click="$emit('click')"
  >
    <template #header>
      <el-space alignment="center" :size="12">
        <el-avatar
          :src="project.avatar_url"
          :size="48"
          class="project-avatar"
        >
          <el-icon :size="24"><IconEpFolder /></el-icon>
        </el-avatar>
        <div class="project-header">
          <div class="project-name">
            <el-tooltip
              :content="project.name || '未命名项目'"
              placement="top"
            >
              <span>{{ project.name || '未命名项目' }}</span>
            </el-tooltip>
          </div>
          <div class="project-namespace">{{ project.namespace || '无命名空间' }}</div>
        </div>
      </el-space>
    </template>

    <el-space direction="vertical" :size="12" style="width: 100%">
      <div class="project-description">
        {{ project.description || '暂无描述' }}
      </div>

      <el-space wrap :size="8">
        <el-tag size="small" type="info" effect="plain">
          <el-icon><IconEpDocumentChecked /></el-icon>
          <span style="margin-left: 4px;">审查: {{ project.review_count || 0 }}</span>
        </el-tag>
        <el-tag size="small" :type="getScoreType(project.average_score)" effect="plain">
          <el-icon><IconEpStar /></el-icon>
          <span style="margin-left: 4px;">{{ formatScore(project.average_score) }}</span>
        </el-tag>
        <el-tag size="small" type="success" effect="plain">
          <el-icon><IconEpUser /></el-icon>
          <span style="margin-left: 4px;">{{ project.developer_count || project.developers?.length || 0 }}</span>
        </el-tag>
      </el-space>

      <el-space v-if="project.developers && project.developers.length > 0" wrap :size="6">
        <el-tag
          v-for="dev in project.developers.slice(0, 3)"
          :key="dev"
          size="small"
          type="success"
          effect="plain"
        >
          {{ dev }}
        </el-tag>
        <el-tag v-if="project.developers.length > 3" size="small" type="info" effect="plain">
          +{{ project.developers.length - 3 }}
        </el-tag>
      </el-space>

      <div class="project-footer" v-if="project.updated_at">
        <el-icon :size="13" style="color: #909399;"><IconEpClock /></el-icon>
        <span style="font-size: 12px; color: var(--text-secondary); margin-left: 4px;">
          更新于 {{ formatTime(project.updated_at) }}
        </span>
      </div>
    </el-space>
  </el-card>
</template>

<script setup>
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
  if (typeof score !== 'number' || isNaN(score)) return 'info'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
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
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color-light);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}

.project-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  border-color: var(--primary-color);
}

:deep(.project-card .el-card__header) {
  padding: var(--spacing-md) var(--spacing-lg);
  background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
  border-bottom: 1px solid var(--border-color-light);
  transition: all 0.3s ease;
}

.project-card:hover :deep(.el-card__header) {
  background: linear-gradient(135deg, #e8f4ff 0%, #f8f9fa 100%);
}

:deep(.project-card .el-card__body) {
  padding: var(--spacing-lg);
}

.project-avatar {
  background: linear-gradient(135deg, var(--primary-color) 0%, #66b1ff 100%);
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
  color: var(--text-primary);
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-namespace {
  font-size: 12px;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-description {
  font-size: 14px;
  color: var(--text-regular);
  line-height: 1.6;
  min-height: 42px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.project-footer {
  display: flex;
  align-items: center;
  margin-top: var(--spacing-sm);
  padding-top: var(--spacing-sm);
  border-top: 1px solid var(--border-color-lighter);
}

/* 标签优化 */
:deep(.el-tag) {
  border-radius: var(--radius-sm);
  font-weight: 500;
  transition: all 0.2s ease;
}

:deep(.el-tag:hover) {
  transform: scale(1.05);
}

/* 响应式 */
@media (max-width: 768px) {
  :deep(.project-card .el-card__header) {
    padding: var(--spacing-sm) var(--spacing-md);
  }

  :deep(.project-card .el-card__body) {
    padding: var(--spacing-md);
  }

  .project-name {
    font-size: 15px;
  }

  .project-description {
    font-size: 13px;
    -webkit-line-clamp: 3;
    min-height: auto;
  }
}
</style>
