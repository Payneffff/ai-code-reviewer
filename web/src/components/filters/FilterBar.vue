<template>
  <div class="filter-bar">
    <el-space direction="vertical" :size="16" style="width: 100%">
      <!-- 审查类型选择 -->
      <el-space>
        <el-radio-group
          v-model="reviewType"
          @change="handleTypeChange"
        >
          <el-radio-button value="mr">
            Merge Request
          </el-radio-button>
          <el-radio-button value="push">
            Push
          </el-radio-button>
        </el-radio-group>
      </el-space>

      <!-- 筛选条件 -->
      <el-space wrap>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="-"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          clearable
          @change="handleDateChange"
          style="width: 280px"
        />

        <el-select
          v-model="filterStore.authors"
          :options="authorOptions"
          multiple
          multiple-limit="3"
          collapse-tags
          collapse-tags-tooltip
          placeholder="选择作者"
          clearable
          style="width: 200px"
        >
          <el-option
            v-for="option in authorOptions"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>

        <el-select
          v-model="filterStore.projectNames"
          multiple
          multiple-limit="3"
          collapse-tags
          collapse-tags-tooltip
          placeholder="选择项目"
          clearable
          style="width: 200px"
        >
          <el-option
            v-for="option in projectOptions"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>

        <el-button type="primary" @click="handleApply" :loading="loading">
          应用筛选
        </el-button>

        <el-button @click="handleReset">
          重置
        </el-button>
      </el-space>
    </el-space>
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
  filterStore.availableAuthors.map(name => ({ label: name, value: name }))
)

// 项目选项
const projectOptions = computed(() =>
  filterStore.availableProjects.map(name => ({ label: name, value: name }))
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
  border-radius: 0.5rem;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
}
</style>
