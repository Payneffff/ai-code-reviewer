<!--
质量仪表盘组件
Phase 3 - 数据洞察与质量分析
-->

<template>
  <div class="quality-dashboard">
    <n-spin
      :show="loading"
      description="加载中..."
    >
      <!-- 时间范围选择器 -->
      <n-card
        class="mb-4"
        :bordered="false"
      >
        <n-space
          justify="space-between"
          align="center"
        >
          <div class="title-section">
            <h3>📊 质量仪表盘</h3>
          </div>
          <n-radio-group
            v-model:value="timeRange"
            @update:value="handleTimeRangeChange"
          >
            <n-radio-button value="7">
              近7天
            </n-radio-button>
            <n-radio-button value="30">
              近30天
            </n-radio-button>
            <n-radio-button value="90">
              近90天
            </n-radio-button>
          </n-radio-group>
        </n-space>
      </n-card>

      <!-- 关键指标卡片 -->
      <n-grid
        :cols="24"
        :x-gap="16"
        class="mb-4"
      >
        <n-gi :span="6">
          <n-card
            hoverable
            class="metric-card"
          >
            <n-statistic
              label="质量评分"
              :value="qualityScore"
              :precision="1"
            >
              <template #suffix>
                <span class="score-suffix">/ 100</span>
              </template>
            </n-statistic>
            <div class="metric-footer">
              <n-icon
                :component="TrendingUpOutline"
                :size="16"
              />
              <span
                v-if="qualityTrend > 0"
                class="trend-up"
              >+{{ qualityTrend }}% ⬆️</span>
              <span
                v-else-if="qualityTrend < 0"
                class="trend-down"
              >{{ qualityTrend }}% ⬇️</span>
              <span
                v-else
                class="trend-stable"
              >- 0%</span>
            </div>
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card
            hoverable
            class="metric-card"
          >
            <n-statistic
              label="问题总数"
              :value="stats.total_issues"
            />
            <div class="metric-footer">
              <n-icon
                :component="DocumentOutline"
                :size="16"
              />
              <span>近{{ timeRange }}天</span>
            </div>
          </n-card>
        </n-gi>

        <n-gi :span="6">
          <n-card
            hoverable
            class="metric-card"
          >
            <n-statistic
              label="误报率"
              :value="stats.false_positive_rate"
            >
              <template #suffix>
                %
              </template>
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
          <n-card
            hoverable
            class="metric-card"
          >
            <n-statistic
              label="审查覆盖率"
              :value="coverageRate"
            >
              <template #suffix>
                %
              </template>
            </n-statistic>
            <div class="metric-footer">
              <n-icon
                :component="CheckmarkCircleOutline"
                :size="16"
              />
              <span>{{ coverageStatus }}</span>
            </div>
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 图表区域 -->
      <n-grid
        :cols="24"
        :x-gap="16"
        class="mb-4"
      >
        <!-- 问题分布雷达图 -->
        <n-gi :span="12">
          <n-card hoverable>
            <template #header>
              <span class="card-header">🎯 问题类型分布</span>
            </template>
            <div
              ref="radarChartRef"
              class="chart-container"
              style="height: 300px"
            />
          </n-card>
        </n-gi>

        <!-- 严重程度趋势图 -->
        <n-gi :span="12">
          <n-card hoverable>
            <template #header>
              <span class="card-header">📈 严重程度趋势</span>
            </template>
            <div
              ref="trendChartRef"
              class="chart-container"
              style="height: 300px"
            />
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 团队效能排行 -->
      <n-grid
        :cols="24"
        class="mb-4"
      >
        <n-gi :span="24">
          <n-card hoverable>
            <template #header>
              <span class="card-header">👥 团队效能 Top 10</span>
            </template>

            <n-data-table
              :columns="teamColumns"
              :data="teamMetrics"
              :striped="true"
              :bordered="false"
            />
          </n-card>
        </n-gi>
      </n-grid>

      <!-- 质量预警 -->
      <n-grid
        :cols="24"
        class="mt-4"
      >
        <n-gi :span="24">
          <n-card hoverable>
            <template #header>
              <span class="card-header">🚨 质量预警</span>
            </template>

            <n-empty
              v-if="alerts.length === 0"
              description="暂无预警"
              :size="100"
            />

            <n-space
              v-else
              vertical
              :size="12"
            >
              <n-alert
                v-for="(alert, index) in alerts"
                :key="index"
                :type="alert.level === 'critical' ? 'error' : alert.level === 'warning' ? 'warning' : 'info'"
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
import { ref, reactive, onMounted, computed, h } from 'vue'
import { useMessage } from 'naive-ui'
import { NTag, NProgress } from 'naive-ui'
import * as echarts from 'echarts'
import {
  TrendingUpOutline,
  DocumentOutline,
  CheckmarkCircleOutline
} from '@vicons/ionicons5'
import { qualityApi } from '@/api/quality'

const message = useMessage()

