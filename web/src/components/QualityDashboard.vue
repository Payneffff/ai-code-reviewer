<!--
质量仪表盘组件
质量分析系统 - 数据洞察与质量分析
-->

<template>
  <div class="quality-dashboard">
    <n-spin :show="internalLoading || loading" description="加载中...">
      <!-- 项目筛选和时间范围选择器 -->
      <n-card class="mb-3" :bordered="false">
        <n-space :size="12" align="center">
          <n-text depth="3">项目:</n-text>
          <n-select
            v-model:value="selectedProjectId"
            clearable
            placeholder="全部项目"
            style="width: 200px"
            :options="projectOptions"
            :loading="projectsLoading"
            @update:value="handleProjectChange"
          />
          <n-divider vertical />
          <n-text depth="3">时间范围:</n-text>
          <n-button-group size="small">
            <n-button
              v-for="range in timeRangeOptions"
              :key="range.value"
              :type="selectedTimeRange === range.value ? 'primary' : 'default'"
              @click="handleTimeRangeChange(range.value)"
            >
              {{ range.label }}
            </n-button>
          </n-button-group>
        </n-space>
      </n-card>

      <!-- 关键指标卡片 -->
      <n-grid :cols="24" :x-gap="16" class="mb-4">
        <n-gi :span="6">
          <n-card hoverable class="metric-card">
            <n-statistic label="质量评分" :value="qualityScore" :precision="1">
              <template #suffix>
                <span class="score-suffix">/ 100</span>
              </template>
            </n-statistic>
            <div class="metric-footer">
              <n-icon :component="TrendingUpOutline" :size="16" />
              <span v-if="qualityTrend > 0" class="trend-up">+{{ qualityTrend }}% ⬆️</span>
              <span v-else-if="qualityTrend < 0" class="trend-down">{{ qualityTrend }}% ⬇️</span>
              <span v-else class="trend-stable">- 0%</span>
            </div>
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card hoverable class="metric-card">
            <n-statistic label="问题总数" :value="stats.total_issues" />
            <div class="metric-footer">
              <n-icon :component="DocumentOutline" :size="16" />
              <span>近{{ timeRange }}天</span>
            </div>
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card hoverable class="metric-card">
            <n-statistic label="误报率" :value="stats.false_positive_rate">
              <template #suffix> % </template>
            </n-statistic>
            <n-progress
              type="line"
              :percentage="stats.false_positive_rate"
              :color="getFalsePositiveRateColor(stats.false_positive_rate)"
              :height="8"
              :show-indicator="false"
            />
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card hoverable class="metric-card">
            <n-statistic label="审查覆盖率" :value="coverageRate">
              <template #suffix> % </template>
            </n-statistic>
            <div class="metric-footer">
              <n-icon :component="CheckmarkCircleOutline" :size="16" />
              <span>{{ coverageStatus }}</span>
            </div>
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card hoverable class="metric-card">
            <n-statistic label="严重问题数" :value="stats.critical_count || 0">
              <template #suffix>
                <span class="score-suffix">个</span>
              </template>
            </n-statistic>
            <div class="metric-footer">
              <n-icon :component="DocumentOutline" :size="16" />
              <span>需重点关注</span>
            </div>
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card hoverable class="metric-card">
            <n-statistic label="平均修复率" :value="fixRate">
              <template #suffix> % </template>
            </n-statistic>
            <div class="metric-footer">
              <n-icon :component="TrendingUpOutline" :size="16" />
              <span
                :class="fixRate >= 80 ? 'trend-up' : fixRate >= 50 ? 'trend-stable' : 'trend-down'"
              >
                {{ fixRate >= 80 ? '优秀' : fixRate >= 50 ? '良好' : '需改进' }}
              </span>
            </div>
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 图表区域 -->
      <n-grid :cols="24" :x-gap="16" class="mb-4">
        <!-- 问题分布环形图 -->
        <n-gi :span="8">
          <n-card hoverable>
            <template #header>
              <span class="card-header">🎯 问题分布</span>
            </template>
            <div class="chart-wrapper">
              <canvas ref="doughnutChartRef" class="chart-container" />
            </div>
            <div class="chart-legend">
              <n-space justify="center" :size="8">
                <div
                  v-for="(item, index) in issueTypeLegend"
                  :key="index"
                  class="legend-item"
                >
                  <span class="legend-color" :style="{ backgroundColor: item.color }"></span>
                  <span class="legend-label">{{ item.label }}: {{ item.count }}</span>
                </div>
              </n-space>
            </div>
          </n-card>
        </n-gi>

        <!-- 问题分布雷达图 -->
        <n-gi :span="8">
          <n-card hoverable>
            <template #header>
              <span class="card-header">📊 问题类型雷达</span>
            </template>
            <div class="chart-wrapper">
              <canvas ref="radarChartRef" class="chart-container" />
            </div>
          </n-card>
        </n-gi>

        <!-- 严重程度分布柱状图 -->
        <n-gi :span="8">
          <n-card hoverable>
            <template #header>
              <span class="card-header">📈 严重程度分布</span>
            </template>
            <div class="chart-wrapper">
              <canvas ref="severityChartRef" class="chart-container" />
            </div>
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 趋势图 -->
      <n-grid :cols="24" class="mb-4">
        <n-gi :span="24">
          <n-card hoverable>
            <template #header>
              <span class="card-header">📉 问题趋势</span>
            </template>
            <div class="chart-wrapper trend-wrapper">
              <canvas ref="trendChartRef" class="chart-container" />
            </div>
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 团队效能排行 -->
      <n-grid :cols="24" :x-gap="16" class="mb-4">
        <n-gi :span="12">
          <n-card hoverable>
            <template #header>
              <span class="card-header">👥 团队效能 Top 10</span>
            </template>

            <n-data-table
              :columns="teamColumns"
              :data="teamMetrics"
              :striped="true"
              :bordered="false"
              :max-height="300"
              :pagination="{ pageSize: 5 }"
            />
          </n-card>
        </n-gi>

        <!-- Top 问题文件 -->
        <n-gi :span="12">
          <n-card hoverable>
            <template #header>
              <span class="card-header">📁 Top 问题文件</span>
            </template>

            <n-empty v-if="topFiles.length === 0" description="暂无数据" size="small" />

            <n-data-table
              v-else
              :columns="fileColumns"
              :data="topFiles"
              :striped="true"
              :bordered="false"
              :max-height="300"
              :pagination="{ pageSize: 5 }"
            />
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 质量预警 -->
      <n-grid :cols="24" class="mt-4">
        <n-gi :span="24">
          <n-card hoverable>
            <template #header>
              <span class="card-header">🚨 质量预警</span>
            </template>

            <n-empty v-if="alerts.length === 0" description="暂无预警" size="100" />

            <n-space v-else vertical :size="12">
              <n-alert
                v-for="(alert, index) in alerts"
                :key="index"
                :type="
                  alert.level === 'critical'
                    ? 'error'
                    : alert.level === 'warning'
                      ? 'warning'
                      : 'info'
                "
                :title="alert.title"
              >
                {{ alert.description }}
              </n-alert>
            </n-space>
          </n-card>
        </n-gi>
      </n-grid>
    </n-spin>
  </div>
