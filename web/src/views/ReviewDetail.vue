<template>
  <div class="review-detail">
    <n-page-header
      title="返回"
      @back="goBack"
    >
      <template #title>
        <div class="flex items-center">
          <span class="text-large font-600">审查详情</span>
        </div>
      </template>
    </n-page-header>

    <n-divider />

    <n-spin
      v-if="detail"
      :show="loading"
    >
      <!-- 基本信息 -->
      <n-card
        :bordered="false"
        size="small"
      >
        <template #header>
          <div class="card-header">
            <n-icon><DocumentText /></n-icon>
            <span>基本信息</span>
          </div>
        </template>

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
      </n-card>

      <!-- 文件审查特有: 文件列表 -->
      <n-card
        v-if="
          detailType === 'file' &&
            detail.file_paths &&
            detail.file_paths.length > 0
        "
        :bordered="false"
        size="small"
        style="margin-top: 12px"
      >
        <template #header>
          <div class="card-header">
            <n-icon><Folder /></n-icon>
            <span>审查文件</span>
          </div>
        </template>

        <n-space wrap>
          <n-tag
            v-for="file in detail.file_paths"
            :key="file"
            style="margin: 5px"
          >
            {{ file }}
          </n-tag>
        </n-space>
      </n-card>

      <!-- 提交信息 -->
      <n-card
        v-if="detail.commit_messages"
        :bordered="false"
        size="small"
        style="margin-top: 12px"
      >
        <template #header>
          <div class="card-header">
            <n-icon><GitCommit /></n-icon>
            <span>提交信息</span>
          </div>
        </template>

        <div class="commit-messages">
          {{ formatCommitMessages(detail.commit_messages) }}
        </div>
      </n-card>

      <!-- 审查结果 -->
      <n-card
        :bordered="false"
        size="small"
        style="margin-top: 12px"
      >
        <template #header>
          <div class="card-header">
            <n-icon><CheckmarkCircle /></n-icon>
            <span>审查结果</span>
          </div>
        </template>

        <div class="review-content">
          <MarkdownRenderer :content="detail.review_result" />
        </div>
      </n-card>

      <!-- 处理表单 -->
      <n-card
        v-if="detail.status !== 'processed'"
        :bordered="false"
        size="small"
        style="margin-top: 12px"
      >
        <template #header>
          <div class="card-header">
            <n-icon><Checkmark /></n-icon>
            <span>标记为已处理</span>
          </div>
        </template>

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
          <n-form-item>
            <n-space>
              <n-button
                type="primary"
                :loading="processLoading"
                @click="handleProcessReview"
              >
                标记为已处理
              </n-button>
              <n-button
                v-if="detail && detail.url"
                type="info"
                @click="openUrl(detail.url)"
              >
                查看源链接
              </n-button>
              <n-button
                type="default"
                @click="exportDetail"
              >
                导出
              </n-button>
            </n-space>
          </n-form-item>
        </n-form>
      </n-card>

      <!-- 已处理状态的操作按钮 -->
      <n-card
        v-if="detail.status === 'processed'"
        :bordered="false"
        size="small"
        style="margin-top: 12px"
      >
        <template #header>
          <div class="card-header">
            <n-icon><Options /></n-icon>
            <span>操作</span>
          </div>
        </template>

        <n-space>
          <n-button
            v-if="detail && detail.url"
            type="info"
            @click="openUrl(detail.url)"
          >
            查看源链接
          </n-button>
          <n-button
            type="default"
            @click="exportDetail"
          >
            导出
          </n-button>
        </n-space>
      </n-card>
    </n-spin>

    <n-empty
      v-else-if="!loading"
      description="数据加载失败"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMessage, NIcon } from 'naive-ui'
import {
  DocumentText,
  Folder,
  GitCommit,
  CheckmarkCircle,
  Checkmark,
  Options
} from '@vicons/ionicons5'
import { reviewApi } from '@/api/review'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import { formatTimestamp } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const message = useMessage()

const loading = ref(false)
const processLoading = ref(false)
const detail = ref(null)
const processForm = ref({
  note: ''
})

// 从路由参数获取详情类型和ID
const detailType = ref(route.query.type || 'mr')
const logId = ref(parseInt(route.params.id))

const goBack = () => {
  router.push({ name: 'ReviewLogs' })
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
  if (!detail.value) return

  processLoading.value = true
  try {
    await reviewApi.updateLogStatus(detail.value.id, {
      type: detailType.value,
      status: 'processed',
      process_note: processForm.value.note
    })

    message.success('已标记为已处理')

    // 重新加载详情
    await loadDetail()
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
  if (!detail.value) return

  const detailData = detail.value
  const content = `# 审查详情

## 基本信息
- 项目: ${detailData.project_name || '-'}
- 作者/用户: ${detailData.author || detailData.user_id || '-'}
- 分支: ${detailData.source_branch || detailData.branch || '-'}
${detailData.target_branch ? `- 目标分支: ${detailData.target_branch}` : ''}
- 时间: ${formatTimestamp(detailData.updated_at || detailData.created_at)}
- 分数: ${detailData.score?.toFixed(1) || '-'}
${detailData.url ? `- 链接: ${detailData.url}` : ''}

${
  detailData.file_paths && detailData.file_paths.length > 0
    ? `
## 审查文件
${detailData.file_paths.map((f) => `- ${f}`).join('\n')}
`
    : ''
}

${
  detailData.commit_messages
    ? `
## 提交信息
${formatCommitMessages(detailData.commit_messages)}
`
    : ''
}

## 审查结果

${detailData.review_result || '无'}
`

  const blob = new Blob([content], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `review-detail-${detailType.value}-${Date.now()}.md`
  link.click()
  URL.revokeObjectURL(url)

  message.success('导出成功')
}

const loadDetail = async () => {
  loading.value = true
  try {
    const data = await reviewApi.getLogDetail(logId.value, {
      type: detailType.value
    })
    detail.value = data.log
  } catch (error) {
    console.error('获取详情失败:', error)
    message.error('获取详情失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadDetail()
})
</script>

<style scoped>
.review-detail {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.review-detail :deep(.n-page-header) {
  padding: 12px 24px;
  flex-shrink: 0;
}

.review-detail :deep(.n-divider) {
  margin: 0;
  flex-shrink: 0;
}

.review-detail > div:not([class*="n-"]) {
  padding: 16px 24px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
}

.commit-messages {
  white-space: pre-wrap;
  word-wrap: break-word;
  background-color: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  font-size: 14px;
}

.review-content {
  min-height: 100px;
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
