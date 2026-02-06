<template>
  <div class="statistics-page">
    <n-space vertical :size="20">
      <n-page-header title="统计分析" class="page-header">
        <template #extra>
          <n-space>
            <n-select
              v-model:value="dateRange"
              :options="dateRangeOptions"
              @update:value="loadAllData"
              style="width: 140px"
            />
            <n-button @click="loadAllData" :loading="loading">
              <template #icon><n-icon><RefreshOutline /></n-icon></template>
              刷新
            </n-button>
          </n-space>
        </template>
      </n-page-header>

      <n-spin :show="loading">
        <n-grid :cols="1" :y-gap="20">
          <n-grid-item>
            <n-card title="概览" :bordered="false" size="small">
              <n-grid :cols="6" :x-gap="16" :y-gap="16" responsive="screen">
                <n-grid-item span="2 m:1">
                  <div class="stat-card">
                    <div class="stat-value">{{ formatNumber(overview.total_reviews) }}</div>
                    <div class="stat-label">总审查次数</div>
                  </div>
                </n-grid-item>
                <n-grid-item span="2 m:1">
                  <div class="stat-card">
                    <div class="stat-value">{{ overview.avg_score?.toFixed(1) || '0.0' }}</div>
                    <div class="stat-label">平均分数</div>
                  </div>
                </n-grid-item>
                <n-grid-item span="2 m:1">
                  <div class="stat-card">
                    <div class="stat-value">{{ formatNumber(overview.total_additions) }}</div>
                    <div class="stat-label">代码增加</div>
                  </div>
                </n-grid-item>
                <n-grid-item span="2 m:1">
                  <div class="stat-card">
                    <div class="stat-value">{{ formatNumber(overview.total_deletions) }}</div>
                    <div class="stat-label">代码删除</div>
                  </div>
                </n-grid-item>
                <n-grid-item span="2 m:1">
                  <div class="stat-card">
                    <div class="stat-value">{{ formatNumber(overview.active_projects) }}</div>
                    <div class="stat-label">活跃项目</div>
                  </div>
                </n-grid-item>
                <n-grid-item span="2 m:1">
                  <div class="stat-card">
                    <div class="stat-value">{{ formatNumber(overview.active_authors) }}</div>
                    <div class="stat-label">活跃开发者</div>
                  </div>
                </n-grid-item>
              </n-grid>
            </n-card>
          </n-grid-item>

          <n-grid-item>
            <n-grid :cols="2" :x-gap="20" responsive="screen">
              <n-grid-item>
                <n-card title="分数分布" :bordered="false" size="small">
                  <div class="chart-container">
                    <Doughnut v-if="scoreChartData" :data="scoreChartData" :options="doughnutOptions" />
                  </div>
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card title="审查类型占比" :bordered="false" size="small">
                  <div class="chart-container">
                    <Doughnut v-if="reviewTypeChartData" :data="reviewTypeChartData" :options="doughnutOptions" />
                  </div>
                </n-card>
              </n-grid-item>
            </n-grid>
          </n-grid-item>

          <n-grid-item>
            <n-card title="代码质量趋势" :bordered="false" size="small">
              <template #header-extra>
                <n-select
                  v-model:value="trendInterval"
                  :options="intervalOptions"
                  @update:value="loadTrends"
                  style="width: 120px"
                  size="small"
                />
              </template>
              <div class="chart-container large">
                <Line v-if="trendChartData" :data="trendChartData" :options="lineOptions" />
              </div>
            </n-card>
          </n-grid-item>

          <n-grid-item>
            <n-grid :cols="2" :x-gap="20" responsive="screen">
              <n-grid-item>
                <n-card title="Top 10 项目（审查次数）" :bordered="false" size="small">
                  <div class="chart-container">
                    <Bar v-if="projectCountChartData" :data="projectCountChartData" :options="barOptions" />
                  </div>
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card title="Top 10 项目（平均分数）" :bordered="false" size="small">
                  <div class="chart-container">
                    <Bar v-if="projectScoreChartData" :data="projectScoreChartData" :options="barOptions" />
                  </div>
                </n-card>
              </n-grid-item>
            </n-grid>
          </n-grid-item>

          <n-grid-item>
            <n-grid :cols="2" :x-gap="20" responsive="screen">
              <n-grid-item>
                <n-card title="Top 10 开发者（审查次数）" :bordered="false" size="small">
                  <div class="chart-container">
                    <Bar v-if="developerCountChartData" :data="developerCountChartData" :options="barOptions" />
                  </div>
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card title="Top 10 开发者（平均分数）" :bordered="false" size="small">
                  <div class="chart-container">
                    <Bar v-if="developerScoreChartData" :data="developerScoreChartData" :options="barOptions" />
                  </div>
                </n-card>
              </n-grid-item>
            </n-grid>
          </n-grid-item>

          <n-grid-item>
            <n-grid :cols="2" :x-gap="20" responsive="screen">
              <n-grid-item>
                <n-card title="按星期分布" :bordered="false" size="small">
                  <div class="chart-container">
                    <Bar v-if="dayOfWeekChartData" :data="dayOfWeekChartData" :options="barOptions" />
                  </div>
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card title="按小时分布" :bordered="false" size="small">
                  <div class="chart-container">
                    <Bar v-if="hourChartData" :data="hourChartData" :options="barOptions" />
                  </div>
                </n-card>
              </n-grid-item>
            </n-grid>
          </n-grid-item>

          <n-grid-item>
            <n-card title="活跃分支 Top 10" :bordered="false" size="small">
              <div class="chart-container">
                <Bar v-if="branchChartData" :data="branchChartData" :options="horizontalBarOptions" />
              </div>
            </n-card>
          </n-grid-item>
        </n-grid>
      </n-spin>
    </n-space>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useMessage } from 'naive-ui'