</template>

<script setup>
import { ref, reactive, computed, h, watch, onUnmounted, onMounted } from 'vue'
import { useMessage } from 'naive-ui'
import { NProgress, NTag } from 'naive-ui'
import Chart from 'chart.js/auto'
import { TrendingUpOutline, DocumentOutline, CheckmarkCircleOutline } from '@vicons/ionicons5'
import { qualityApi } from '@/api/quality'
import { projectApi } from '@/api/projects'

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

// 内部loading状态
const internalLoading = ref(false)

// 项目筛选
const selectedProjectId = ref(null)
const projects = ref([])
const projectsLoading = ref(false)

const projectOptions = computed(() => [
  { label: '全部项目', value: null },
  ...projects.value.map(p => ({ label: p.name, value: p.id }))
])

// 时间范围选择
const selectedTimeRange = ref(30)

const timeRangeOptions = [
  { label: '近7天', value: 7 },
  { label: '近30天', value: 30 },
  { label: '近90天', value: 90 }
]

// 响应式数据
const timeRange = computed(() => String(selectedTimeRange.value))

const qualityScore = ref(0)
const qualityTrend = ref(0)
const coverageRate = ref(0)
const fixRate = ref(0)

const coverageStatus = computed(() => {
  if (coverageRate.value >= 90) return '优秀'
  if (coverageRate.value >= 70) return '良好'
  return '需改进'
})