// 响应式数据
const timeRange = ref('30')
const loading = ref(false)

const qualityScore = ref(0)
const qualityTrend = ref(0)
const coverageRate = ref(0)

const coverageStatus = computed(() => {
  if (coverageRate.value >= 90) return '优秀'
  if (coverageRate.value >= 70) return '良好'
  return '需改进'
})

const stats = reactive({
  total_issues: 0,
  by_type: {},
  by_severity: {},
  false_positive_rate: 0
})

const teamMetrics = ref([])
const alerts = ref([])

// 图表数据和引用
const radarChartRef = ref()
const trendChartRef = ref()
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
    render: (row) => {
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
    render: (row) => {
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

// 初始化雷达图
const initRadarChart = () => {
  if (!radarChartRef.value) return

  const chart = echarts.init(radarChartRef.value)

  const maxValues = {
    security: Math.max(stats.by_type.security || 0, 50),
    bug: Math.max(stats.by_type.bug || 0, 100),
    performance: Math.max(stats.by_type.performance || 0, 50),
    code_smell: Math.max(stats.by_type.code_smell || 0, 100),
    best_practice: Math.max(stats.by_type.best_practice || 0, 50)
  }

  const option = {
    tooltip: {
      trigger: 'item'
    },
    radar: {
      indicator: [
        { name: '安全', max: maxValues.security },
        { name: 'Bug', max: maxValues.bug },
        { name: '性能', max: maxValues.performance },
        { name: '代码异味', max: maxValues.code_smell },
        { name: '最佳实践', max: maxValues.best_practice }
      ]
    },
    series: [
      {
        name: '问题分布',
        type: 'radar',
        data: [
          {
            value: [
              stats.by_type.security || 0,
              stats.by_type.bug || 0,
              stats.by_type.performance || 0,
              stats.by_type.code_smell || 0,
              stats.by_type.best_practice || 0
            ],
            name: '问题数量',
            areaStyle: {
              color: 'rgba(64, 158, 255, 0.3)'
            }
          }
        ]
      }
    ]
  }

  chart.setOption(option)
}

// 初始化趋势图
const initTrendChart = () => {
  if (!trendChartRef.value) return

  const chart = echarts.init(trendChartRef.value)

  const dates = trendData.value.dates.length > 0 ? trendData.value.dates : ['暂无数据']
  const seriesData = trendData.value.series

  const option = {
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: ['严重', '高', '中', '低', '提示']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '严重',
        type: 'line',
        data: seriesData.critical || [],
        smooth: true
      },
      {
        name: '高',
        type: 'line',
        data: seriesData.high || [],
        smooth: true
      },
      {
        name: '中',
        type: 'line',
        data: seriesData.medium || [],
        smooth: true
      },
      {
        name: '低',
        type: 'line',
        data: seriesData.low || [],
        smooth: true
      },
      {
        name: '提示',
        type: 'line',
        data: seriesData.info || [],
        smooth: true
      }
    ]
  }

  chart.setOption(option)
}

// 加载质量概览数据
const loadQualitySummary = async () => {
  try {
    const days = parseInt(timeRange.value)
    const response = await qualityApi.getSummary({ days })

    if (response.success) {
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

// 加载团队效能数据
const loadTeamMetrics = async () => {
  try {
    const days = parseInt(timeRange.value)
    const response = await qualityApi.getTeamMetrics({ days, limit: 10 })

    if (response.success) {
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

    if (response.success) {
      alerts.value = response.data || []
    }
  } catch (error) {
    console.error('Failed to load alerts:', error)
  }
}

// 加载趋势数据
const loadTrendData = async () => {
  try {
    const days = parseInt(timeRange.value)
    const response = await qualityApi.getTrends({ days })

    if (response.success) {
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
  loading.value = true
  try {
    await Promise.all([
      loadQualitySummary(),
      loadTeamMetrics(),
      loadAlerts(),
      loadTrendData()
    ])

    // 数据加载完成后初始化图表
    setTimeout(() => {
      initRadarChart()
      initTrendChart()
    }, 100)
  } catch (error) {
    message.error('数据加载失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

const getScoreType = (score) => {
  if (score >= 90) return 'success'
  if (score >= 80) return 'default'
  if (score >= 70) return 'warning'
  return 'error'
}

const calculateFixRate = (row) => {
  return Math.round(row.avg_score * 0.8)
}

const getFixRateColor = (rate) => {
  if (rate >= 80) return '#18a058'
  if (rate >= 60) return '#f0a020'
  return '#d03050'
}

const getFalsePositiveRateColor = (rate) => {
  if (rate <= 10) return '#18a058'
  if (rate <= 20) return '#f0a020'
  return '#d03050'
}

// 时间范围改变
const handleTimeRangeChange = () => {
  loadAllData()
}

onMounted(() => {
  loadAllData()
})
</script>

<style scoped>
.quality-dashboard {
  padding: 20px;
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

.chart-container {
  width: 100%;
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
