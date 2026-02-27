<!--
审查反馈统计页面
智能策略系统 - 反馈闭环
-->
<template>
  <div class="feedback-stats">
    <n-card :bordered="false">
      <template #header>
        <div class="page-header">
          <n-icon :size="24" color="#10B981">
            <BarChartOutline />
          </n-icon>
          <h2>审查反馈统计</h2>
        </div>
      </template>

      <!-- 加载状态 -->
      <div v-if="loading" style="text-align: center; padding: 40px">
        <n-spin size="large" />
      </div>

      <n-space v-if="!loading" vertical size="large">
        <!-- 时间范围选择 -->
        <n-space>
          <span>统计周期:</span>
          <n-radio-group v-model:value="days" @update:value="loadStats">
            <n-radio-button :value="7">最近 7 天</n-radio-button>
            <n-radio-button :value="30">最近 30 天</n-radio-button>
            <n-radio-button :value="90">最近 90 天</n-radio-button>
          </n-radio-group>
        </n-space>

        <!-- 准确率统计卡片 -->
        <n-grid :cols="4" :x-gap="16">
          <n-gi>
            <n-statistic label="总反馈数" :value="stats.total">
              <template #prefix>
                <n-icon size="20" color="#6366F1"><DocumentTextOutline /></n-icon>
              </template>
            </n-statistic>
          </n-gi>
          <n-gi>
            <n-statistic label="接受" :value="stats.accepted">
              <template #prefix>
                <n-icon size="20" color="#10B981"><CheckmarkCircleOutline /></n-icon>
              </template>
            </n-statistic>
          </n-gi>
          <n-gi>
            <n-statistic label="拒绝" :value="stats.rejected">
              <template #prefix>
                <n-icon size="20" color="#EF4444"><CloseCircleOutline /></n-icon>
              </template>
            </n-statistic>
          </n-gi>
          <n-gi>
            <n-statistic label="误报" :value="stats.false_positive">
              <template #prefix>
                <n-icon size="20" color="#F59E0B"><AlertCircleOutline /></n-icon>
              </template>
            </n-statistic>
          </n-gi>
        </n-grid>

        <!-- 准确率和误报率 -->
        <n-grid :cols="2" :x-gap="16">
          <n-gi>
            <n-card title="准确率" :bordered="true">
              <n-progress
                type="circle"
                :percentage="stats.accuracy || 0"
                :color="getAccuracyColor(stats.accuracy || 0)"
                :stroke-width="12"
              >
                <template #default="slotProps">
                  <span class="percentage-text">{{ (slotProps?.percentage || stats.accuracy || 0).toFixed(1) }}%</span>
                </template>
              </n-progress>
            </n-card>
          </n-gi>
          <n-gi>
            <n-card title="误报率" :bordered="true">
              <n-progress
                type="circle"
                :percentage="stats.false_positive_rate || 0"
                :color="getFalsePositiveColor(stats.false_positive_rate || 0)"
                :stroke-width="12"
              >
                <template #default="slotProps">
                  <span class="percentage-text">{{ (slotProps?.percentage || stats.false_positive_rate || 0).toFixed(1) }}%</span>
                </template>
              </n-progress>
            </n-card>
          </n-gi>
        </n-grid>

        <!-- 反馈分布图 -->
        <n-card title="反馈分布" :bordered="true">
          <div class="chart-container">
            <Bar v-if="chartData" :data="chartData" :options="chartOptions" />
          </div>
        </n-card>
      </n-space>
    </n-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useMessage } from 'naive-ui'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
} from 'chart.js'
import { Bar } from 'vue-chartjs'
import {
  BarChartOutline,
  DocumentTextOutline,
  CheckmarkCircleOutline,
  CloseCircleOutline,
  AlertCircleOutline
} from '@vicons/ionicons5'
import { feedbackApi } from '@/api/feedback'

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend)

const message = useMessage()

const days = ref(30)
const loading = ref(false)
const stats = reactive({
  total: 0,
  accepted: 0,
  rejected: 0,
  false_positive: 0,
  accuracy: 0,
  false_positive_rate: 0
})

// 图表数据
const chartData = computed(() => ({
  labels: ['接受', '拒绝', '误报'],
  datasets: [
    {
      label: '数量',
      data: [stats.accepted, stats.rejected, stats.false_positive],
      backgroundColor: ['#10B981', '#EF4444', '#F59E0B'],
      borderWidth: 1
    }
  ]
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false
    },
    title: {
      display: true,
      text: '反馈统计'
    }
  },
  scales: {
    y: {
      beginAtZero: true,
      title: {
        display: true,
        text: '数量'
      }
    }
  }
}

// 准确率颜色
const getAccuracyColor = percentage => {
  if (percentage >= 80) return '#10B981'
  if (percentage >= 60) return '#F59E0B'
  return '#EF4444'
}

// 误报率颜色
const getFalsePositiveColor = percentage => {
  if (percentage <= 10) return '#10B981'
  if (percentage <= 20) return '#F59E0B'
  return '#EF4444'
}

// 加载统计数据
const loadStats = async () => {
  loading.value = true
  try {
    const response = await feedbackApi.getAccuracy({ days: days.value })
    Object.assign(stats, response.data)
  } catch (error) {
    console.error('加载统计数据失败:', error)
    message.error('加载统计数据失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadStats()
})
</script>

<style scoped>
.feedback-stats {
  padding: 20px;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.percentage-text {
  font-size: 24px;
  font-weight: 600;
}

.chart-container {
  height: 300px;
  position: relative;
}
</style>
