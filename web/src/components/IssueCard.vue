<template>
  <n-card class="issue-card" :class="`severity-${issue.severity}`" :bordered="true" size="small">
    <template #header>
      <div class="issue-header">
        <n-space align="center">
          <n-tag :type="severityTagType" size="small" :bordered="false">
            {{ severityLabel }}
          </n-tag>
          <n-tag :type="typeTagType" size="small" :bordered="false">
            {{ typeLabel }}
          </n-tag>
          <!-- 审查类型标签 -->
          <n-tag v-if="issue.review_type" type="default" size="small" :bordered="false">
            {{ reviewTypeLabel }}
          </n-tag>
        </n-space>
        <n-checkbox
          v-if="showCheckbox"
          :checked="issue.is_false_positive"
          @update:checked="handleFalsePositiveChange"
        >
          误报
        </n-checkbox>
      </div>
    </template>

    <div class="issue-body">
      <!-- 标题 -->
      <h4 class="issue-title">
        {{ issue.title }}
      </h4>

      <!-- 关联信息 -->
      <div v-if="issue.project_name || issue.branch || issue.author" class="issue-context">
        <n-space :size="12" align="center">
          <div v-if="issue.project_name" class="context-item">
            <n-icon :component="FolderOutline" :size="14" />
            <span>{{ issue.project_name }}</span>
          </div>
          <div v-if="issue.branch" class="context-item">
            <n-icon :component="GitBranchOutline" :size="14" />
            <span>{{ issue.branch }}</span>
          </div>
          <div v-if="issue.author" class="context-item">
            <n-icon :component="PersonOutline" :size="14" />
            <span>{{ issue.author }}</span>
          </div>
          <div class="context-item">
            <n-icon :component="TimeOutline" :size="14" />
            <span>{{ formatTime(issue.created_at) }}</span>
          </div>
        </n-space>
      </div>

      <!-- 描述 -->
      <n-collapse v-if="issue.description" class="mt-2">
        <n-collapse-item title="详细描述" name="description">
          <div class="issue-description">
            {{ issue.description }}
          </div>
        </n-collapse-item>
      </n-collapse>

      <!-- 位置信息 -->
      <div v-if="issue.file_path" class="issue-location mt-2">
        <n-icon :component="LocationOutline" :size="14" />
        <span class="file-path">{{ issue.file_path }}</span>
        <span v-if="issue.line_number" class="line-number">:{{ issue.line_number }}</span>
      </div>

      <!-- 修复建议 -->
      <n-alert v-if="issue.suggestion" type="info" size="small" class="mt-2">
        <template #icon>
          <n-icon :component="InformationCircleOutline" />
        </template>
        <strong>建议：</strong>
        <span>{{ issue.suggestion }}</span>
      </n-alert>

      <!-- 置信度 -->
      <div
        v-if="issue.confidence !== undefined && issue.confidence !== null"
        class="issue-confidence mt-2"
      >
        <span class="label">置信度：</span>
        <n-progress
          type="line"
          :percentage="Math.round(issue.confidence * 100)"
          :color="getConfidenceColor(issue.confidence)"
          :height="8"
          :show-indicator="false"
        />
        <span class="percentage">{{ Math.round(issue.confidence * 100) }}%</span>
      </div>

      <!-- 操作按钮 -->
      <div class="issue-actions mt-3">
        <n-space justify="end">
          <n-button size="small" @click="handleViewReviewLog">
            <template #icon>
              <n-icon :component="EyeOutline" />
            </template>
            查看审查记录
          </n-button>
          <n-button
            v-if="!issue.is_false_positive"
            size="small"
            type="warning"
            @click="handleMarkFalsePositive"
          >
            <template #icon>
              <n-icon :component="WarningOutline" />
            </template>
            标记为误报
          </n-button>
          <n-button v-else size="small" @click="handleUnmarkFalsePositive">
            <template #icon>
              <n-icon :component="CheckmarkCircleOutline" />
            </template>
            取消误报
          </n-button>
        </n-space>
      </div>
    </div>
  </n-card>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useMessage } from 'naive-ui'
