<!--
问题列表视图页面
Phase 1 - 智能问题分类和分级
-->
<template>
  <div class="issues-view">
    <n-card :bordered="false">
      <template #header>
        <div class="page-header">
          <n-icon
            :size="24"
            color="#F97316"
          >
            <WarningOutline />
          </n-icon>
          <h2>问题列表</h2>
        </div>
      </template>
      <IssueList />
    </n-card>
  </div>
</template>

<script setup>
import { WarningOutline } from '@vicons/ionicons5'
import IssueList from '@/components/IssueList.vue'
</script>

<style scoped>
.issues-view {
  padding: 20px;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}
</style>
