<!--
数据统计页面
合并统计分析和质量仪表盘
-->
<template>
  <div class="data-statistics">
    <!-- 页面头部 -->
    <div class="page-header">
      <h2>📊 数据统计</h2>
      <n-space>
        <n-select
          v-model:value="dateRange"
          :options="dateRangeOptions"
          style="width: 140px"
          @update:value="handleDateRangeChange"
        />
        <n-button
          :loading="loading"
          @click="refreshAllData"
        >
          刷新
        </n-button>
      </n-space>
    </div>

    <!-- 标签页切换 -->
    <n-tabs
      v-model:value="activeTab"
      type="segment"
      animated
      class="stats-tabs"
    >
      <!-- 代码统计 -->
      <n-tab-pane name="code" tab="代码统计">
        <CodeStatistics
          :date-range="dateRange"
          :loading="loading"
        />
      </n-tab-pane>

      <!-- 质量分析 -->
      <n-tab-pane name="quality" tab="质量分析">
        <QualityDashboard
          :date-range="dateRange"
          :loading="loading"
        />
      </n-tab-pane>
    </n-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useMessage } from 'naive-ui'
import CodeStatistics from '@/components/statistics/CodeStatistics.vue'
import QualityDashboard from '@/components/QualityDashboard.vue'

const message = useMessage()
const activeTab = ref('code')
const loading = ref(false)
const dateRange = ref(30)

const dateRangeOptions = [
  { label: '近7天', value: 7 },
  { label: '近30天', value: 30 },
  { label: '近90天', value: 90 }
]

const handleDateRangeChange = () => {
  refreshAllData()
}

const refreshAllData = () => {
  loading.value = true
  setTimeout(() => {
    loading.value = false
  }, 500)
}

onMounted(() => {
  // 初始加载数据
})
</script>

<style scoped>
.data-statistics {
  padding: 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-shrink: 0;
}

.page-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #1f2937;
}

.stats-tabs {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.stats-tabs :deep(.n-tab-pane) {
  height: 100%;
  overflow-y: auto;
}

.stats-tabs :deep(.n-tabs-nav) {
  flex-shrink: 0;
}

.stats-tabs :deep(.n-tabs-nav-wrap) {
  padding: 0;
}

.stats-tabs :deep(.n-tabs-tab) {
  padding: 8px 24px;
  font-weight: 500;
}
</style>
