<template>
  <div class="filter-bar">
    <n-space
      vertical
      :size="16"
      style="width: 100%"
    >
      <!-- 审查类型选择 -->
      <n-space>
        <n-radio-group
          v-model:value="reviewType"
          @update:value="handleTypeChange"
        >
          <n-radio-button value="mr">
            Merge Request
          </n-radio-button>
          <n-radio-button value="push">
            Push
          </n-radio-button>
        </n-radio-group>
      </n-space>

      <!-- 筛选条件 -->
      <n-space wrap>
        <n-date-picker
          v-model:value="dateRange"
          type="daterange"
          clearable
          style="width: 280px"
          @update:value="handleDateChange"
        />

        <n-select
          v-model:value="filterStore.authors"
          :options="authorOptions"
          multiple
          :max-tag-count="3"
          placeholder="选择作者"
          clearable
          style="width: 200px"
        />

        <n-select
          v-model:value="filterStore.projectNames"
          :options="projectOptions"
          multiple
          :max-tag-count="3"
          placeholder="选择项目"
          clearable
          style="width: 200px"
        />

        <n-button
          type="primary"
          :loading="loading"
          @click="handleApply"
        >
          应用筛选
        </n-button>

        <n-button @click="handleReset">
          重置
        </n-button>
      </n-space>
    </n-space>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useFilterStore } from '@/stores/filter'

const props = defineProps({
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['apply'])

const filterStore = useFilterStore()

// 审查类型
const reviewType = computed({
  get: () => filterStore.reviewType,
  set: (val) => {
    filterStore.setReviewType(val)
  }
})

// 日期范围
const dateRange = computed({
  get: () => filterStore.dateRange,
  set: (val) => {
    filterStore.dateRange = val
  }
})

// 作者选项
const authorOptions = computed(() =>
  filterStore.availableAuthors.map((name) => ({ label: name, value: name }))
)

// 项目选项
const projectOptions = computed(() =>
  filterStore.availableProjects.map((name) => ({ label: name, value: name }))
)

// 审查类型变化
const handleTypeChange = () => {
  // 重新获取筛选选项
  filterStore.fetchFilterOptions()
}

// 日期变化
const handleDateChange = () => {
  // 可以在这里添加日期变化的处理逻辑
}

// 应用筛选
const handleApply = () => {
  emit('apply')
}

// 重置筛选
const handleReset = () => {
  filterStore.reset()
  emit('apply')
}
</script>

<style scoped>
.filter-bar {
  padding: 1.5rem;
  background: white;
  border-radius: 8px;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
}
</style>
