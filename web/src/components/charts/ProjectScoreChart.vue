<template>
  <ChartContainer
    title="项目平均分数"
    :option="chartOption"
    height="350px"
  />
</template>

<script setup>
import { computed } from 'vue'
import { useReviewStore } from '@/stores/review'
import ChartContainer from './ChartContainer.vue'

const reviewStore = useReviewStore()

const chartOption = computed(() => ({
  tooltip: {
    trigger: 'axis',
    axisPointer: {
      type: 'shadow'
    },
    formatter: '{b}: {c}分'
  },
  grid: {
    left: '3%',
    right: '4%',
    bottom: '3%',
    top: '3%',
    containLabel: true
  },
  xAxis: {
    type: 'category',
    data: reviewStore.stats.projectScores?.map(item => item.name) || [],
    axisLabel: {
      interval: 0,
      rotate: 30
    }
  },
  yAxis: {
    type: 'value',
    name: '分数',
    min: 0,
    max: 100
  },
  series: [{
    data: reviewStore.stats.projectScores?.map(item => item.average_score) || [],
    type: 'bar',
    itemStyle: {
      color: (params) => {
        const score = params.value
        if (score >= 80) return '#10b981'
        if (score >= 60) return '#f59e0b'
        return '#ef4444'
      }
    }
  }]
}))
</script>
