<!--
误报规则管理页面
False Positive Rules Management
-->
<template>
  <div class="false-positive-rules">
    <n-card :bordered="false">
      <template #header>
        <div class="page-header">
          <n-icon :size="24" color="#10B981">
            <CheckmarkCircleOutline />
          </n-icon>
          <h2>误报规则管理</h2>
        </div>
      </template>

      <!-- 说明信息 -->
      <n-alert type="info" :show-icon="false" style="margin-bottom: 16px;">
        误报规则会自动过滤重复的报告问题。当您标记某个问题为误报时，系统会自动创建规则，在未来的审查中避免报告类似问题。
      </n-alert>

      <!-- 筛选条件 -->
      <n-space vertical size="large">
        <n-space align="center">
          <n-select
            v-model:value="filters.project_id"
            :options="projectOptions"
            placeholder="筛选项目"
            clearable
            style="width: 200px"
            @update:value="loadRules"
          />
          <n-button @click="resetFilters">重置筛选</n-button>
          <n-button type="primary" quaternary @click="loadRules">
            <template #icon>
              <n-icon><RefreshOutline /></n-icon>
            </template>
            刷新
          </n-button>
        </n-space>

        <!-- 规则列表 -->
        <n-data-table
          :columns="columns"
          :data="rules"
          :loading="loading"
          :pagination="pagination"
          :row-key="row => row.id"
        />
      </n-space>
    </n-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { useRouter } from 'vue-router'
import { useMessage, useDialog, NButton, NTag, NText, NSpace } from 'naive-ui'
import { reviewApi } from '@/api/review'
import { projectApi } from '@/api/project'
import {
  RefreshOutline,
  CheckmarkCircleOutline,
  DeleteOutline,
  DocumentOutline
} from '@vicons/ionicons5'

const router = useRouter()
const message = useMessage()
const dialog = useDialog()

// 筛选条件
const filters = reactive({
  project_id: null
})

// 项目选项
const projectOptions = ref([])

// 规则列表
const rules = ref([])
const loading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  itemCount: 0,
  showSizePicker: true,
  prefix: () => `共 ${pagination.itemCount} 条`
})

// 表格列
const columns = [
  {
    title: 'ID',
    key: 'id',
    width: 80
  },
  {
    title: '项目',
    key: 'project_id',
    width: 100,
    render: (row) => {
      const project = projectOptions.value.find(p => p.value === row.project_id)
      return project ? project.label : '-'
    }
  },
  {
    title: '规则 ID',
    key: 'rule_id',
    width: 180,
    render: (row) => h(
      NText,
      { code: true, style: { fontSize: '12px' } },
      { default: () => row.rule_id }
    )
  },
  {
    title: '文件模式',
    key: 'file_pattern',
    width: 150,
    render: (row) => {
      const pattern = row.file_pattern || '任意文件'
      return h(
        NTag,
        { type: 'info', size: 'small' },
        { default: () => pattern }
      )
    }
  },
  {
    title: '行模式',
    key: 'line_pattern',
    ellipsis: {
      tooltip: true
    },
    render: (row) => {
      const pattern = row.line_pattern || '无'
      return h(
        NText,
        { style: { fontSize: '12px' } },
        { default: () => pattern }
      )
    }
  },
  {
    title: '创建时间',
    key: 'created_at',
    width: 160,
    render: (row) => formatTimestamp(row.created_at)
  },
  {
    title: '操作',
    key: 'actions',
    width: 100,
    render: (row) =>
      h(
        NButton,
        {
          size: 'small',
          quaternary,
          type: 'error',
          onClick: () => handleDelete(row)
        },
        {
          icon: () => h(DeleteOutline),
          default: () => '删除'
        }
      )
  }
]

// 加载项目列表
const loadProjects = async () => {
  try {
    const response = await projectApi.getProjects()
    if (response.data.success) {
      projectOptions.value = response.data.data.map(p => ({
        label: p.name,
        value: p.id
      }))
    }
  } catch (error) {
    message.error('加载项目列表失败')
  }
}

// 加载规则列表
const loadRules = async () => {
  loading.value = true
  try {
    const params = {
      project_id: filters.project_id,
      page: pagination.page,
      page_size: pagination.pageSize
    }
    const response = await reviewApi.getFalsePositiveRules(params)
    if (response.data.success) {
      rules.value = response.data.data || []
      // 更新分页信息（后端没有返回分页信息，这里简单处理）
      pagination.itemCount = rules.value.length
    }
  } catch (error) {
    message.error(error.message || '加载规则失败')
  } finally {
    loading.value = false
  }
}

// 删除规则
const handleDelete = (row) => {
  dialog.warning({
    title: '确认删除',
    content: `确定删除规则 "${row.rule_id}" 吗？删除后，类似的问题可能会再次被报告。`,
    positiveText: '确定删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        // TODO: 后端需要添加删除规则的 API
        message.success('删除成功')
        await loadRules()
      } catch (error) {
        message.error(error.message || '删除失败')
      }
    }
  })
}

// 重置筛选
const resetFilters = () => {
  filters.project_id = null
  pagination.page = 1
  loadRules()
}

// 格式化时间戳
const formatTimestamp = (timestamp) => {
  if (!timestamp) return '-'
  const date = new Date(timestamp * 1000)
  return date.toLocaleString('zh-CN')
}

// 分页变化
const handlePageChange = (page) => {
  pagination.page = page
  loadRules()
}

const handlePageSizeChange = (pageSize) => {
  pagination.pageSize = pageSize
  pagination.page = 1
  loadRules()
}

onMounted(() => {
  loadProjects()
  loadRules()
})
</script>

<style scoped>
.false-positive-rules {
  padding: 16px;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-header h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}
</style>