const stats = reactive({
  total_issues: 0,
  critical_count: 0,
  by_type: {},
  by_severity: {},
  false_positive_rate: 0,
  fix_rate: 0
})

const teamMetrics = ref([])
const topFiles = ref([])
const alerts = ref([])

// 问题类型图例
const issueTypeLegend = computed(() => {
  const typeMapping = {
    security: { color: '#22C55E', label: '安全' },
    bug: { color: '#F59E0B', label: 'Bug' },
    performance: { color: '#E0A20F', label: '性能' },
    code_smell: { color: '#909399', label: '代码异味' },
    best_practice: { color: '#3B82F6', label: '最佳实践' }
  }

  return Object.entries(stats.by_type || {}).map(([key, value]) => ({
    color: typeMapping[key]?.color || '#909399',
    label: typeMapping[key]?.label || key,
    count: value
  }))
})

// 图表数据和引用
const radarChartRef = ref()
const trendChartRef = ref()
const doughnutChartRef = ref()
const severityChartRef = ref()
const radarChart = ref(null)
const trendChart = ref(null)
const doughnutChart = ref(null)
const severityChart = ref(null)
const trendData = ref({
  dates: [],
  series: {}
})

// 团队效能表格列定义
const teamColumns = [
  { title: '成员', key: 'author', width: 120 },
  { title: '提交次数', key: 'commit_count', width: 100, sortable: true },
  {
    title: '平均分',
    key: 'avg_score',
    width: 100,
    sortable: true,
    render: row => {
      return h(NTag, { type: getScoreType(row.avg_score) }, { default: () => row.avg_score })
    }
  },
  { title: '新增行数', key: 'total_additions', width: 120, sortable: true },
  { title: '删除行数', key: 'total_deletions', width: 120, sortable: true },
  { title: '总变更', key: 'total_changes', width: 120, sortable: true },
  {
    title: '修复率',
    key: 'fixRate',
    width: 120,
    render: row => {
      const rate = calculateFixRate(row)
      return h(NProgress, {
        type: 'line',
        percentage: rate,
        color: getFixRateColor(rate),
        height: 8,
        showIndicator: false
      })
    }
  }
]

// Top 问题文件表格列定义
const fileColumns = [
  { title: '文件', key: 'file_path', width: 200, ellipsis: { tooltip: true } },
  { title: '问题数', key: 'issue_count', width: 100, sortable: true },
  {
    title: '严重率',
    key: 'critical_rate',
    width: 100,
    render: row => `${((row.critical_count / row.issue_count) * 100).toFixed(1)}%`
  },
  {
    title: '风险等级',
    key: 'risk_level',
    width: 100,
    render: row => {
      const level = getRiskLevel(row.issue_count, row.critical_count)
      return h(NTag, { type: level.type, size: 'small' }, { default: () => level.label })
    }
  }
]

