<!--
自定义审查规则管理页面
智能策略系统 - 规则 CRUD
-->
<template>
  <div class="rules-management">
    <n-card :bordered="false">
      <template #header>
        <div class="page-header">
          <n-icon :size="24" color="#3B82F6">
            <SettingsOutline />
          </n-icon>
          <h2>自定义审查规则</h2>
          <n-button type="primary" @click="showCreateModal = true">
            <template #icon>
              <n-icon><AddOutline /></n-icon>
            </template>
            新建规则
          </n-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <n-space vertical size="large">
        <n-space>
          <n-select
            v-model:value="filters.rule_type"
            :options="ruleTypeOptions"
            placeholder="规则类型"
            clearable
            style="width: 150px"
            @update:value="loadRules"
          />
          <n-select
            v-model:value="filters.enabled"
            :options="statusOptions"
            placeholder="启用状态"
            clearable
            style="width: 120px"
            @update:value="loadRules"
          />
          <n-button @click="resetFilters">重置筛选</n-button>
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

    <!-- 创建/编辑规则弹窗 -->
    <n-modal v-model:show="showCreateModal" preset="card" title="新建规则" style="width: 700px">
      <n-form ref="formRef" :model="formData" :rules="formRules" label-width="120px">
        <n-form-item label="规则名称" path="name">
          <n-input v-model:value="formData.name" placeholder="输入规则名称" />
        </n-form-item>
        <n-form-item label="规则类型" path="rule_type">
          <n-select v-model:value="formData.rule_type" :options="ruleTypeOptions" />
        </n-form-item>
        <n-form-item label="触发关键词" path="keywords">
          <n-dynamic-tags v-model:value="formData.keywords" />
        </n-form-item>
        <n-form-item label="文件匹配模式" path="file_patterns">
          <n-dynamic-tags v-model:value="formData.file_patterns" />
          <template #feedback> 支持 *.py, src/**/*.vue 等模式，留空匹配所有文件 </template>
        </n-form-item>
        <n-form-item label="提示词模板" path="prompt_template">
          <n-input
            v-model:value="formData.prompt_template"
            type="textarea"
            :rows="4"
            placeholder="使用 {{ keyword }} 等变量，支持 Jinja2 语法"
          />
        </n-form-item>
        <n-form-item label="优先级" path="priority">
          <n-slider
            v-model:value="formData.priority"
            :min="0"
            :max="10"
            :marks="{ 0: '0', 5: '5', 10: '10' }"
          />
        </n-form-item>
        <n-form-item label="规则描述" path="description">
          <n-input v-model:value="formData.description" type="textarea" :rows="2" />
        </n-form-item>
        <n-form-item label="启用规则" path="enabled">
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

    <!-- 编辑规则弹窗 -->
    <n-modal v-model:show="showEditModal" preset="card" title="编辑规则" style="width: 700px">
      <n-form ref="editFormRef" :model="editFormData" :rules="formRules" label-width="120px">
        <n-form-item label="规则名称" path="name">
          <n-input v-model:value="editFormData.name" placeholder="输入规则名称" />
        </n-form-item>
        <n-form-item label="规则类型" path="rule_type">
          <n-select v-model:value="editFormData.rule_type" :options="ruleTypeOptions" />
        </n-form-item>
        <n-form-item label="触发关键词" path="keywords">
          <n-dynamic-tags v-model:value="editFormData.keywords" />
        </n-form-item>
        <n-form-item label="文件匹配模式" path="file_patterns">
          <n-dynamic-tags v-model:value="editFormData.file_patterns" />
        </n-form-item>
        <n-form-item label="提示词模板" path="prompt_template">
          <n-input
            v-model:value="editFormData.prompt_template"
            type="textarea"
            :rows="4"
            placeholder="使用 {{ keyword }} 等变量"
          />
        </n-form-item>
        <n-form-item label="优先级" path="priority">
          <n-slider v-model:value="editFormData.priority" :min="0" :max="10" />
        </n-form-item>
        <n-form-item label="规则描述" path="description">
          <n-input v-model:value="editFormData.description" type="textarea" :rows="2" />
        </n-form-item>
        <n-form-item label="启用规则" path="enabled">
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
import { NButton, NTag, NSpace, useMessage, useDialog } from 'naive-ui'
import { SettingsOutline, AddOutline, CreateOutline, TrashOutline } from '@vicons/ionicons5'
import { rulesApi } from '@/api/rules'

const message = useMessage()
const dialog = useDialog()

// 数据状态
const loading = ref(false)
const submitting = ref(false)
const rules = ref([])

