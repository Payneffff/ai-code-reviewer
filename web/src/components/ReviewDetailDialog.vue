<template>
  <n-drawer
    v-model:show="visible"
    :mask-closable="false"
    placement="right"
    :width="800"
    @close="handleClose"
    class="review-drawer"
  >
    <n-drawer-content title="审查详情" :native-scrollbar="false" :closable="true">
    <n-spin
      v-if="detail"
      :show="loading"
    >
      <!-- 基本信息 -->
      <n-descriptions
        :column="2"
        bordered
      >
        <n-descriptions-item label="项目名称">
          {{ detail.project_name }}
        </n-descriptions-item>
        <n-descriptions-item label="作者/用户">
          {{ detail.author || detail.user_id || "-" }}
        </n-descriptions-item>
        <n-descriptions-item
          v-if="detailType !== 'file'"
          label="分支"
        >
          {{ detail.source_branch || detail.branch || "-" }}
        </n-descriptions-item>
        <n-descriptions-item
          v-if="detail.target_branch"
          label="目标分支"
        >
          {{ detail.target_branch }}
        </n-descriptions-item>
        <n-descriptions-item label="时间">
          {{ formatTimestamp(detail.updated_at || detail.created_at) }}
        </n-descriptions-item>
        <n-descriptions-item label="分数">
          <n-tag :type="getScoreType(detail.score)">
            {{ detail.score?.toFixed(1) || "-" }}
          </n-tag>
        </n-descriptions-item>
        <n-descriptions-item
          v-if="detail.url"
          label="链接"
          :span="2"
        >
          <n-a
            :href="detail.url"
            target="_blank"
            :render-icon="() => h(ArrowForward)"
          >
            {{ detail.url }}
          </n-a>
        </n-descriptions-item>
        <!-- 文件审查特有: 新增/删除行数 -->
        <n-descriptions-item
          v-if="detailType === 'file' && detail.additions !== undefined"
          label="新增行数"
        >
          {{ detail.additions || 0 }}
        </n-descriptions-item>
        <n-descriptions-item
          v-if="detailType === 'file' && detail.deletions !== undefined"
          label="删除行数"
        >
          {{ detail.deletions || 0 }}
        </n-descriptions-item>
        <!-- 状态信息 -->
        <n-descriptions-item label="状态">
          <n-tag :type="getStatusType(detail.status)">
            {{ getStatusText(detail.status) }}
          </n-tag>
        </n-descriptions-item>
        <n-descriptions-item
          v-if="detail.processed_by"
          label="处理人"
        >
          {{ detail.processed_by }}
        </n-descriptions-item>
        <n-descriptions-item
          v-if="detail.process_note"
          label="处理备注"
          :span="2"
        >
          {{ detail.process_note }}
        </n-descriptions-item>
      </n-descriptions>

      <!-- 文件审查特有: 文件列表 -->
      <div
        v-if="
          detailType === 'file' &&
            detail.file_paths &&
            detail.file_paths.length > 0
        "
        style="margin-top: 20px"
      >
        <h4>审查文件</h4>
        <n-space wrap>
          <n-tag
            v-for="file in detail.file_paths"
            :key="file"
            style="margin: 5px"
          >
            {{ file }}
          </n-tag>
        </n-space>
      </div>

      <!-- 提交信息 -->
      <div
        v-if="detail.commit_messages"
        style="margin-top: 20px"
      >
        <h4>提交信息</h4>
        <div class="commit-messages">
          {{ formatCommitMessages(detail.commit_messages) }}
        </div>
      </div>

      <!-- 审查结果 -->
      <div style="margin-top: 20px">
        <h4>审查结果</h4>
        <div class="review-content">
          <MarkdownRenderer :content="detail.review_result" />
        </div>
      </div>

      <!-- 处理表单 -->
      <div
        v-if="detail.status !== 'processed'"
        style="
          margin-top: 30px;
          padding-top: 20px;
          border-top: 1px solid #e4e7ed;
        "
      >
        <h4>标记为已处理</h4>
        <n-form
          :model="processForm"
          label-width="80px"
        >
          <n-form-item label="备注">
            <n-input
              v-model:value="processForm.note"
              type="textarea"
              :rows="3"
              placeholder="请输入处理备注（可选）"
            />
          </n-form-item>
        </n-form>
      </div>
    </n-spin>

    <template #footer>
      <n-space>
        <n-button @click="handleClose">
          关闭
        </n-button>
        <n-button
          v-if="detail && detail.url"
          type="info"
          @click="openUrl(detail.url)"
        >
          查看源链接
        </n-button>
        <n-button
          type="primary"
          :render-icon="() => h(Download)"
          @click="exportDetail"
        >
          导出
        </n-button>
        <n-button
          v-if="detail && detail.status !== 'processed'"
          type="success"
          :loading="processLoading"
          @click="handleProcessReview"
        >
          标记为已处理
        </n-button>
      </n-space>
    </template>
  </n-drawer-content>