// 获取风险等级
const getRiskLevel = (issueCount, criticalCount) => {
  if (criticalCount >= 5 || issueCount >= 20) return { type: 'error', label: '高风险' }
  if (criticalCount >= 3 || issueCount >= 10) return { type: 'warning', label: '中风险' }
  return { type: 'default', label: '低风险' }
}

// 初始化环形图（问题分布）
const initDoughnutChart = () => {
  if (!doughnutChartRef.value) return

  if (doughnutChart.value) {
    doughnutChart.value.destroy()
  }

  const ctx = doughnutChartRef.value.getContext('2d')
  const labels = Object.keys(stats.by_type || {})
  const data = Object.values(stats.by_type || {})

  if (labels.length === 0) return

  const colorMap = {
    security: '#22C55E',
    bug: '#F59E0B',
    performance: '#E0A20F',
    code_smell: '#909399',
    best_practice: '#3B82F6'
  }

  doughnutChart.value = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels.map(key => {
        const typeMapping = {
          security: '安全',
          bug: 'Bug',
          performance: '性能',
          code_smell: '代码异味',
          best_practice: '最佳实践'
        }
        return typeMapping[key] || key
      }),
      datasets: [
        {
          data: data,
          backgroundColor: labels.map(key => colorMap[key] || '#909399'),
          borderWidth: 2,
          borderColor: '#fff'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false
        }
      }
    }
  })
}

// 初始化雷达图
const initRadarChart = () => {
  if (!radarChartRef.value) return

  // 如果已存在图表实例，先销毁
  if (radarChart.value) {
    radarChart.value.destroy()
  }

  const ctx = radarChartRef.value.getContext('2d')
  const data = [
    stats.by_type.security || 0,
    stats.by_type.bug || 0,
    stats.by_type.performance || 0,
    stats.by_type.code_smell || 0,
    stats.by_type.best_practice || 0
  ]

  radarChart.value = new Chart(ctx, {
    type: 'radar',
    data: {
      labels: ['安全', 'Bug', '性能', '代码异味', '最佳实践'],
      datasets: [
        {
          label: '问题数量',
          data: data,
          backgroundColor: 'rgba(64, 158, 255, 0.3)',
          borderColor: 'rgba(64, 158, 255, 1)',
          borderWidth: 2,
          pointBackgroundColor: 'rgba(64, 158, 255, 1)',
          pointBorderColor: '#fff',
          pointHoverBackgroundColor: '#fff',
          pointHoverBorderColor: 'rgba(64, 158, 255, 1)'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          beginAtZero: true,
          ticks: {
            stepSize: 1
          }
        }
      },
      plugins: {
        legend: {
          display: false
        }
      }
    }
  })
}

// 初始化严重程度柱状图
const initSeverityChart = () => {
  if (!severityChartRef.value) return

  if (severityChart.value) {
    severityChart.value.destroy()
  }

  const ctx = severityChartRef.value.getContext('2d')
  const labels = Object.keys(stats.by_severity || {})
  const data = Object.values(stats.by_severity || {})

  if (labels.length === 0) return

  const severityMapping = {
    critical: '严重',
    high: '高',
    medium: '中',
    low: '低',
    info: '提示'
  }

  const colorMap = {
    critical: '#d03050',
    high: '#f0a020',
    medium: '#2080f0',
    low: '#18a058',
    info: '#909399'
  }

  severityChart.value = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels.map(key => severityMapping[key] || key),
      datasets: [
        {
          data: data,
          backgroundColor: labels.map(key => colorMap[key] || '#909399'),
          borderWidth: 0
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            stepSize: 1
          }
        }
      }
    }
  })
}

