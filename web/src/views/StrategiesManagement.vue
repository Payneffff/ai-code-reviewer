<!--
智能审查策略管理页面
智能策略系统 - 策略 CRUD
-->
<template>
  <div class="strategies-management">
    <n-card :bordered="false">
      <template #header>
        <div class="page-header">
          <n-icon :size="24" color="#8B5CF6">
            <FlashOutline />
          </n-icon>
          <h2>智能审查策略</h2>
          <n-button type="primary" @click="showCreateModal = true">
            <template #icon>
              <n-icon><AddOutline /></n-icon>
            </template>
            新建策略
          </n-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <n-space vertical size="large">
        <n-space>
          <n-select
            v-model:value="filters.enabled"
            :options="statusOptions"
            placeholder="启用状态"
            clearable
            style="width: 120px"
            @update:value="loadStrategies"
          />
          <n-button @click="resetFilters">重置筛选</n-button>
        </n-space>

        <!-- 策略列表 -->
        <n-data-table
          :columns="columns"
          :data="strategies"
          :loading="loading"
          :pagination="pagination"
          :row-key="row => row.id"
        />
      </n-space>
    </n-card>

    <!-- 创建策略弹窗 -->
    <n-modal v-model:show="showCreateModal" preset="card" title="新建策略" style="width: 700px">
      <n-form ref="formRef" :model="formData" :rules="formRules" label-width="140px">
        <n-form-item label="策略名称" path="name">
          <n-input v-model:value="formData.name" placeholder="输入策略名称" />
        </n-form-item>
        <n-form-item label="策略描述" path="description">
          <n-input v-model:value="formData.description" type="textarea" :rows="2" />
        </n-form-item>

        <n-divider>触发条件</n-divider>
        <n-form-item label="MR 类型" path="trigger_conditions.mr_types">
          <n-checkbox-group v-model:value="formData.trigger_conditions.mr_types">
            <n-checkbox value="hotfix" label="Hotfix (紧急修复)" />
            <n-checkbox value="feature" label="Feature (新功能)" />
            <n-checkbox value="refactor" label="Refactor (重构)" />
            <n-checkbox value="test" label="Test (测试)" />
            <n-checkbox value="docs" label="Docs (文档)" />
          </n-checkbox-group>
        </n-form-item>
        <n-form-item label="分支模式" path="trigger_conditions.branch_patterns">
          <n-dynamic-tags v-model:value="formData.trigger_conditions.branch_patterns" />
          <template #feedback> 支持 ^hotfix/.*, ^feature/.* 等正则表达式 </template>
        </n-form-item>
        <n-form-item label="最大文件数" path="trigger_conditions.max_files">
          <n-input-number
            v-model:value="formData.trigger_conditions.max_files"
            :min="0"
            placeholder="不限制"
          />
        </n-form-item>
        <n-form-item label="最大行数" path="trigger_conditions.max_lines">
          <n-input-number
            v-model:value="formData.trigger_conditions.max_lines"
            :min="0"
            placeholder="不限制"
          />
        </n-form-item>

        <n-divider>审查配置</n-divider>
        <n-form-item label="审查深度" path="review_depth">
          <n-radio-group v-model:value="formData.review_depth">
            <n-radio value="quick">快速 (Quick)</n-radio>
            <n-radio value="standard">标准 (Standard)</n-radio>
            <n-radio value="thorough">深度 (Thorough)</n-radio>
          </n-radio-group>
        </n-form-item>
        <n-form-item label="重点关注领域" path="focus_areas">
          <n-checkbox-group v-model:value="formData.focus_areas">
            <n-checkbox value="security" label="安全" />
            <n-checkbox value="logic" label="逻辑" />
            <n-checkbox value="performance" label="性能" />
            <n-checkbox value="maintainability" label="可维护性" />
            <n-checkbox value="testing" label="测试" />
          </n-checkbox-group>
        </n-form-item>
        <n-form-item label="严格程度" path="strictness">
          <n-slider
            v-model:value="formData.strictness"
            :min="1"
            :max="10"
            :marks="{ 1: '宽松', 5: '适中', 10: '严格' }"
          />
        </n-form-item>
        <n-form-item label="开发者级别" path="developer_level">
          <n-select
            v-model:value="formData.developer_level"
            :options="levelOptions"
            placeholder="选择开发者级别"
            clearable
          />
        </n-form-item>
        <n-form-item label="启用策略" path="enabled">
          <n-switch v-model:value="formData.enabled" />
        </n-form-item>
      </n-form>
      <template #footer>
        <n-space justify="end">
          <n-button @click="showCreateModal = false">取消</n-button>
          <n-button type="primary" @click="handleCreate" :loading="submitting">创建</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- 编辑策略弹窗 -->
    <n-modal v-model:show="showEditModal" preset="card" title="编辑策略" style="width: 700px">
      <n-form ref="editFormRef" :model="editFormData" :rules="formRules" label-width="140px">
        <n-form-item label="策略名称" path="name">
          <n-input v-model:value="editFormData.name" placeholder="输入策略名称" />
        </n-form-item>
        <n-form-item label="策略描述" path="description">
          <n-input v-model:value="editFormData.description" type="textarea" :rows="2" />
        </n-form-item>

        <n-divider>触发条件</n-divider>
        <n-form-item label="MR 类型">
          <n-checkbox-group v-model:value="editFormData.trigger_conditions.mr_types">
            <n-checkbox value="hotfix" label="Hotfix" />
            <n-checkbox value="feature" label="Feature" />
            <n-checkbox value="refactor" label="Refactor" />
            <n-checkbox value="test" label="Test" />
            <n-checkbox value="docs" label="Docs" />
          </n-checkbox-group>
        </n-form-item>
        <n-form-item label="分支模式">
          <n-dynamic-tags v-model:value="editFormData.trigger_conditions.branch_patterns" />
        </n-form-item>
        <n-form-item label="最大文件数">
          <n-input-number v-model:value="editFormData.trigger_conditions.max_files" :min="0" />
        </n-form-item>
        <n-form-item label="最大行数">
          <n-input-number v-model:value="editFormData.trigger_conditions.max_lines" :min="0" />
        </n-form-item>

        <n-divider>审查配置</n-divider>
        <n-form-item label="审查深度">
          <n-radio-group v-model:value="editFormData.review_depth">
            <n-radio value="quick">快速</n-radio>
            <n-radio value="standard">标准</n-radio>
            <n-radio value="thorough">深度</n-radio>
          </n-radio-group>
        </n-form-item>
        <n-form-item label="重点关注领域">
          <n-checkbox-group v-model:value="editFormData.focus_areas">
            <n-checkbox value="security" label="安全" />
            <n-checkbox value="logic" label="逻辑" />
            <n-checkbox value="performance" label="性能" />
            <n-checkbox value="maintainability" label="可维护性" />
            <n-checkbox value="testing" label="测试" />
          </n-checkbox-group>
        </n-form-item>
        <n-form-item label="严格程度">
          <n-slider v-model:value="editFormData.strictness" :min="1" :max="10" />
        </n-form-item>
        <n-form-item label="开发者级别">
          <n-select
            v-model:value="editFormData.developer_level"
            :options="levelOptions"
            clearable
          />
        </n-form-item>
        <n-form-item label="启用策略">
          <n-switch v-model:value="editFormData.enabled" />
        </n-form-item>
      </n-form>
      <template #footer>
        <n-space justify="end">
          <n-button @click="showEditModal = false">取消</n-button>
          <n-button type="primary" @click="handleUpdate" :loading="submitting">保存</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { NButton, NTag, NSpace, NDivider, useMessage, useDialog } from 'naive-ui'