</n-drawer>
</template>

<script setup>
import { ref, watch, computed, h } from 'vue'
import { useMessage } from 'naive-ui'
import { ArrowForward, Download } from '@vicons/ionicons5'
import { reviewApi } from '@/api/review'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import { formatTimestamp } from '@/utils/format'

const message = useMessage()

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  detail: {
    type: Object,
    default: null
  },
  detailType: {
    type: String,
    default: 'mr' // 'mr', 'push', 'file', 'history'
  }
})

const emit = defineEmits(['update:modelValue', 'processed'])

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

const loading = ref(false)
const processLoading = ref(false)
const processForm = ref({
  note: ''
})

// 当详情改变时，重置备注表单
watch(
  () => props.detail,
  () => {
    processForm.value.note = ''
  }
)

const handleClose = () => {
  visible.value = false
}

const openUrl = (url) => {
  if (url) {
    window.open(url, '_blank')
  }
}

const getScoreType = (score) => {
  if (typeof score !== 'number' || isNaN(score)) return 'default'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'error'
}

const getStatusType = (status) => {
  if (status === 'processed') return 'success'
  return 'warning' // pending
}

const getStatusText = (status) => {
  if (status === 'processed') return '已处理'
  return '未处理'
}

const handleProcessReview = async () => {
  if (!props.detail) return

  processLoading.value = true
  try {
    await reviewApi.updateLogStatus(props.detail.id, {
      type: props.detailType,
      status: 'processed',
      process_note: processForm.value.note
    })

    message.success('已标记为已处理')

    // 关闭弹窗
    visible.value = false

    // 通知父组件刷新列表
    emit('processed')
  } catch (error) {
    console.error('更新状态失败:', error)
    message.error('更新状态失败')
  } finally {
    processLoading.value = false
  }
}

const formatCommitMessages = (messages) => {
  if (!messages) return '-'
  try {
    if (typeof messages === 'string') {
      // 尝试解析 JSON
      const parsed = JSON.parse(messages)
      if (Array.isArray(parsed)) {
        return parsed.map((m) => `- ${m.message || m}`).join('\n')
      }
      return messages
    }
    if (Array.isArray(messages)) {
      return messages.map((m) => `- ${m.message || m}`).join('\n')
    }
    return messages
  } catch {
    return messages
  }
}

const exportDetail = () => {
  if (!props.detail) return

  const detail = props.detail
  const content = `# 审查详情

## 基本信息
- 项目: ${detail.project_name || '-'}
- 作者/用户: ${detail.author || detail.user_id || '-'}
- 分支: ${detail.source_branch || detail.branch || '-'}
${detail.target_branch ? `- 目标分支: ${detail.target_branch}` : ''}
- 时间: ${formatTimestamp(detail.updated_at || detail.created_at)}
- 分数: ${detail.score?.toFixed(1) || '-'}
${detail.url ? `- 链接: ${detail.url}` : ''}

${
  detail.file_paths && detail.file_paths.length > 0
    ? `
## 审查文件
${detail.file_paths.map((f) => `- ${f}`).join('\n')}
`
    : ''
}

${
  detail.commit_messages
    ? `
## 提交信息
${formatCommitMessages(detail.commit_messages)}
`
    : ''
}

## 审查结果

${detail.review_result || '无'}
`

  const blob = new Blob([content], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `review-detail-${props.detailType}-${Date.now()}.md`
  link.click()
  URL.revokeObjectURL(url)

  message.success('导出成功')
}
</script>

<style scoped>
/* 提交信息样式 */
.commit-messages {
  white-space: pre-wrap;
  word-wrap: break-word;
  background-color: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  font-size: 14px;
}

/* 审查结果样式 */
.review-content {
  min-height: 100px;
}
</style>
