<template>
  <ChartContainer
    title="人员代码变更行数"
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
    formatter: '{b}: {c} 行'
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
    data: reviewStore.stats.authorCodeLines?.map(item => item.name) || [],
    axisLabel: {
      interval: 0,
      rotate: 30
    }
  },
  yAxis: {
    type: 'value',
    name: '代码行数'
  },
  series: [{
    data: reviewStore.stats.authorCodeLines?.map(item => item.code_lines) || [],
    type: 'bar',
    itemStyle: {
      color: '#ec4899'
    }
  }]
}))
</script>