import { Chart as ChartJS, ArcElement, LineElement, BarElement, PointElement, CategoryScale, LinearScale, Title, Tooltip, Legend, Filler } from 'chart.js'
import { Doughnut, Line, Bar } from 'vue-chartjs'
import { reviewApi } from '@/api/review'
import { RefreshOutline } from '@vicons/ionicons5'

ChartJS.register(ArcElement, LineElement, BarElement, PointElement, CategoryScale, LinearScale, Title, Tooltip, Legend, Filler)

const message = useMessage()
const loading = ref(false)
const dateRange = ref(30)
const trendInterval = ref('daily')

const dateRangeOptions = [
  { label: '最近7天', value: 7 },
  { label: '最近30天', value: 30 },
  { label: '最近90天', value: 90 },
  { label: '最近180天', value: 180 },
  { label: '最近365天', value: 365 }
]

const intervalOptions = [
  { label: '按天', value: 'daily' },
  { label: '按周', value: 'weekly' }
]

const overview = ref({
  total_reviews: 0,
  avg_score: 0,
  total_additions: 0,
  total_deletions: 0,
  active_projects: 0,
  active_authors: 0
})

const scoreDistribution = ref({ distribution: { excellent: 0, good: 0, medium: 0, poor: 0 }, total: 0 })
const reviewTypes = ref({ types: { mr: { count: 0, percentage: 0 }, push: { count: 0, percentage: 0 }, file: { count: 0, percentage: 0 } }, total: 0 })
const projectRankings = ref({ by_count: [], by_score: [] })
const developerRankings = ref({ by_count: [], by_score: [], by_code: [] })
const branchStats = ref({ by_activity: [] })
const timeAnalysis = ref({ by_hour: [], by_day: [] })
const trends = ref({ trend_data: [], type_stats: [] })

const formatNumber = (num) => {
  if (typeof num !== 'number' || isNaN(num)) return '0'
  return num.toLocaleString()
}

