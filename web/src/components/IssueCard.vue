<template>
  <el-card
    class="issue-card"
    :class="`severity-${issue.severity}`"
    shadow="hover"
  >
    <template #header>
      <div class="issue-header">
        <div class="tags">
          <el-tag :type="severityTagType" size="small">
            {{ severityLabel }}
          </el-tag>
          <el-tag :type="typeTagType" size="small" class="ml-2">
            {{ typeLabel }}
          </el-tag>
        </div>
        <el-checkbox
          v-if="showCheckbox"
          :model-value="issue.is_false_positive"
          @change="handleFalsePositiveChange"
        >
          误报
        </el-checkbox>
      </div>
    </template>

    <div class="issue-body">
      <!-- 标题 -->
      <h4 class="issue-title">{{ issue.title }}</h4>

      <!-- 描述 -->
      <el-collapse v-if="issue.description" class="mt-2">
        <el-collapse-item title="详细描述" name="description">
          <div class="issue-description">
            {{ issue.description }}
          </div>
        </el-collapse-item>
      </el-collapse>

      <!-- 位置信息 -->
      <div v-if="issue.file_path" class="issue-location mt-2">
        <el-icon><Location /></el-icon>
        <span class="file-path">{{ issue.file_path }}</span>
        <span v-if="issue.line_number" class="line-number">:{{ issue.line_number }}</span>
      </div>

      <!-- 修复建议 -->
      <div v-if="issue.suggestion" class="issue-suggestion mt-2">
        <el-icon><InfoFilled /></el-icon>
        <strong>建议：</strong>
        <span>{{ issue.suggestion }}</span>
      </div>

      <!-- 置信度 -->
      <div v-if="issue.confidence !== undefined && issue.confidence !== null" class="issue-confidence mt-2">
        <span class="label">置信度：</span>
        <el-progress
          :percentage="Math.round(issue.confidence * 100)"
          :color="getConfidenceColor(issue.confidence)"
          :stroke-width="8"
        />
      </div>

      <!-- 操作按钮 -->
      <div class="issue-actions mt-3">
        <el-button
          v-if="!issue.is_false_positive"
          size="small"
          type="warning"
          @click="handleMarkFalsePositive"
        >
          <el-icon><Warning /></el-icon>
          标记为误报
        </el-button>
        <el-button
          v-else
          size="small"
          @click="handleUnmarkFalsePositive"
        >
          <el-icon><CircleCheck /></el-icon>
          取消误报
        </el-button>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Location, InfoFilled, Warning, CircleCheck } from '@element-plus/icons-vue'
import { issuesApi, type Issue } from '@/api/issues'

interface Props {
  issue: Issue
  showCheckbox?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  showCheckbox: false
})

const emit = defineEmits<{
  updated: []
}>()

const severityClass = computed(() => `severity-${props.issue.severity}`)

const severityTagType = computed(() => {
  const map: Record<string, any> = {
    critical: 'danger',
    high: 'warning',
    medium: '',
    low: 'info',
    info: 'info'
  }
  return map[props.issue.severity] || ''
})

const severityLabel = computed(() => {
  const map: Record<string, string> = {
    critical: '严重',
    high: '高',
    medium: '中',
    low: '低',
    info: '提示'
  }
  return map[props.issue.severity] || props.issue.severity
})

const typeTagType = computed(() => {
  const map: Record<string, any> = {
    security: 'danger',
    bug: 'warning',
    performance: 'warning',
    code_smell: '',
    best_practice: 'info'
  }
  return map[props.issue.issue_type] || ''
})

const typeLabel = computed(() => {
  const map: Record<string, string> = {
    security: '安全',
    bug: 'Bug',
    performance: '性能',
    code_smell: '代码异味',
    best_practice: '最佳实践'
  }
  return map[props.issue.issue_type] || props.issue.issue_type
})

const getConfidenceColor = (confidence: number) => {
  if (confidence >= 0.8) return '#67c23a'
  if (confidence >= 0.6) return '#e6a23c'
  return '#f56c6c'
}

const handleMarkFalsePositive = async () => {
  try {
    await issuesApi.markFalsePositive(props.issue.id, {
      is_false_positive: true,
      reason: '用户标记'
    })
    ElMessage.success('已标记为误报')
    emit('updated')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleUnmarkFalsePositive = async () => {
  try {
    await issuesApi.markFalsePositive(props.issue.id, {
      is_false_positive: false
    })
    ElMessage.success('已取消误报标记')
    emit('updated')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleFalsePositiveChange = async (checked: boolean) => {
  if (checked) {
    await handleMarkFalsePositive()
  } else {
    await handleUnmarkFalsePositive()
  }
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
  border-left-color: #f56c6c;
}

.issue-card.severity-high {
  border-left-color: #e6a23c;
}

.issue-card.severity-medium {
  border-left-color: #409eff;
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
  color: #409eff;
}

.issue-suggestion {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px;
  background: #fef0f0;
  border-left: 3px solid #f56c6c;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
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
}

.issue-confidence .el-progress {
  flex: 1;
  max-width: 200px;
}

.issue-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.ml-2 {
  margin-left: 8px;
}

.mt-2 {
  margin-top: 8px;
}

.mt-3 {
  margin-top: 12px;
}
</style>
