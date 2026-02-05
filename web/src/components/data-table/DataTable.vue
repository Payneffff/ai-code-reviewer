<template>
  <div class="data-table-container">
    <el-table
      :data="reviewStore.logs"
      v-loading="reviewStore.loading"
      stripe
      size="small"
      style="width: 100%"
      :row-key="(row) => row.id || row.project_name + row.author + row.updated_at"
    >
      <el-table-column prop="project_name" label="项目名" width="200" show-overflow-tooltip />
      <el-table-column prop="author" label="作者" width="120" show-overflow-tooltip />
      <el-table-column
        :prop="filterStore.reviewType === 'push' ? 'branch' : 'source_branch'"
        :label="filterStore.reviewType === 'push' ? '分支' : '源分支'"
        width="180"
        show-overflow-tooltip
      />

      <!-- MR类型显示目标分支 -->
      <el-table-column
        v-if="filterStore.reviewType === 'mr'"
        prop="target_branch"
        label="目标分支"
        width="180"
        show-overflow-tooltip
      />

      <el-table-column label="更新时间" width="180">
        <template #default="{ row }">
          {{ formatTime(row.updated_at) }}
        </template>
      </el-table-column>

      <el-table-column prop="commit_messages" label="提交信息" width="300" show-overflow-tooltip />

      <el-table-column label="代码变更" width="120">
        <template #default="{ row }">
          <span v-if="row.additions || row.deletions">
            <span style="color: #67c23a;">+{{ row.additions || 0 }}</span>
            <span style="color: #f56c6c;"> / -{{ row.deletions || 0 }}</span>
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>

      <el-table-column label="分数" width="100">
        <template #default="{ row }">
          <el-tag :type="reviewStore.getScoreColor(row.score)" size="small">
            {{ row.score?.toFixed(1) || '-' }}
          </el-tag>
        </template>
      </el-table-column>

      <!-- MR类型显示链接 -->
      <el-table-column
        v-if="filterStore.reviewType === 'mr'"
        label="链接"
        width="100"
      >
        <template #default="{ row }">
          <el-button
            v-if="row.url"
            type="primary"
            size="small"
            link
            @click="openUrl(row.url)"
          >
            查看
          </el-button>
          <span v-else>-</span>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <el-pagination
      v-model:current-page="currentPage"
      v-model:page-size="pageSize"
      :page-sizes="[10, 20, 50, 100]"
      :total="reviewStore.total"
      layout="total, sizes, prev, pager, next, jumper"
      @current-change="handlePageChange"
      @size-change="handleSizeChange"
      style="margin-top: 16px; display: flex; justify-content: center"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useFilterStore } from '@/stores/filter'
import { useReviewStore } from '@/stores/review'

const filterStore = useFilterStore()
const reviewStore = useReviewStore()

const currentPage = ref(1)
const pageSize = ref(20)

const formatTime = (timestamp) => {
  if (!timestamp) return '-'
  const date = new Date(timestamp * 1000)
  return date.toLocaleString('zh-CN')
}

const openUrl = (url) => {
  window.open(url, '_blank')
}

const handlePageChange = (page) => {
  currentPage.value = page
  // 触发store的分页变化
  reviewStore.fetchLogs({
    page,
    page_size: pageSize.value
  })
}

const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  reviewStore.fetchLogs({
    page: 1,
    page_size: size
  })
}
</script>

<style scoped>
.data-table-container {
  padding: 1rem;
  background: white;
  border-radius: 0.5rem;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
}
</style>
