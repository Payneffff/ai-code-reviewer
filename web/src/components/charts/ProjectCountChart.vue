<template>
  <ChartContainer
    title="项目提交次数"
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
    data: reviewStore.stats.projectCounts?.map(item => item.name) || [],
    axisLabel: {
      interval: 0,
      rotate: 30
    }
  },
  yAxis: {
    type: 'value'
  },
  series: [{
    data: reviewStore.stats.projectCounts?.map(item => item.count) || [],
    type: 'bar',
    itemStyle: {
      color: '#3b82f6'
    },
    emphasis: {
      itemStyle: {
        color: '#2563eb'
      }
    }
  }]
}))
</script>
