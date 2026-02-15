<template>
  <div class="review-quality-stats">
    <div class="page-header">
      <n-space>
        <span>审查效果统计</span>
        <n-select
          v-model:value="dateRange"
          clearable
          placeholder="时间范围"
          style="width: 140px"
          :options="dateRangeOptions"
          @update:value="fetchData"
        />
        <n-button-group size="small">
          <n-button
            v-for="preset in datePresets"
            :key="preset.key"
            @click="applyDatePreset(preset)"
            :type="activeDatePreset === preset.key ? 'primary' : 'default'"
          >
            {{ preset.label }}
          </n-button>
        </n-button-group>
      </n-space>
    </div>

    <!-- 概览卡片 -->
    <n-spin :show="loading">
      <n-grid :cols="4" :x-gap="16" responsive="screen">
        <n-grid-item>
          <n-statistic
            label="总问题数"
            :value="overview.total_issues"
            :value-style="getValueStyle(overview.total_issues)"
          />
        </n-grid-item>
        <n-grid-item>
          <n-statistic
            label="严重问题"
            :value="overview.critical_count"
            :value-style="{ color: '#d00' }"
          />
        </n-grid-item>
        <n-grid-item>
          <n-statistic
            label="误报数量"
            :value="overview.false_positive_count"
          />
        </n-grid-item>
        <n-grid-item>
          <n-statistic
            label="平均修复率"
            :value="`${overview.fix_rate || 0}%`"
          />
        </n-grid-item>
      </n-grid>

      <!-- 问题分布图 -->
      <n-grid-item :span="2">
        <n-card title="问题分布" :bordered="false" size="small">
          <div class="chart-container">
            <Doughnut
              v-if="issueTypeChartData"
              :data="issueTypeChartData"
              :options="doughnutOptions"
            />
            <div class="chart-legend">
              <n-tag
                v-for="(item, index) in issueTypes"
                :key="index"
                :type="item.type"
                size="small"
              >
                {{ item.label }}: {{ item.count }}
              </n-tag>
            </div>
          </div>
        </n-card>
      </n-grid-item>

      <!-- 严重程度分布 -->
      <n-grid-item :span="2">
        <n-card title="严重程度分布" :bordered="false" size="small">
          <div class="chart-container">
            <Bar
              v-if="severityChartData"
              :data="severityChartData"
              :options="barOptions"
            />
          </div>
        </n-card>
      </n-grid-item>

      <!-- Top 问题文件 -->
      <n-grid-item :span="4">
        <n-card title="Top 问题文件" :bordered="false" size="small">
          <n-data-table
            :data="topFiles"
            :columns="fileColumns"
            :row-key="row => row.file_path"
            size="small"
            :pagination="filePagination"
            remote
          />
        </n-card>
      </n-grid-item>
      </n-spin>

    <!-- 趋势图 -->
    <n-card title="问题趋势" :bordered="false" size="small" class="trend-card">
      <div class="chart-container large">
        <Line
          v-if="trendChartData"
          :data="trendChartData"
          :options="lineOptions"
        />
      </div>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { reviewApi } from '@/api/review'
import { NStatistic, NCard, NTag } from 'naive-ui'
import { Doughnut, Bar, Line } from 'vue-chartjs'
import { formatNumber, formatPercent } from '@/utils/format'

const dateRange = ref(30) // 默认30天
const activeDatePreset = ref(null)
const loading = ref(false)
const overview = ref({
  total_issues: 0,
  critical_count: 0,
  false_positive_count: 0,
  fix_rate: 0
})

const issueTypeChartData = ref(null)
const severityChartData = ref(null)
const topFiles = ref([])
const trendChartData = ref(null)

const datePresets = [
  { key: '7days', label: '近7天', days: 7 },
  { key: '30days', label: '近30天', days: 30 },
  { key: '90days', label: '近90天', days: 90 }
]

const dateRangeOptions = [
  { label: '近7天', value: 7 },
  { label: '近30天', value: 30 },
  { label: '近90天', value: 90 }
]

const issueTypes = [
  { type: 'success', label: 'security' },
  { type: 'warning', label: 'bug' },
  { type: 'error', label: 'performance' },
  { type: 'default', label: 'code_smell' }
]

const fileColumns = [
  { type: 'selection' },
  { title: '文件', key: 'file_path', width: 200, ellipsis: true },
  { title: '问题数', key: 'issue_count', width: 100 },
  { title: '严重率', key: 'critical_rate', width: 100, render: row => `${(row.issue_count / row.total * 100).toFixed(1)}%` }
]

const filePagination = ref({
  page: 1,
  pageSize: 10,
  itemCount: 0
})

const doughnutOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'right',
      labels: {
        font: { size: 11 }
      }
    }
  }
}))

const barOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false
    }
  }
}))

const lineOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: true,
      position: 'top'
    }
  },
  scales: {
    y: {
      beginAtZero: true
    }
  }
}))

const getValueStyle = (value) => {
  if (value > 1000) return { color: '#d00' }
  if (value > 500) return { color: '#e0a' }
  if (value > 100) return { color: '#f59e0b' }
  return { color: '#909399' }
}

const applyDatePreset = (preset) => {
  activeDatePreset.value = preset.key
  dateRange.value = preset.days
  fetchOverview()
  fetchTrendData()
}

const fetchOverview = async () => {
  loading.value = true
  try {
    const data = await reviewApi.getStatistics({
      dimension: 'issue_overview',
      days: dateRange.value
    })

    if (data.data) {
      overview.value = data.data
    }
  } catch (error) {
    console.error('加载概览失败:', error)
  } finally {
    loading.value = false
  }
}

const fetchTrendData = async () => {
  try {
    const data = await reviewApi.getStatistics({
      dimension: 'issue_trends',
      days: dateRange.value
    })

    if (data.data) {
      // 处理趋势数据
      trendChartData.value = {
        labels: data.data.dates || [],
        datasets: [{
          label: '问题数',
          data: data.data.counts || [],
          borderColor: '#3b82f6',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          tension: 0.3,
          fill: true
        }]
      }

      // 问题类型分布
      const typeDist = data.data.type_distribution || {}
      issueTypeChartData.value = {
        labels: Object.keys(typeDist).map(key => {
          const typeInfo = issueTypes.find(t => t.label === key)
          return typeInfo ? typeInfo.label : key
        }),
        datasets: [{
          data: Object.values(typeDist),
          backgroundColor: [
            '#22C55E', '#F59E0B', '#E0A20F',
            '#909399', '#FAD3CE'
          ]
        }]
      }

      // 严重程度分布
      const severityDist = data.data.severity_distribution || {}
      severityChartData.value = {
        labels: Object.keys(severityDist),
        datasets: [{
          data: Object.values(severityDist),
          backgroundColor: ['#d00', '#e0a', '#f59e0b', '#909399']
        }]
      }

      // Top 文件
      topFiles.value = (data.data.top_files || []).map(f => ({
        file_path: f.file_path,
        issue_count: f.issue_count,
        total: f.total || f.issue_count,
        critical_rate: f.total ? ((f.issue_count / f.total) * 100).toFixed(1) : 0)
      }))
    }
  } catch (error) {
    console.error('加载趋势数据失败:', error)
  }
}

onMounted(() => {
  fetchOverview()
  fetchTrendData()
})
</script>

<style scoped>
.review-quality-stats {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  overflow-y: auto;
}

.page-header {
  margin-bottom: 16px;
}

.chart-container {
  position: relative;
  height: 250px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.chart-container.large {
  height: 350px;
}

.chart-legend {
  margin-top: 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.trend-card {
  margin-top: 16px;
}
</style>