const loadAllData = async () => {
  loading.value = true
  try {
    const days = dateRange.value
    const limit = 10

    const [overviewData, scoreData, typesData, projectData, developerData, branchData, timeData, trendData] = await Promise.all([
      reviewApi.getStatistics({ dimension: 'overview', days }),
      reviewApi.getStatistics({ dimension: 'score_distribution', days }),
      reviewApi.getStatistics({ dimension: 'review_types', days }),
      reviewApi.getStatistics({ dimension: 'projects', days, limit }),
      reviewApi.getStatistics({ dimension: 'developers', days, limit }),
      reviewApi.getStatistics({ dimension: 'branches', days, limit }),
      reviewApi.getStatistics({ dimension: 'time', days }),
      reviewApi.getStatistics({ dimension: 'code_trends', days, interval: trendInterval.value })
    ])

    overview.value = overviewData.data
    scoreDistribution.value = scoreData.data
    reviewTypes.value = typesData.data
    projectRankings.value = projectData.data
    developerRankings.value = developerData.data
    branchStats.value = branchData.data
    timeAnalysis.value = timeData.data
    trends.value = trendData.data

    message.success('数据加载成功')
  } catch (error) {
    console.error('Failed to load statistics:', error)
    message.error('加载统计数据失败')
  } finally {
    loading.value = false
  }
}

const loadTrends = async () => {
  try {
    const trendData = await reviewApi.getStatistics({
      dimension: 'code_trends',
      days: dateRange.value,
      interval: trendInterval.value
    })
    trends.value = trendData.data
  } catch (error) {
    console.error('Failed to load trends:', error)
  }
}

const scoreChartData = computed(() => {
  const dist = scoreDistribution.value.distribution
  if (dist.excellent === 0 && dist.good === 0 && dist.medium === 0 && dist.poor === 0) return null

  return {
    labels: ['优秀 (80-100)', '良好 (60-80)', '中等 (40-60)', '较差 (0-40)'],
    datasets: [{
      data: [dist.excellent, dist.good, dist.medium, dist.poor],
      backgroundColor: ['#22C55E', '#F59E0B', '#F97316', '#EF4444'],
      borderWidth: 0
    }]
  }
})

const reviewTypeChartData = computed(() => {
  const types = reviewTypes.value.types
  if (types.mr.count === 0 && types.push.count === 0 && types.file.count === 0) return null

  return {
    labels: ['Merge Request', 'Push', 'File Review'],
    datasets: [{
      data: [types.mr.count, types.push.count, types.file.count],
      backgroundColor: ['#3B82F6', '#F97316', '#8B5CF6'],
      borderWidth: 0
    }]
  }
})

const projectCountChartData = computed(() => {
  const projects = projectRankings.value.by_count
  if (!projects || projects.length === 0) return null

  return {
    labels: projects.map(p => p.project_name?.substring(0, 15) || ''),
    datasets: [{
      label: '审查次数',
      data: projects.map(p => p.count),
      backgroundColor: '#F97316',
      borderWidth: 0
    }]
  }
})

const projectScoreChartData = computed(() => {
  const projects = projectRankings.value.by_score
  if (!projects || projects.length === 0) return null

  return {
    labels: projects.map(p => p.project_name?.substring(0, 15) || ''),
    datasets: [{
      label: '平均分数',
      data: projects.map(p => p.score?.toFixed(1) || 0),
      backgroundColor: '#22C55E',
      borderWidth: 0
    }]
  }
})

const developerCountChartData = computed(() => {
  const developers = developerRankings.value.by_count
  if (!developers || developers.length === 0) return null

  return {
    labels: developers.map(d => d.author?.substring(0, 10) || ''),
    datasets: [{
      label: '审查次数',
      data: developers.map(d => d.review_count),
      backgroundColor: '#3B82F6',
      borderWidth: 0
    }]
  }
})

const developerScoreChartData = computed(() => {
  const developers = developerRankings.value.by_score
  if (!developers || developers.length === 0) return null

  return {
    labels: developers.map(d => d.author?.substring(0, 10) || ''),
    datasets: [{
      label: '平均分数',
      data: developers.map(d => d.avg_score?.toFixed(1) || 0),
      backgroundColor: '#8B5CF6',
      borderWidth: 0
    }]
  }
})

