<!--
队列管理页面
智能策略系统 - 队列监控与管理
-->
<template>
  <div class="queue-management">
    <n-card :bordered="false">
      <template #header>
        <div class="page-header">
          <n-icon :size="24" color="#8B5CF6">
            <ListOutline />
          </n-icon>
          <h2>审查队列管理</h2>
          <n-space>
            <n-button @click="loadQueueStatus" :loading="loading">
              <template #icon>
                <n-icon><RefreshOutline /></n-icon>
              </template>
              刷新
            </n-button>
            <n-button type="primary" @click="adjustWorkers">调整并发数</n-button>
          </n-space>
        </div>
      </template>

      <n-space vertical size="large">
        <!-- 队列状态统计 -->
        <n-grid :cols="4" :x-gap="16">
          <n-gi>
            <n-card>
              <n-statistic label="排队任务" :value="status.queue_size">
                <template #prefix>
                  <n-icon size="20" color="#F59E0B"><HourglassOutline /></n-icon>
                </template>
              </n-statistic>
            </n-card>
          </n-gi>
          <n-gi>
            <n-card>
              <n-statistic label="执行中" :value="status.current_workers">
                <template #prefix>
                  <n-icon size="20" color="#3B82F6"><PlayCircleOutline /></n-icon>
                </template>
              </n-statistic>
            </n-card>
          </n-gi>
          <n-gi>
            <n-card>
              <n-statistic label="预计等待" :value="status.estimated_wait_seconds">
                <template #prefix>
                  <n-icon size="20" color="#10B981"><TimeOutline /></n-icon>
                </template>
                <template #suffix>
                  <span>秒</span>
                </template>
              </n-statistic>
            </n-card>
          </n-gi>
          <n-gi>
            <n-card>
              <n-statistic label="平均耗时" :value="status.avg_review_time">
                <template #prefix>
                  <n-icon size="20" color="#6366F1"><TimerOutline /></n-icon>
                </template>
              </n-statistic>
              <template #suffix>
                <span>秒</span>
              </template>
            </n-card>
          </n-gi>
        </n-grid>

        <!-- 并发控制 -->
        <n-card title="并发控制" :bordered="true">
          <n-descriptions :column="3" bordered>
            <n-descriptions-item label="当前 Worker 数">
              {{ status.current_workers }} / {{ status.max_workers }}
            </n-descriptions-item>
            <n-descriptions-item label="最小 Worker 数">
              {{ status.min_workers }}
            </n-descriptions-item>
            <n-descriptions-item label="最大 Worker 数">
              {{ status.max_workers }}
            </n-descriptions-item>
          </n-descriptions>
        </n-card>

        <!-- 缓存统计 -->
        <n-card title="缓存统计" :bordered="true">
          <n-grid :cols="3" :x-gap="16">
            <n-gi>
              <n-statistic label="缓存命中数" :value="cacheStats.hits || 0" />
            </n-gi>
            <n-gi>
              <n-statistic label="缓存未命中数" :value="cacheStats.misses || 0" />
            </n-gi>
            <n-gi>
              <n-statistic label="缓存大小" :value="cacheStats.size || 0" />
            </n-gi>
          </n-grid>
          <template #footer>
            <n-button @click="clearCache" type="error" ghost>
              <template #icon>
                <n-icon><TrashOutline /></n-icon>
              </template>
              清空缓存
            </n-button>
          </template>
        </n-card>

        <!-- 队列中的任务 -->
        <n-card title="等待中的任务" :bordered="true">
          <n-data-table
            :columns="taskColumns"
            :data="tasks"
            :loading="loading"
            :pagination="taskPagination"
            :row-key="row => row.task_id"
          />
        </n-card>
      </n-space>
    </n-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { NButton, NSpace, NTag, useMessage, useDialog } from 'naive-ui'
import {
  ListOutline,
  RefreshOutline,
  PlayCircleOutline,
  HourglassOutline,
  TimeOutline,
  TimerOutline,
  TrashOutline
} from '@vicons/ionicons5'
import { queueApi } from '@/api/queue'

const message = useMessage()
const dialog = useDialog()

const loading = ref(false)
const status = reactive({
  queue_size: 0,
  current_workers: 0,
  min_workers: 0,
  max_workers: 0,
  avg_review_time: 0,
  estimated_wait_seconds: 0
})

const cacheStats = reactive({
  hits: 0,
  misses: 0,
  size: 0
})

const tasks = ref([])

const taskPagination = reactive({
  pageSize: 10
})

const taskColumns = [
  { title: '任务 ID', key: 'task_id', minWidth: 150 },
  { title: '项目 ID', key: 'project_id', width: 100 },
  { title: '分支', key: 'branch', minWidth: 120 },
  {
    title: '文件数',
    key: 'file_paths',
    width: 80,
    render: row => row.file_paths?.length || 0
  },
  {
    title: '优先级',
    key: 'priority',
    width: 80,
    render: row => {
      const priority = row.priority || 0
      let type = 'default'
      if (priority >= 8) type = 'error'
      else if (priority >= 5) type = 'warning'
      else if (priority >= 3) type = 'info'
      return h(NTag, { type }, { default: () => priority })
    }
  },
  {
    title: '操作',
    key: 'actions',
    width: 100,
    render: row => {
      return h(
        NButton,
        {
          size: 'small',
          type: 'error',
          onClick: () => cancelTask(row.task_id)
        },
        { default: () => '取消' }
      )
    }
  }
]

// 加载队列状态
const loadQueueStatus = async () => {
  loading.value = true
  try {
    const [statusRes, tasksRes, concurrencyRes, cacheRes] = await Promise.all([
      queueApi.getStatus(),
      queueApi.getTopTasks(20),
      queueApi.getConcurrencyInfo(),
      queueApi.getCacheStats()
    ])

    Object.assign(status, statusRes.data)
    tasks.value = tasksRes.data
    Object.assign(cacheStats, cacheRes.data)
  } catch (error) {
    message.error('加载队列状态失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

// 调整并发数
const adjustWorkers = async () => {
  try {
    const response = await queueApi.adjustWorkers()
    message.success(response.message || '并发数已调整')
    loadQueueStatus()
  } catch (error) {
    message.error('调整失败: ' + error.message)
  }
}

// 清空缓存
const clearCache = async () => {
  dialog.warning({
    title: '确认清空缓存',
    content: '确定要清空所有缓存吗？此操作不可恢复。',
    positiveText: '清空',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await queueApi.clearCache()
        message.success('缓存已清空')
        loadQueueStatus()
      } catch (error) {
        message.error('清空失败: ' + error.message)
      }
    }
  })
}

// 取消任务
const cancelTask = async taskId => {
  dialog.warning({
    title: '确认取消',
    content: `确定要取消任务 ${taskId} 吗？`,
    positiveText: '取消',
    negativeText: '返回',
    onPositiveClick: async () => {
      try {
        await queueApi.cancelTask(taskId)
        message.success('任务已取消')
        loadQueueStatus()
      } catch (error) {
        message.error('取消失败: ' + error.message)
      }
    }
  })
}

onMounted(() => {
  loadQueueStatus()
  // 每30秒自动刷新
  setInterval(loadQueueStatus, 30000)
})
</script>

<style scoped>
.queue-management {
  padding: 20px;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-header h2 {
  margin: 0;
  flex: 1;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}
</style>