import { FlashOutline, AddOutline, CreateOutline, TrashOutline } from '@vicons/ionicons5'
import { strategiesApi } from '@/api/strategies'

const message = useMessage()
const dialog = useDialog()

// 数据状态
const loading = ref(false)
const submitting = ref(false)
const strategies = ref([])

// 筛选条件
const filters = reactive({
  enabled: null
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
  showSizePicker: true,
  pageSizes: [10, 20, 50, 100],
  onChange: page => {
    pagination.page = page
    loadStrategies()
  },
  onUpdatePageSize: pageSize => {
    pagination.pageSize = pageSize
    pagination.page = 1
    loadStrategies()
  }
})

// 选项
const statusOptions = [
  { label: '已启用', value: true },
  { label: '已禁用', value: false }
]

const levelOptions = [
  { label: '初级', value: 'junior' },
  { label: '中级', value: 'mid' },
  { label: '高级', value: 'senior' }
]

const depthOptions = {
  quick: { label: '快速', type: 'success' },
  standard: { label: '标准', type: 'info' },
  thorough: { label: '深度', type: 'warning' }
}

// 表格列
const columns = [
  { title: 'ID', key: 'id', width: 60 },
  { title: '策略名称', key: 'name', minWidth: 150 },
  {
    title: '审查深度',
    key: 'review_depth',
    width: 100,
    render: row => {
      const config = depthOptions[row.review_depth] || depthOptions.standard
      return h(NTag, { type: config.type }, { default: () => config.label })
    }
  },
  {
    title: 'MR 类型',
    key: 'trigger_conditions',
    width: 150,
    render: row => {
      try {
        const conditions = JSON.parse(row.trigger_conditions)
        return conditions.mr_types?.join(', ') || '-'
      } catch {
        return '-'
      }
    }
  },
  {
    title: '关注领域',
    key: 'focus_areas',
    width: 150,
    render: row => {
      try {
        const areas = JSON.parse(row.focus_areas)
        return areas?.join(', ') || '-'
      } catch {
        return '-'
      }
    }
  },
  { title: '严格度', key: 'strictness', width: 80 },
  {
    title: '状态',
    key: 'enabled',
    width: 80,
    render: row =>
      h(
        NTag,
        { type: row.enabled ? 'success' : 'default' },
        { default: () => (row.enabled ? '启用' : '禁用') }
      )
  },
  {
    title: '操作',
    key: 'actions',
    width: 150,
    fixed: 'right',
    render: row => {
      return h(NSpace, null, {
        default: () => [
          h(
            NButton,
            { size: 'small', onClick: () => openEditModal(row) },
            { icon: () => h(CreateOutline), default: () => '编辑' }
          ),
          h(
            NButton,
            { size: 'small', type: 'error', onClick: () => handleDelete(row) },
            { icon: () => h(TrashOutline), default: () => '删除' }
          )
        ]
      })
    }
  }
]

