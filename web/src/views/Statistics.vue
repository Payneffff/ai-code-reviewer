<template>
  <div class="statistics-page">
    <n-card :bordered="false">
      <!-- Tab 切换 -->
      <n-tabs v-model:value="activeTab" type="line" animated>
        <n-tab-pane name="basic" tab="基础统计">
          <div class="page-header">
            <n-space>
              <n-select
                v-model:value="dateRange"
                :options="dateRangeOptions"
                style="width: 140px"
                @update:value="loadBasicData"
              />
              <n-button :loading="loading" @click="loadBasicData">刷新</n-button>
            </n-space>
          </div>

          <n-spin :show="loading">
            <n-space vertical :size="16">
              <div class="stats-row">
                <div class="stat-card orange">
                  <div class="stat-value">{{ formatNumber(overview.total_reviews) }}</div>
                  <div class="stat-label">总审查</div>
                </div>
                <div class="stat-card green">
                  <div class="stat-value">
                    {{ overview.avg_score?.toFixed(1) || '0.0' }}
                  </div>
                  <div class="stat-label">平均分</div>
                </div>
                <div class="stat-card blue">
                  <div class="stat-value">
                    {{ formatNumber(overview.total_additions) }}
                  </div>
                  <div class="stat-label">代码增加</div>
                </div>
                <div class="stat-card red">
                  <div class="stat-value">
                    {{ formatNumber(overview.total_deletions) }}
                  </div>
                  <div class="stat-label">代码删除</div>
                </div>
              </div>

              <n-grid :cols="2" :x-gap="16" responsive="screen">
                <n-grid-item>
                  <n-card title="分数分布" :bordered="false" size="small">
                    <div class="chart-container">
                      <Doughnut v-if="scoreChartData" :data="scoreChartData" :options="doughnutOptions" />
                    </div>
                  </n-card>
                </n-grid-item>
                <n-grid-item>
                  <n-card title="审查类型" :bordered="false" size="small">
                    <div class="chart-container">
                      <Doughnut
                        v-if="reviewTypeChartData"
                        :data="reviewTypeChartData"
                        :options="doughnutOptions"
                      />
                    </div>
                  </n-card>
                </n-grid-item>
              </n-grid>

              <n-card title="代码趋势" :bordered="false" size="small">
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
                  <Line v-if="trendChartData" :data="trendChartData" :options="lineOptions" />
                </div>
              </n-card>

              <n-card title="Top 项目" :bordered="false" size="small">
                <div class="chart-container">
                  <Bar v-if="projectChartData" :data="projectChartData" :options="barOptions" />
                </div>
              </n-card>
            </n-space>
          </n-spin>
        </n-tab-pane>

        <n-tab-pane name="quality" tab="质量分析">
          <QualityDashboard />
        </n-tab-pane>
      </n-tabs>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useMessage } from 'naive-ui'
import { formatNumber } from '@/utils/format'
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
import QualityDashboard from '@/components/QualityDashboard.vue'

ChartJS.register(
  ArcElement,
  LineElement,
  BarElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend,
  Filler
)

const message = useMessage()
const activeTab = ref('basic')
const loading = ref(false)
const dateRange = ref(30)
const trendInterval = ref('daily')

const dateRangeOptions = [
  { label: '近7天', value: 7 },
  { label: '近30天', value: 30 },
  { label: '近90天', value: 90 }
]

const intervalOptions = [
  { label: '按天', value: 'daily' },
  { label: '按周', value: 'weekly' }
]

const overview = ref({ total_reviews: 0, avg_score: 0, total_additions: 0, total_deletions: 0 })
const scoreDistribution = ref({ distribution: { excellent: 0, good: 0, medium: 0, poor: 0 } })
const reviewTypes = ref({ types: { mr: { count: 0 }, push: { count: 0 }, file: { count: 0 } } })
const projectRankings = ref({ by_count: [] })
const trends = ref({ data: [] })