import {
  LocationOutline,
  InformationCircleOutline,
  WarningOutline,
  CheckmarkCircleOutline,
  FolderOutline,
  PersonOutline,
  TimeOutline,
  EyeOutline,
  GitBranchOutline
} from '@vicons/ionicons5'
import { issuesApi } from '@/api/issues'
import dayjs from 'dayjs'

const props = defineProps({
  issue: {
    type: Object,
    required: true
  },
  showCheckbox: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['updated'])
const router = useRouter()
const message = useMessage()

const severityTagType = computed(() => {
  const map = {
    critical: 'error',
    high: 'warning',
    medium: 'default',
    low: 'info',
    info: 'info'
  }
  return map[props.issue.severity] || 'default'
})

const severityLabel = computed(() => {
  const map = {
    critical: '严重',
    high: '高',
    medium: '中',
    low: '低',
    info: '提示'
  }
  return map[props.issue.severity] || props.issue.severity
})

const typeTagType = computed(() => {
  const map = {
    security: 'error',
    bug: 'warning',
    performance: 'warning',
    code_smell: 'default',
    best_practice: 'info'
  }
  return map[props.issue.issue_type] || 'default'
})

const typeLabel = computed(() => {
  const map = {
    security: '安全',
    bug: 'Bug',
    performance: '性能',
    code_smell: '代码异味',
    best_practice: '最佳实践'
  }
  return map[props.issue.issue_type] || props.issue.issue_type
})

const reviewTypeLabel = computed(() => {
  const map = {
    push: 'Push',
    mr: 'MR',
    file: '文件'
  }
  return map[props.issue.review_type] || props.issue.review_type
})

const getConfidenceColor = confidence => {
  if (confidence >= 0.8) return '#18a058'
  if (confidence >= 0.6) return '#f0a020'
  return '#d03050'
}

const formatTime = timestamp => {
  return dayjs.unix(timestamp).format('YYYY-MM-DD HH:mm')
}

const handleMarkFalsePositive = async () => {
  try {
    await issuesApi.markFalsePositive(props.issue.id, {
      is_false_positive: true,
      reason: '用户标记'
    })
    message.success('已标记为误报')
    emit('updated')
  } catch (error) {
    message.error('操作失败')
  }
}

const handleUnmarkFalsePositive = async () => {
  try {
    await issuesApi.markFalsePositive(props.issue.id, {
      is_false_positive: false
    })
    message.success('已取消误报标记')
    emit('updated')
  } catch (error) {
    message.error('操作失败')
  }
}

const handleFalsePositiveChange = async checked => {
  if (checked) {
    await handleMarkFalsePositive()
  } else {
    await handleUnmarkFalsePositive()
  }
}

const handleViewReviewLog = () => {
  // 跳转到审查详情页，传递审查类型
  const reviewType = props.issue.review_type || 'mr'
  router.push({
    name: 'ReviewDetail',
    params: { id: props.issue.review_log_id },
    query: { type: reviewType }
  })
}
</script>

<style scoped>
.issue-card {
  margin-bottom: 16px;
  border-left: 4px solid #ddd;
  transition: all 0.3s;
}

.issue-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.issue-card.severity-critical {
  border-left-color: #d03050;
}

.issue-card.severity-high {
  border-left-color: #f0a020;
}

.issue-card.severity-medium {
  border-left-color: #18a058;
}

.issue-card.severity-low {
  border-left-color: #909399;
}

.issue-card.severity-info {
  border-left-color: #b3c0d1;
}

.issue-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.issue-title {
  margin: 0 0 12px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.issue-context {
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 12px;
  font-size: 13px;
  color: #606266;
}

.issue-context .context-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.issue-description {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  font-size: 14px;
  color: #606266;
}

.issue-location {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #909399;
}

.file-path {
  font-family: 'Courier New', monospace;
}

.line-number {
  color: #18a058;
}

.issue-confidence {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
}

.issue-confidence .label {
  color: #606266;
  font-weight: 500;
  min-width: 60px;
}

.issue-confidence .n-progress {
  flex: 1;
  max-width: 200px;
}

.issue-confidence .percentage {
  min-width: 45px;
  text-align: right;
}

.mt-2 {
  margin-top: 8px;
}

.mt-3 {
  margin-top: 12px;
}
</style>
