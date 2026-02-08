<!--
代码统计组件
原Statistics.vue的内容
-->
<template>
  <div class="code-statistics">
    <n-space vertical :size="16">
      <!-- 指标卡片 -->
      <n-grid :cols="4" :x-gap="12">
        <n-gi>
          <n-card hoverable class="metric-card">
            <n-statistic label="总审查" :value="formatNumber(overview.total_reviews)" />
          </n-card>
        </n-gi>
        <n-gi>
          <n-card hoverable class="metric-card">
            <n-statistic label="平均分" :value="overview.avg_score?.toFixed(1) || '0.0'" :precision="1" />
          </n-card>
        </n-gi>
        <n-gi>
          <n-card hoverable class="metric-card">
            <n-statistic label="代码增加" :value="formatNumber(overview.total_additions)" />
          </n-card>
        </n-gi>
        <n-gi>
          <n-card hoverable class="metric-card">
            <n-statistic label="代码删除" :value="formatNumber(overview.total_deletions)" />
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 图表区域 -->
      <n-grid
        :cols="2"
        :x-gap="16"
        responsive="screen"
      >
        <n-grid-item>
          <n-card
            title="分数分布"
            :bordered="false"
            size="small"
          >
            <div class="chart-container">
              <Doughnut
                v-if="scoreChartData"
                :data="scoreChartData"
                :options="doughnutOptions"
              />
              <n-empty
                v-else
                description="暂无数据"
                size="small"
              />
            </div>
          </n-card>
        </n-grid-item>
        <n-grid-item>
          <n-card
            title="审查类型"
            :bordered="false"
            size="small"
          >
            <div class="chart-container">
              <Doughnut
                v-if="reviewTypeChartData"
                :data="reviewTypeChartData"
                :options="doughnutOptions"
              />
              <n-empty
                v-else
                description="暂无数据"
                size="small"
              />
            </div>
          </n-card>
        </n-grid-item>
      </n-grid>

      <n-card
        title="代码趋势"
        :bordered="false"
        size="small"
      >
        <template #header-extra>
          <n-select
            v-model:value="trendInterval"
            :options="intervalOptions"
            style="width: 100px"
            size="small"
            @update:value="loadTrends"
          />
        </template>
        <div class="chart-container large">
          <Line
            v-if="trendChartData"
            :data="trendChartData"
            :options="lineOptions"
          />
          <n-empty
            v-else
            description="暂无数据"
          />
        </div>
      </n-card>

      <n-card
        title="Top 项目"
        :bordered="false"
        size="small"
      >
        <div class="chart-container">
          <Bar
            v-if="projectChartData"
            :data="projectChartData"
            :options="barOptions"
          />
          <n-empty
            v-else
            description="暂无数据"
          />
        </div>
      </n-card>
    </n-space>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useMessage } from 'naive-ui'
import {
  Chart as ChartJS,
  ArcElement,
  LineElement,
  BarElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { Doughnut, Line, Bar } from 'vue-chartjs'
import { reviewApi } from '@/api/review'

ChartJS.register(ArcElement, LineElement, BarElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend, Filler)

const props = defineProps({
  dateRange: {
    type: Number,
    default: 30
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const message = useMessage()
const trendInterval = ref('daily')

const intervalOptions = [
  { label: '按天', value: 'daily' },
  { label: '按周', value: 'weekly' }
]

const overview = ref({ total_reviews: 0, avg_score: 0, total_additions: 0, total_deletions: 0 })
const scoreDistribution = ref({ distribution: { excellent: 0, good: 0, medium: 0, poor: 0 } })
const reviewTypes = ref({ types: { mr: { count: 0 }, push: { count: 0 }, file: { count: 0 } } })
const projectRankings = ref({ by_count: [] })
const trends = ref({ data: [] })

const formatNumber = (num) => (typeof num === 'number' ? num.toLocaleString() : '0')

const loadAllData = async () => {
  try {
    const [overviewData, scoreData, typesData, projectData, trendData] = await Promise.all([
      reviewApi.getStatistics({ dimension: 'overview', days: props.dateRange }),
      reviewApi.getStatistics({ dimension: 'score_distribution', days: props.dateRange }),
      reviewApi.getStatistics({ dimension: 'review_types', days: props.dateRange }),
      reviewApi.getStatistics({ dimension: 'projects', days: props.dateRange, limit: 10 }),
      reviewApi.getStatistics({ dimension: 'code_trends', days: props.dateRange, interval: trendInterval.value })
    ])
    overview.value = overviewData.data
    scoreDistribution.value = scoreData.data
    reviewTypes.value = typesData.data
    projectRankings.value = projectData.data
    trends.value = trendData.data
  } catch (error) {
    console.error('加载数据失败:', error)
  }
}

const loadTrends = async () => {
  try {
    const data = await reviewApi.getStatistics({
      dimension: 'code_trends',
      days: props.dateRange,
      interval: trendInterval.value
    })
    trends.value = data.data
  } catch (error) {
    console.error('加载趋势失败')
  }
}

// 监听 dateRange 变化
watch(() => props.dateRange, () => {
  loadAllData()
})

const scoreChartData = computed(() => {
  const d = scoreDistribution.value.distribution
  if (d.excellent === 0 && d.good === 0 && d.medium === 0 && d.poor === 0) return null
  return {
    labels: ['优秀(80+)', '良好(60-80)', '中等(40-60)', '较差(<40)'],
    datasets: [{
      data: [d.excellent, d.good, d.medium, d.poor],
      backgroundColor: ['#22C55E', '#F59E0B', '#F97316', '#EF4444'],
      borderWidth: 0
    }]
  }
})

const reviewTypeChartData = computed(() => {
  const t = reviewTypes.value.types
  const total = t.mr.count + t.push.count + t.file.count
  if (total === 0) return null
  return {
    labels: ['MR', 'Push', 'File'],
    datasets: [{
      data: [t.mr.count, t.push.count, t.file.count],
      backgroundColor: ['#3B82F6', '#F97316', '#8B5CF6'],
      borderWidth: 0
    }]
  }
})

const projectChartData = computed(() => {
  const projects = projectRankings.value.by_count
  if (!projects || projects.length === 0) return null
  return {
    labels: projects.map((p) => p.project_name?.substring(0, 15) || ''),
    datasets: [{
      label: '审查次数',
      data: projects.map((p) => p.count),
      backgroundColor: '#F97316',
      borderWidth: 0
    }]
  }
})

const trendChartData = computed(() => {
  const data = trends.value.data || []
  if (data.length === 0) return null
  return {
    labels: data.map((d) => (typeof d.period === 'string' ? d.period.substring(0, 10) : String(d.period))),
    datasets: [
      { label: '增加', data: data.map((d) => d.additions || 0), borderColor: '#22C55E', backgroundColor: 'rgba(34,197,94,0.1)', fill: true, tension: 0.4 },
      { label: '删除', data: data.map((d) => d.deletions || 0), borderColor: '#EF4444', backgroundColor: 'rgba(239,68,68,0.1)', fill: true, tension: 0.4 }
    ]
  }
})

const doughnutOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right', labels: { padding: 15, usePointStyle: true } } } }
const barOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
const lineOptions = { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'top', labels: { padding: 15, usePointStyle: true } } }, scales: { y: { beginAtZero: true } } }

onMounted(loadAllData)
</script>

<style scoped>
.code-statistics {
  padding: 0;
}

.metric-card {
  text-align: center;
}

.chart-container {
  height: 240px;
}

.chart-container.large {
  height: 280px;
}

@media (max-width: 768px) {
  .chart-container {
    height: 200px;
  }
}
</style>