const loadBasicData = async () => {
  loading.value = true
  try {
    const [overviewData, scoreData, typesData, projectData, trendData] = await Promise.all([
      reviewApi.getStatistics({ dimension: 'overview', days: dateRange.value }),
      reviewApi.getStatistics({ dimension: 'score_distribution', days: dateRange.value }),
      reviewApi.getStatistics({ dimension: 'review_types', days: dateRange.value }),
      reviewApi.getStatistics({ dimension: 'projects', days: dateRange.value, limit: 10 }),
      reviewApi.getStatistics({
        dimension: 'code_trends',
        days: dateRange.value,
        interval: trendInterval.value
      })
    ])
    overview.value = overviewData.data
    scoreDistribution.value = scoreData.data
    reviewTypes.value = typesData.data
    projectRankings.value = projectData.data
    trends.value = trendData.data
    message.success('加载成功')
  } catch (error) {
    message.error('加载失败')
  } finally {
    loading.value = false
  }
}

const loadTrends = async () => {
  try {
    const data = await reviewApi.getStatistics({
      dimension: 'code_trends',
      days: dateRange.value,
      interval: trendInterval.value
    })
    trends.value = data.data
  } catch (error) {
    console.error('加载趋势失败')
  }
}

const scoreChartData = computed(() => {
  const d = scoreDistribution.value.distribution
  if (d.excellent === 0 && d.good === 0 && d.medium === 0 && d.poor === 0) return null
  return {
    labels: ['优秀(80+)', '良好(60-80)', '中等(40-60)', '较差(<40)'],
    datasets: [
      {
        data: [d.excellent, d.good, d.medium, d.poor],
        backgroundColor: ['#22C55E', '#F59E0B', '#F97316', '#EF4444'],
        borderWidth: 0
      }
    ]
  }
})

const reviewTypeChartData = computed(() => {
  const t = reviewTypes.value.types
  const total = t.mr.count + t.push.count + t.file.count
  if (total === 0) return null
  return {
    labels: ['MR', 'Push', 'File'],
    datasets: [
      {
        data: [t.mr.count, t.push.count, t.file.count],
        backgroundColor: ['#3B82F6', '#F97316', '#8B5CF6'],
        borderWidth: 0
      }
    ]
  }
})

const projectChartData = computed(() => {
  const projects = projectRankings.value.by_count
  if (!projects || projects.length === 0) return null
  return {
    labels: projects.map(p => p.project_name?.substring(0, 15) || ''),
    datasets: [
      {
        label: '审查次数',
        data: projects.map(p => p.count),
        backgroundColor: '#F97316',
        borderWidth: 0
      }
    ]
  }
})

const trendChartData = computed(() => {
  const data = trends.value.data || []
  if (data.length === 0) return null
  return {
    labels: data.map(d =>
      typeof d.period === 'string' ? d.period.substring(0, 10) : String(d.period)
    ),
    datasets: [
      {
        label: '增加',
        data: data.map(d => d.additions || 0),
        borderColor: '#22C55E',
        backgroundColor: 'rgba(34,197,94,0.1)',
        fill: true,
        tension: 0.4
      },
      {
        label: '删除',
        data: data.map(d => d.deletions || 0),
        borderColor: '#EF4444',
        backgroundColor: 'rgba(239,68,68,0.1)',
        fill: true,
        tension: 0.4
      }
    ]
  }
})

const doughnutOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { position: 'right', labels: { padding: 15, usePointStyle: true } } }
}
const barOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: { y: { beginAtZero: true } }
}
const lineOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { position: 'top', labels: { padding: 15, usePointStyle: true } } },
  scales: { y: { beginAtZero: true } }
}

onMounted(loadBasicData)
</script>

<style scoped>
.statistics-page {
  padding: 0;
}
.page-header {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 16px;
}
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}
.stat-card {
  padding: 16px;
  border-radius: 10px;
  text-align: center;
  color: white;
}
.stat-card.orange {
  background: linear-gradient(135deg, #f97316, #fb923c);
}
.stat-card.green {
  background: linear-gradient(135deg, #22c55e, #4ade80);
}
.stat-card.blue {
  background: linear-gradient(135deg, #3b82f6, #60a5fa);
}
.stat-card.red {
  background: linear-gradient(135deg, #ef4444, #f87171);
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
}
.stat-label {
  font-size: 12px;
  opacity: 0.9;
  margin-top: 2px;
}
.chart-container {
  height: 240px;
}
.chart-container.large {
  height: 280px;
}
@media (max-width: 768px) {
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
  .chart-container {
    height: 200px;
  }
}
</style>