// 初始化趋势图
const initTrendChart = () => {
  if (!trendChartRef.value) return

  // 如果已存在图表实例，先销毁
  if (trendChart.value) {
    trendChart.value.destroy()
  }

  const ctx = trendChartRef.value.getContext('2d')
  const dates = trendData.value.dates.length > 0 ? trendData.value.dates : ['暂无数据']
  const seriesData = trendData.value.series

  trendChart.value = new Chart(ctx, {
    type: 'line',
    data: {
      labels: dates,
      datasets: [
        {
          label: '严重',
          data: seriesData.critical || [],
          borderColor: '#d03050',
          backgroundColor: 'rgba(208, 48, 80, 0.1)',
          tension: 0.4,
          fill: true
        },
        {
          label: '高',
          data: seriesData.high || [],
          borderColor: '#f0a020',
          backgroundColor: 'rgba(240, 160, 32, 0.1)',
          tension: 0.4,
          fill: true
        },
        {
          label: '中',
          data: seriesData.medium || [],
          borderColor: '#2080f0',
          backgroundColor: 'rgba(32, 128, 240, 0.1)',
          tension: 0.4,
          fill: true
        },
        {
          label: '低',
          data: seriesData.low || [],
          borderColor: '#18a058',
          backgroundColor: 'rgba(24, 160, 88, 0.1)',
          tension: 0.4,
          fill: true
        },
        {
          label: '提示',
          data: seriesData.info || [],
          borderColor: '#909399',
          backgroundColor: 'rgba(144, 147, 153, 0.1)',
          tension: 0.4,
          fill: true
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false
      },
      scales: {
        x: {
          grid: {
            display: false
          }
        },
        y: {
          beginAtZero: true,
          ticks: {
            stepSize: 1
          }
        }
      },
      plugins: {
        legend: {
          position: 'top',
          labels: {
            usePointStyle: true,
            padding: 15
          }
        }
      }
    }
  })
}

// 组件卸载时销毁图表实例
onUnmounted(() => {
  if (radarChart.value) {
    radarChart.value.destroy()
    radarChart.value = null
  }
  if (trendChart.value) {
    trendChart.value.destroy()
    trendChart.value = null
  }
  if (doughnutChart.value) {
    doughnutChart.value.destroy()
    doughnutChart.value = null
  }
  if (severityChart.value) {
    severityChart.value.destroy()
    severityChart.value = null
  }
})

// 加载质量概览数据
const loadQualitySummary = async () => {
  try {
    const days = parseInt(timeRange.value)
    const params = { days }

    // 如果选择了项目，添加项目ID参数
    if (selectedProjectId.value) {
      params.project_id = selectedProjectId.value
    }

    const response = await qualityApi.getSummary(params)

    // 统一格式：检查 status 而不是 success
    if (response.status === 'SUCCESS') {
      const data = response.data

      qualityScore.value = data.quality_score || 0
      qualityTrend.value = data.trend_rate || 0
      coverageRate.value = data.coverage_rate || 0

      stats.total_issues = data.total_issues || 0
      stats.by_type = data.by_type || {}
      stats.by_severity = data.by_severity || {}
      stats.false_positive_rate = data.false_positive_rate || 0
    }
  } catch (error) {
    console.error('Failed to load quality summary:', error)
  }
}

// 加载项目列表
const loadProjects = async () => {
  projectsLoading.value = true
  try {
    const response = await projectApi.list({ page: 1, page_size: 100 })
    if (response.data) {
      projects.value = response.data || []
    }
  } catch (error) {
    console.error('Failed to load projects:', error)
    message.error('加载项目列表失败')
  } finally {
    projectsLoading.value = false
  }
}

// 处理项目变更
const handleProjectChange = () => {
  loadAllData()
}

// 处理时间范围变更
const handleTimeRangeChange = (range) => {
  selectedTimeRange.value = range
  loadAllData()
}

// 加载团队效能数据
const loadTeamMetrics = async () => {
  try {
    const days = parseInt(timeRange.value)
    const response = await qualityApi.getTeamMetrics({ days, limit: 10 })

    // 统一格式：检查 status 而不是 success
    if (response.status === 'SUCCESS') {
      teamMetrics.value = response.data || []
    }
  } catch (error) {
    console.error('Failed to load team metrics:', error)
  }
}

// 加载预警数据
const loadAlerts = async () => {
  try {
    const response = await qualityApi.getAlerts({})

    // 统一格式：检查 status 而不是 success
    if (response.status === 'SUCCESS') {
      alerts.value = response.data || []
    }
  } catch (error) {
    console.error('Failed to load alerts:', error)
  }
}

// 加载 Top 问题文件数据
const loadTopFiles = async () => {
  try {
    const days = parseInt(timeRange.value)
    const response = await qualityApi.getTopFiles({ days, limit: 10 })

    if (response.status === 'SUCCESS') {
      topFiles.value = response.data || []
    }
  } catch (error) {
    console.error('Failed to load top files:', error)
    // 如果 API 不支持，使用空数组
    topFiles.value = []
  }
}

// 加载趋势数据
const loadTrendData = async () => {
  try {
    const days = parseInt(timeRange.value)
    const response = await qualityApi.getTrends({ days })

    // 统一格式：检查 status 而不是 success
    if (response.status === 'SUCCESS') {
      const data = response.data
      trendData.value = {
        dates: data.historical?.dates || [],
        series: data.historical?.series || {}
      }
    }
  } catch (error) {
    console.error('Failed to load trend data:', error)
  }
}

// 加载所有数据
const loadAllData = async () => {
  internalLoading.value = true
  try {
    await Promise.all([
      loadQualitySummary(),
      loadTeamMetrics(),
      loadAlerts(),
      loadTrendData(),
      loadTopFiles()
    ])

    // 更新修复率
    fixRate.value = stats.fix_rate || 0

    // 数据加载完成后初始化图表
    setTimeout(() => {
      initDoughnutChart()
      initRadarChart()
      initSeverityChart()
      initTrendChart()
    }, 100)
  } catch (error) {
    message.error('数据加载失败')
    console.error(error)
  } finally {
    internalLoading.value = false
  }
}

const getScoreType = score => {
  if (score >= 90) return 'success'
  if (score >= 80) return 'default'
  if (score >= 70) return 'warning'
  return 'error'
}

const calculateFixRate = row => {
  return Math.round(row.avg_score * 0.8)
}

const getFixRateColor = rate => {
  if (rate >= 80) return '#18a058'
  if (rate >= 60) return '#f0a020'
  return '#d03050'
}

const getFalsePositiveRateColor = rate => {
  if (rate <= 10) return '#18a058'
  if (rate <= 20) return '#f0a020'
  return '#d03050'
}

// 监听 dateRange 变化
watch(
  () => props.dateRange,
  () => {
    loadAllData()
  },
  { immediate: true }
)

// 组件挂载时加载项目列表
onMounted(() => {
  loadProjects()
})
</script>

<style scoped>
.quality-dashboard {
  padding: 20px;
}

.mb-3 {
  margin-bottom: 12px;
}

.title-section h3 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.metric-card {
  position: relative;
}

.metric-footer {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #eee;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #909399;
}

.score-suffix {
  font-size: 14px;
  color: #909399;
}

.trend-up {
  color: #18a058;
  font-weight: 600;
}

.trend-down {
  color: #d03050;
  font-weight: 600;
}

.trend-stable {
  color: #909399;
}

.card-header {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.chart-wrapper {
  position: relative;
  width: 100%;
  height: 280px;
}

.trend-wrapper {
  height: 320px;
}

.chart-container {
  position: relative;
  width: 100%;
  height: 100%;
}

.chart-legend {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 4px;
  background-color: #f9f9f9;
}

.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  flex-shrink: 0;
}

.legend-label {
  color: #606266;
  font-weight: 500;
}

.text-right {
  text-align: right;
}

.mb-4 {
  margin-bottom: 16px;
}

.mt-4 {
  margin-top: 16px;
}
</style>
