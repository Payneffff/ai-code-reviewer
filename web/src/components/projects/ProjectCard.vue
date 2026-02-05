<template>
  <el-card
    class="project-card"
    shadow="hover"
    @click="$emit('click')"
  >
    <template #header>
      <el-space alignment="center">
        <el-avatar
          :src="project.avatar_url"
          :size="48"
          :style="{ backgroundColor: '#18a058', color: '#FFF' }"
        >
          {{ project.name?.charAt(0)?.toUpperCase() || 'P' }}
        </el-avatar>
        <div class="project-header">
          <div class="project-name">{{ project.name || '未命名项目' }}</div>
          <div class="project-namespace">{{ project.namespace || '无命名空间' }}</div>
        </div>
      </el-space>
    </template>

    <el-space direction="vertical" :size="12" style="width: 100%">
      <div class="project-description">
        {{ project.description || '暂无描述' }}
      </div>

      <el-space wrap>
        <el-tag size="small" type="info">
          审查: {{ project.review_count || 0 }}
        </el-tag>
        <el-tag size="small" :type="getScoreType(project.average_score)">
          分数: {{ formatScore(project.average_score) }}
        </el-tag>
        <el-tag size="small">
          开发者: {{ project.developer_count || project.developers?.length || 0 }}
        </el-tag>
      </el-space>

      <el-space v-if="project.developers && project.developers.length > 0" wrap>
        <el-tag
          v-for="dev in project.developers.slice(0, 3)"
          :key="dev"
          size="small"
          type="success"
        >
          {{ dev }}
        </el-tag>
        <el-tag v-if="project.developers.length > 3" size="small" type="info">
          +{{ project.developers.length - 3 }}
        </el-tag>
      </el-space>

      <div class="project-footer" v-if="project.updated_at">
        <span style="font-size: 12px; color: #909399;">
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
  const diff = Math.floor((now - date) / 1000) // 秒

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
  transition: transform 0.2s, box-shadow 0.2s;
  height: 100%;
}

.project-card:hover {
  transform: translateY(-2px);
}

.project-header {
  flex: 1;
}

.project-name {
  font-size: 16px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 2px;
}

.project-namespace {
  font-size: 12px;
  color: #7f8c8d;
}

.project-description {
  font-size: 14px;
  color: #34495e;
  line-height: 1.5;
  min-height: 40px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.project-footer {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #f0f0f0;
}
</style>