const dayOfWeekChartData = computed(() => {
  const days = timeAnalysis.value.by_day
  if (!days || days.length === 0) return null

  return {
    labels: days.map(d => d.day),
    datasets: [{
      label: '审查次数',
      data: days.map(d => d.count),
      backgroundColor: '#06B6D4',
      borderWidth: 0
    }]
  }
})

const hourChartData = computed(() => {
  const hours = timeAnalysis.value.by_hour
  if (!hours || hours.length === 0) return null

  return {
    labels: hours.map((_, i) => `${i}:00`),
    datasets: [{
      label: '审查次数',
      data: hours.map(h => h.count),
      backgroundColor: '#EC4899',
      borderWidth: 0
    }]
  }
})

const branchChartData = computed(() => {
  const branches = branchStats.value.by_activity
  if (!branches || branches.length === 0) return null

  return {
    labels: branches.map(b => b.branch?.substring(0, 20) || ''),
    datasets: [{
      label: '审查次数',
      data: branches.map(b => b.review_count),
      backgroundColor: '#F59E0B',
      borderWidth: 0
    }]
  }
})

const trendChartData = computed(() => {
  const data = trends.value.data || trends.value.trend_data
  if (!data || data.length === 0) return null

  const labels = data.map(d => {
    if (typeof d.period === 'string') return d.period.substring(0, 10)
    return String(d.period)
  })

  return {
    labels,
    datasets: [
      {
        label: '代码增加',
        data: data.map(d => d.additions || 0),
        borderColor: '#22C55E',
        backgroundColor: 'rgba(34, 197, 94, 0.1)',
        fill: true,
        tension: 0.4
      },
      {
        label: '代码删除',
        data: data.map(d => d.deletions || 0),
        borderColor: '#EF4444',
        backgroundColor: 'rgba(239, 68, 68, 0.1)',
        fill: true,
        tension: 0.4
      },
      {
        label: '审查次数',
        data: data.map(d => d.count || 0),
        borderColor: '#3B82F6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        fill: true,
        tension: 0.4
      }
    ]
  }
})

const doughnutOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'right',
      labels: {
        padding: 20,
        usePointStyle: true
      }
    }
  }
}

const barOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false
    }
  },
  scales: {
    y: {
      beginAtZero: true
    }
  }
}

const horizontalBarOptions = {
  ...barOptions,
  indexAxis: 'y'
}

const lineOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'top',
      labels: {
        padding: 20,
        usePointStyle: true
      }
    }
  },
  scales: {
    y: {
      beginAtZero: true
    }
  }
}

onMounted(() => {
  loadAllData()
})
</script>

<style scoped>
.statistics-page {
  padding: 20px;
}

.stat-card {
  background: linear-gradient(135deg, #F97316 0%, #FB923C 100%);
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  color: white;
}

.stat-card:nth-child(2) {
  background: linear-gradient(135deg, #22C55E 0%, #4ADE80 100%);
}

.stat-card:nth-child(3) {
  background: linear-gradient(135deg, #3B82F6 0%, #60A5FA 100%);
}

.stat-card:nth-child(4) {
  background: linear-gradient(135deg, #EF4444 0%, #F87171 100%);
}

.stat-card:nth-child(5) {
  background: linear-gradient(135deg, #8B5CF6 0%, #A78BFA 100%);
}

.stat-card:nth-child(6) {
  background: linear-gradient(135deg, #06B6D4 0%, #22D3EE 100%);
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 13px;
  opacity: 0.9;
}

.chart-container {
  height: 280px;
  padding: 10px;
}

.chart-container.large {
  height: 350px;
}

@media (max-width: 768px) {
  .chart-container {
    height: 240px;
  }

  .chart-container.large {
    height: 300px;
  }
}
</style>
