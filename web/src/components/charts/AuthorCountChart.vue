<template>
  <ChartContainer
    title="人员提交次数"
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
    }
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
    data: reviewStore.stats.authorCounts?.map(item => item.name) || [],
    axisLabel: {
      interval: 0,
      rotate: 30
    }
  },
  yAxis: {
    type: 'value'
  },
  series: [{
    data: reviewStore.stats.authorCounts?.map(item => item.count) || [],
    type: 'bar',
    itemStyle: {
      color: '#8b5cf6'
    }
  }]
}))
</script>
