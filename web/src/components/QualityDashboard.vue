<!--
质量仪表盘组件
Phase 3 - 数据洞察与质量分析
-->

<template>
  <div class="quality-dashboard">
    <!-- 时间范围选择器 -->
    <el-card class="mb-4" shadow="never">
      <el-row :gutter="16" align="middle">
        <el-col :span="12">
          <div class="title-section">
            <h3>📊 质量仪表盘</h3>
          </div>
        </el-col>
        <el-col :span="12" class="text-right">
          <el-radio-group v-model="timeRange" @change="handleTimeRangeChange">
            <el-radio-button label="7">近7天</el-radio-button>
            <el-radio-button label="30">近30天</el-radio-button>
            <el-radio-button label="90">近90天</el-radio-button>
          </el-radio-group>
        </el-col>
      </el-row>
    </el-card>

    <!-- 关键指标卡片 -->
    <el-row :gutter="16" class="mb-4">
      <el-col :span="6">
        <el-card shadow="hover" class="metric-card">
          <el-statistic title="质量评分" :value="qualityScore" :precision="1">
            <template #suffix>
              <span class="score-suffix">/ 100</span>
            </template>
          </el-statistic>
          <div class="metric-footer">
            <el-icon><TrendCharts /></el-icon>
            <span v-if="qualityTrend > 0" class="trend-up">+{{ qualityTrend }}% ⬆️</span>
            <span v-else-if="qualityTrend < 0" class="trend-down">{{ qualityTrend }}% ⬇️</span>
            <span v-else class="trend-stable">- 0%</span>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card shadow="hover" class="metric-card">
          <el-statistic title="问题总数" :value="stats.total_issues" />
          <div class="metric-footer">
            <el-icon><Document /></el-icon>
            <span>近{{ timeRange }}天</span>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card shadow="hover" class="metric-card">
          <el-statistic title="误报率" :value="stats.false_positive_rate" suffix="%">
            <el-progress
              :percentage="stats.false_positive_rate"
              :color="getFalsePositiveRateColor(stats.false_positive_rate)"
              :stroke-width="8"
            />
          </el-statistic>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card shadow="hover" class="metric-card">
          <el-statistic title="审查覆盖率" :value="coverageRate" suffix="%" />
          <div class="metric-footer">
            <el-icon><CircleCheck /></el-icon>
            <span>{{ coverageStatus }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="16" class="mb-4">
      <!-- 问题分布雷达图 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>🎯 问题类型分布</span>
            </div>
          </template>
          <div ref="radarChartRef" class="chart-container" style="height: 300px"></div>
        </el-card>
      </el-col>

      <!-- 严重程度趋势图 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>📈 严重程度趋势</span>
            </div>
          </template>
          <div ref="trendChartRef" class="chart-container" style="height: 300px"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 团队效能排行 -->
    <el-row :gutter="16">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>👥 团队效能 Top 10</span>
            </div>
          </template>

          <el-table :data="teamMetrics" stripe style="width: 100%">
            <el-table-column prop="author" label="成员" width="120" />
            <el-table-column prop="commit_count" label="提交次数" width="100" sortable />
            <el-table-column prop="avg_score" label="平均分" width="100" sortable>
              <template #default="scope">
                <el-tag :type="getScoreType(scope.row.avg_score)">
                  {{ scope.row.avg_score }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="total_additions" label="新增行数" width="120" sortable />
            <el-table-column prop="total_deletions" label="删除行数" width="120" sortable />
            <el-table-column prop="total_changes" label="总变更" width="120" sortable />
            <el-table-column label="修复率" width="120">
              <template #default="scope">
                <el-progress
                  :percentage="calculateFixRate(scope.row)"
                  :color="getFixRateColor(calculateFixRate(scope.row))"
                />
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 质量预警 -->
    <el-row :gutter="16" class="mt-4">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>🚨 质量预警</span>
            </div>
          </template>

          <div v-if="alerts.length === 0" class="empty-alerts">
            <el-empty description="暂无预警" :image-size="100" />
          </div>

          <div v-else>
            <el-alert
              v-for="(alert, index) in alerts"
              :key="index"
              :type="alert.level === 'critical' ? 'error' : alert.level === 'warning' ? 'warning' : 'info'"
              :title="alert.title"
              :description="alert.description"
              show-icon
              class="mb-2"
            />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import * as echarts from 'echarts'
import type { EChartsOption } from 'echarts'
import {
  TrendCharts,
  Document,
  CircleCheck
} from '@element-plus/icons-vue'

// 响应式数据
const timeRange = ref('30')
const qualityScore = ref(85.5)
const qualityTrend = ref(5.2)
const coverageRate = ref(87.0)
const coverageStatus = computed(() => {
  if (coverageRate.value >= 90) return '优秀'
  if (coverageRate.value >= 70) return '良好'
  return '需改进'
})

const stats = reactive({
  total_issues: 156,
  by_type: {
    security: 12,
    bug: 45,
    performance: 28,
    code_smell: 52,
    best_practice: 19
  },
  by_severity: {
    critical: 3,
    high: 25,
    medium: 68,
    low: 48,
    info: 12
  },
  false_positive_rate: 8.5
})

const teamMetrics = ref([
  { author: '张三', commit_count: 42, avg_score: 88.5, total_additions: 2500, total_deletions: 800, total_changes: 3300 },
  { author: '李四', commit_count: 38, avg_score: 82.3, total_additions: 1800, total_deletions: 600, total_changes: 2400 },
  { author: '王五', commit_count: 31, avg_score: 91.2, total_additions: 2200, total_deletions: 900, total_changes: 3100 },
  { author: '赵六', commit_count: 28, avg_score: 79.8, total_additions: 1500, total_deletions: 400, total_changes: 1900 }
])

const alerts = ref([
  {
    level: 'warning',
    title: '代码质量持续下降',
    description: '最近7天质量评分下降12%，请关注代码审查质量'
  },
  {
    level: 'info',
    title: '审查覆盖率略低',
    description: '当前审查覆盖率为87%，建议提升至90%以上'
  }
])

// 图表引用
const radarChartRef = ref<HTMLElement>()
const trendChartRef = ref<HTMLElement>()

// 初始化雷达图
const initRadarChart = () => {
  if (!radarChartRef.value) return

  const chart = echarts.init(radarChartRef.value)

  const option: EChartsOption = {
    tooltip: {
      trigger: 'item'
    },
    radar: {
      indicator: [
        { name: '安全', max: 50 },
        { name: 'Bug', max: 100 },
        { name: '性能', max: 50 },
        { name: '代码异味', max: 100 },
        { name: '最佳实践', max: 50 }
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

  const option: EChartsOption = {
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
      data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '严重',
        type: 'line',
        data: [2, 1, 3, 2, 1, 2, 1],
        smooth: true
      },
      {
        name: '高',
        type: 'line',
        data: [8, 5, 12, 9, 6, 7, 5],
        smooth: true
      },
      {
        name: '中',
        type: 'line',
        data: [15, 12, 18, 16, 14, 13, 11],
        smooth: true
      },
      {
        name: '低',
        type: 'line',
        data: [10, 8, 12, 11, 9, 8, 7],
        smooth: true
      },
      {
        name: '提示',
        type: 'line',
        data: [5, 4, 6, 5, 4, 3, 3],
        smooth: true
      }
    ]
  }

  chart.setOption(option)
}

// 计算修复率
const calculateFixRate = (row: any) => {
  // 简化计算，实际应该从数据库查询
  return Math.round(row.avg_score * 0.8)
}

const getScoreType = (score: number) => {
  if (score >= 90) return 'success'
  if (score >= 80) return ''
  if (score >= 70) return 'warning'
  return 'danger'
}

const getFixRateColor = (rate: number) => {
  if (rate >= 80) return '#67c23a'
  if (rate >= 60) return '#e6a23c'
  return '#f56c6c'
}

const getFalsePositiveRateColor = (rate: number) => {
  if (rate <= 10) return '#67c23a'
  if (rate <= 20) return '#e6a23c'
  return '#f56c6c'
}

// 时间范围改变
const handleTimeRangeChange = () => {
  // 重新加载数据
  console.log('Time range changed to:', timeRange.value)
}

onMounted(() => {
  // 延迟初始化图表,确保DOM已渲染
  setTimeout(() => {
    initRadarChart()
    initTrendChart()
  }, 100)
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
  color: #67c23a;
  font-weight: 600;
}

.trend-down {
  color: #f56c6c;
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

.empty-alerts {
  padding: 40px 0;
  text-align: center;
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