// 筛选条件
const filters = reactive({
  rule_type: null,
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
    loadRules()
  },
  onUpdatePageSize: pageSize => {
    pagination.pageSize = pageSize
    pagination.page = 1
    loadRules()
  }
})

// 选项
const ruleTypeOptions = [
  { label: '安全', value: 'security' },
  { label: '质量', value: 'quality' },
  { label: '性能', value: 'performance' },
  { label: '逻辑', value: 'logic' },
  { label: '自定义', value: 'custom' }
]

const statusOptions = [
  { label: '已启用', value: true },
  { label: '已禁用', value: false }
]

// 表格列
const columns = [
  { title: 'ID', key: 'id', width: 60 },
  { title: '规则名称', key: 'name', minWidth: 150 },
  {
    title: '类型',
    key: 'rule_type',
    width: 100,
    render: row => {
      const typeMap = {
        security: { label: '安全', type: 'error' },
        quality: { label: '质量', type: 'info' },
        performance: { label: '性能', type: 'warning' },
        logic: { label: '逻辑', type: 'default' },
        custom: { label: '自定义', type: 'default' }
      }
      const config = typeMap[row.rule_type] || typeMap.custom
      return h(NTag, { type: config.type }, { default: () => config.label })
    }
  },
  {
    title: '关键词',
    key: 'keywords',
    minWidth: 150,
    render: row => {
      try {
        const keywords = JSON.parse(row.keywords)
        return keywords.slice(0, 3).join(', ') + (keywords.length > 3 ? '...' : '')
      } catch {
        return '-'
      }
    }
  },
  {
    title: '文件模式',
    key: 'file_patterns',
    width: 120,
    render: row => row.file_patterns?.length || '-'
  },
  { title: '优先级', key: 'priority', width: 80 },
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
  rule_type: 'security',
  keywords: [],
  file_patterns: [],
  prompt_template: '',
  priority: 5,
  description: '',
  enabled: true,
  project_id: null
})

const editFormData = reactive({
  id: null,
  name: '',
  rule_type: '',
  keywords: [],
  file_patterns: [],
  prompt_template: '',
  priority: 5,
  description: '',
  enabled: true
})

const formRules = {
  name: { required: true, message: '请输入规则名称', trigger: 'blur' },
  rule_type: { required: true, message: '请选择规则类型', trigger: 'change' },
  prompt_template: { required: true, message: '请输入提示词模板', trigger: 'blur' }
}

// 加载规则列表
const loadRules = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      ...filters
    }
    // 移除空值
    Object.keys(params).forEach(key => params[key] === null && delete params[key])

    const response = await rulesApi.getRules(params)
    rules.value = response.data
    pagination.total = response.total || 0
  } catch (error) {
    message.error('加载规则列表失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

// 重置筛选
const resetFilters = () => {
  filters.rule_type = null
  filters.enabled = null
  pagination.page = 1
  loadRules()
}

// 创建规则
const handleCreate = async () => {
  try {
    await formRef.value?.validate()
    submitting.value = true
    await rulesApi.createRule(formData)
    message.success('规则创建成功')
    showCreateModal.value = false
    resetForm()
    loadRules()
  } catch (error) {
    if (error.errors) {
      // 表单验证错误
      return
    }
    message.error('创建失败: ' + error.message)
  } finally {
    submitting.value = false
  }
}

// 打开编辑弹窗
const openEditModal = row => {
  Object.assign(editFormData, {
    id: row.id,
    name: row.name,
    rule_type: row.rule_type,
    keywords: JSON.parse(row.keywords || '[]'),
    file_patterns: row.file_patterns || [],
    prompt_template: row.prompt_template,
    priority: row.priority,
    description: row.description || '',
    enabled: row.enabled
  })
  showEditModal.value = true
}

// 更新规则
const handleUpdate = async () => {
  try {
    await editFormRef.value?.validate()
    submitting.value = true
    await rulesApi.updateRule(editFormData.id, editFormData)
    message.success('规则更新成功')
    showEditModal.value = false
    loadRules()
  } catch (error) {
    if (error.errors) {
      return
    }
    message.error('更新失败: ' + error.message)
  } finally {
    submitting.value = false
  }
}

// 删除规则
const handleDelete = row => {
  dialog.warning({
    title: '确认删除',
    content: `确定要删除规则 "${row.name}" 吗？此操作不可恢复。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await rulesApi.deleteRule(row.id)
        message.success('规则删除成功')
        loadRules()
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
    rule_type: 'security',
    keywords: [],
    file_patterns: [],
    prompt_template: '',
    priority: 5,
    description: '',
    enabled: true,
    project_id: null
  })
  formRef.value?.restoreValidation()
}

onMounted(() => {
  loadRules()
})
</script>

<style scoped>
.rules-management {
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
