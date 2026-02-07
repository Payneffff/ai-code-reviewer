<!--
质量仪表盘视图页面
Phase 3 - 数据洞察与质量分析
-->
<template>
  <div class="quality-view">
    <QualityDashboard />
  </div>
</template>

<script setup lang="ts">
import QualityDashboard from '@/components/QualityDashboard.vue'
</script>

<style scoped>
.quality-view {
  padding: 0;
  height: 100%;
  overflow-y: auto;
}
</style>