// 表单
const showCreateModal = ref(false)
const showEditModal = ref(false)
const formRef = ref(null)
const editFormRef = ref(null)

const formData = reactive({
  name: '',
  description: '',
  trigger_conditions: {
    mr_types: [],
    branch_patterns: [],
    max_files: null,
    max_lines: null
  },
  review_depth: 'standard',
  focus_areas: [],
  strictness: 5,
  developer_level: null,
  enabled: true,
  project_id: null
})

const editFormData = reactive({
  id: null,
  name: '',
  description: '',
  trigger_conditions: {
    mr_types: [],
    branch_patterns: [],
    max_files: null,
    max_lines: null
  },
  review_depth: 'standard',
  focus_areas: [],
  strictness: 5,
  developer_level: null,
  enabled: true
})

const formRules = {
  name: { required: true, message: '请输入策略名称', trigger: 'blur' },
  review_depth: { required: true, message: '请选择审查深度', trigger: 'change' }
}

// 加载策略列表
const loadStrategies = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      ...filters
    }
    Object.keys(params).forEach(key => params[key] === null && delete params[key])

    const response = await strategiesApi.getStrategies(params)
    strategies.value = response.data
    pagination.total = response.total || 0
  } catch (error) {
    message.error('加载策略列表失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

// 重置筛选
const resetFilters = () => {
  filters.enabled = null
  pagination.page = 1
  loadStrategies()
}

// 创建策略
const handleCreate = async () => {
  try {
    await formRef.value?.validate()
    submitting.value = true
    await strategiesApi.createStrategy(formData)
    message.success('策略创建成功')
    showCreateModal.value = false
    resetForm()
    loadStrategies()
  } catch (error) {
    if (error.errors) return
    message.error('创建失败: ' + error.message)
  } finally {
    submitting.value = false
  }
}

// 打开编辑弹窗
const openEditModal = row => {
  const conditions = JSON.parse(row.trigger_conditions || '{}')
  const areas = JSON.parse(row.focus_areas || '[]')

  Object.assign(editFormData, {
    id: row.id,
    name: row.name,
    description: row.description || '',
    trigger_conditions: {
      mr_types: conditions.mr_types || [],
      branch_patterns: conditions.branch_patterns || [],
      max_files: conditions.max_files,
      max_lines: conditions.max_lines
    },
    review_depth: row.review_depth,
    focus_areas: areas,
    strictness: row.strictness,
    developer_level: row.developer_level,
    enabled: row.enabled
  })
  showEditModal.value = true
}

// 更新策略
const handleUpdate = async () => {
  try {
    await editFormRef.value?.validate()
    submitting.value = true
    await strategiesApi.updateStrategy(editFormData.id, editFormData)
    message.success('策略更新成功')
    showEditModal.value = false
    loadStrategies()
  } catch (error) {
    if (error.errors) return
    message.error('更新失败: ' + error.message)
  } finally {
    submitting.value = false
  }
}

// 删除策略
const handleDelete = row => {
  dialog.warning({
    title: '确认删除',
    content: `确定要删除策略 "${row.name}" 吗？此操作不可恢复。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await strategiesApi.deleteStrategy(row.id)
        message.success('策略删除成功')
        loadStrategies()
      } catch (error) {
        message.error('删除失败: ' + error.message)
      }
    }
  })
}

// 重置表单
const resetForm = () => {
  Object.assign(formData, {
    name: '',
    description: '',
    trigger_conditions: {
      mr_types: [],
      branch_patterns: [],
      max_files: null,
      max_lines: null
    },
    review_depth: 'standard',
    focus_areas: [],
    strictness: 5,
    developer_level: null,
    enabled: true,
    project_id: null
  })
  formRef.value?.restoreValidation()
}

onMounted(() => {
  loadStrategies()
})
</script>

<style scoped>
.strategies-management {
  padding: 20px;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-header h2 {
  margin: 0;
  flex: 1;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}
</style>
