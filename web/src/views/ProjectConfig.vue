<template>
  <div class="project-config">
    <n-page-header
      title="返回"
      @back="$router.go(-1)"
    >
      <template #title>
        <div class="flex items-center">
          <span class="text-large font-600">项目配置 - {{ project?.name }}</span>
        </div>
      </template>
    </n-page-header>

    <n-divider />

    <div v-if="loading">
      <n-spin
        size="large"
        style="width: 100%"
      />
    </div>

    <div v-else>
      <n-card
        v-if="project"
        :bordered="false"
      >
        <template #header>
          <div class="card-header">
            <n-icon :component="Settings" />
            <span>项目信息配置</span>
          </div>
        </template>

        <n-form
          ref="formRef"
          :model="formData"
          label-width="120px"
          label-placement="left"
        >
          <!-- 项目基本信息(只读) -->
          <n-divider title-placement="left">
            项目基本信息
          </n-divider>

          <n-form-item label="项目名称">
            <n-input
              :value="project.name"
              disabled
            />
          </n-form-item>

          <n-form-item label="命名空间">
            <n-input
              :value="project.namespace"
              disabled
            />
          </n-form-item>

          <n-form-item label="项目地址">
            <n-a
              :href="project.url"
              target="_blank"
            >
              {{ project.url }}
            </n-a>
          </n-form-item>

          <!-- 可配置信息 -->
          <n-divider title-placement="left">
            代码审查配置
          </n-divider>

          <n-form-item
            label="编程语言"
            path="languages"
          >
            <div style="width: 100%">
              <n-select
                v-model:value="formData.languages"
                placeholder="请选择项目使用的编程语言(可多选)"
                filterable
                clearable
                multiple
                :options="languageOptions"
              />
              <div class="form-tip">
                选择项目使用的编程语言,可多选。用于选择合适的代码审查提示词模板
              </div>
            </div>
          </n-form-item>

          <n-form-item
            label="框架/架构"
            path="frameworks"
          >
            <div style="width: 100%">
              <n-select
                v-model:value="formData.frameworks"
                placeholder="请选择项目使用的框架或架构(可多选)"
                filterable
                clearable
                multiple
                :options="frameworkOptions"
              />
              <div class="form-tip">
                选择项目使用的框架或架构,可多选。如 Spring Boot、Vue2、Vue3、MVC
                等
              </div>
            </div>
          </n-form-item>

          <!-- 自定义提示词配置 -->
          <n-divider title-placement="left">
            自定义提示词配置
          </n-divider>

          <n-form-item
            label="启用自定义提示词"
            path="use_custom_prompt"
          >
            <div style="width: 100%">
              <n-switch v-model:value="formData.use_custom_prompt">
                <template #checked>
                  启用
                </template>
                <template #unchecked>
                  禁用
                </template>
              </n-switch>
              <div class="form-tip">
                启用后将使用以下自定义提示词，覆盖全局配置和语言/框架匹配规则
              </div>
            </div>
          </n-form-item>

          <template v-if="formData.use_custom_prompt">
            <n-form-item
              label="System Prompt"
              path="custom_system_prompt"
            >
              <div style="width: 100%">
                <n-input
                  v-model:value="formData.custom_system_prompt"
                  type="textarea"
                  placeholder="定义 AI 的角色和行为准则（留空则使用通用模板）"
                  :autosize="{ minRows: 6, maxRows: 15 }"
                  show-count
                  :maxlength="10000"
                />
                <div class="form-tip">
                  System Prompt 定义 AI 的审查风格、关注重点和输出格式。建议基于全局模板修改
                </div>
              </div>
            </n-form-item>

            <n-form-item
              label="User Prompt"
              path="custom_user_prompt"
            >
              <div style="width: 100%">
                <n-input
                  v-model:value="formData.custom_user_prompt"
                  type="textarea"
                  placeholder="定义审查任务的具体要求（支持 {diffs_text} 和 {commits_text} 变量）"
                  :autosize="{ minRows: 4, maxRows: 10 }"
                  show-count
                  :maxlength="10000"
                />
                <div class="form-tip">
                  可用变量：{'{diffs_text}'} - 代码差异内容，{'{commits_text}'} - 提交信息
                </div>
              </div>
            </n-form-item>

            <n-form-item>
              <n-space>
                <n-button
                  size="small"
                  @click="loadDefaultPrompts"
                >
                  加载默认模板
                </n-button>
                <n-button
                  size="small"
                  type="warning"
                  @click="clearCustomPrompts"
                >
                  清空自定义
                </n-button>
              </n-space>
            </n-form-item>
          </template>

          <n-form-item>
            <n-space>
              <n-button
                type="primary"
                :loading="submitting"
                :render-icon="() => h(Checkmark)"
                @click="handleSubmit"
              >
                保存配置
              </n-button>
              <n-button
                :render-icon="() => h(Refresh)"
                @click="handleReset"
              >
                重置
              </n-button>
              <n-button
                type="info"
                :render-icon="() => h(Sync)"
                @click="handleSyncProject"
              >
                同步项目
              </n-button>
            </n-space>
          </n-form-item>
        </n-form>
      </n-card>

      <n-empty
        v-else
        description="项目不存在"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { useRoute } from 'vue-router'
import { useMessage } from 'naive-ui'
import { Settings, Checkmark, Refresh } from '@vicons/ionicons5'
import { projectApi } from '@/api/projects'
import { Sync } from '@vicons/ionicons5'

const route = useRoute()
const message = useMessage()

const loading = ref(false)
const submitting = ref(false)
const project = ref(null)
const formRef = ref(null)

const formData = reactive({
  languages: [],
  frameworks: [],
  use_custom_prompt: false,
  custom_system_prompt: '',
  custom_user_prompt: ''
})

// 辅助函数:将字符串或数组转换为数组
const parseStringToArray = (value) => {
  if (!value) return []
  if (Array.isArray(value)) return value
  if (typeof value === 'string') {
    // 尝试解析 JSON 数组
    try {
      const parsed = JSON.parse(value)
      return Array.isArray(parsed)
        ? parsed
        : value
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
    } catch {
      // 如果不是 JSON,按逗号分割
      return value
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
    }
  }
  return []
}

// 编程语言选项
const languageOptions = [
  { label: 'Java', value: 'Java' },
  { label: 'Python', value: 'Python' },
  { label: 'JavaScript', value: 'JavaScript' },
  { label: 'TypeScript', value: 'TypeScript' },
  { label: 'Vue', value: 'Vue' },
  { label: 'Kotlin', value: 'Kotlin' },
  { label: 'Go', value: 'Go' },
  { label: 'Rust', value: 'Rust' },
  { label: 'C++', value: 'C++' },
  { label: 'C', value: 'C' },
  { label: 'C#', value: 'C#' },
  { label: 'PHP', value: 'PHP' },
  { label: 'Ruby', value: 'Ruby' },
  { label: 'Swift', value: 'Swift' },
  { label: 'Scala', value: 'Scala' },
  { label: 'Dart', value: 'Dart' }
]

// 框架/架构选项
const frameworkOptions = [
  { label: 'Spring Boot', value: 'Spring Boot' },
  { label: 'Spring MVC', value: 'Spring MVC' },
  { label: 'Vue2', value: 'Vue2' },
  { label: 'Vue3', value: 'Vue3' },
  { label: 'Serverless', value: 'Serverless' },
  { label: 'MVC', value: 'MVC' },
  { label: 'MVVM', value: 'MVVM' }
]

// 加载项目详情
const loadProjectDetail = async () => {
  const projectId = route.params.id
  if (!projectId) {
    message.error('项目ID不能为空')
    return
  }

  loading.value = true
  try {
    const response = await projectApi.getDetail(projectId)
    project.value = response

    // 初始化表单数据 - 从字符串解析为数组
    formData.languages = parseStringToArray(project.value.language)
    formData.frameworks = parseStringToArray(project.value.architecture)
    // 初始化自定义提示词字段
    formData.use_custom_prompt = project.value.use_custom_prompt || false
    formData.custom_system_prompt = project.value.custom_system_prompt || ''
    formData.custom_user_prompt = project.value.custom_user_prompt || ''
  } catch (error) {
    console.error('加载项目详情失败:', error)
    message.error(error.response?.data?.error || '加载项目详情失败')
  } finally {
    loading.value = false
  }
}

// 提交表单
const handleSubmit = async () => {
  const projectId = route.params.id
  submitting.value = true

  try {
    // 将数组转换为 JSON 字符串保存
    const response = await projectApi.updateConfig(projectId, {
      language:
        formData.languages.length > 0
          ? JSON.stringify(formData.languages)
          : null,
      architecture:
        formData.frameworks.length > 0
          ? JSON.stringify(formData.frameworks)
          : null,
      use_custom_prompt: formData.use_custom_prompt,
      custom_system_prompt: formData.custom_system_prompt || null,
      custom_user_prompt: formData.custom_user_prompt || null
    })

    message.success('配置保存成功')

    // 更新本地项目数据
    if (response.project) {
      Object.assign(project.value, response.project)
      // 重新解析为数组以保持表单状态
      formData.languages = parseStringToArray(response.project.language)
      formData.frameworks = parseStringToArray(response.project.architecture)
    }
  } catch (error) {
    console.error('保存配置失败:', error)
    message.error(error.response?.data?.error || '保存配置失败')
  } finally {
    submitting.value = false
  }
}

// 重置表单
const handleReset = () => {
  formData.languages = parseStringToArray(project.value?.language)
  formData.frameworks = parseStringToArray(project.value?.architecture)
  formData.use_custom_prompt = project.value?.use_custom_prompt || false
  formData.custom_system_prompt = project.value?.custom_system_prompt || ''
  formData.custom_user_prompt = project.value?.custom_user_prompt || ''
  message.info('表单已重置')
}

// 加载默认提示词模板
const loadDefaultPrompts = () => {
  formData.custom_system_prompt =
    '你是一位经验丰富的代码审查专家，负责审查代码变更。请详细分析代码的质量、可维护性、安全性和性能，并提供具体的改进建议。'
  formData.custom_user_prompt =
    '请详细审查以下代码变更：\n\n{diffs_text}\n\n提交信息：\n{commits_text}\n\n请从以下几个方面进行审查：\n1. 代码质量和可维护性\n2. 潜在的bug或问题\n3. 安全性考虑\n4. 性能优化建议\n5. 最佳实践建议'
  message.success('已加载默认模板')
}

// 清空自定义提示词
const clearCustomPrompts = () => {
  formData.custom_system_prompt = ''
  formData.custom_user_prompt = ''
  message.info('已清空自定义提示词')
}

// 同步项目信息
const handleSyncProject = async () => {
  const projectId = route.params.id
  if (!projectId) {
    message.error('项目ID不能为空')
    return
  }

  try {
    message.loading('正在同步项目信息...', { duration: 0 })
    const response = await projectApi.syncProject(projectId)
    project.value = response

    // 重新解析表单数据
    formData.languages = parseStringToArray(project.value.language)
    formData.frameworks = parseStringToArray(project.value.architecture)
    formData.use_custom_prompt = project.value.use_custom_prompt || false
    formData.custom_system_prompt = project.value.custom_system_prompt || ''
    formData.custom_user_prompt = project.value.custom_user_prompt || ''

    message.success('项目信息同步成功')
  } catch (error) {
    console.error('同步项目失败:', error)
    message.error(error.response?.data?.error || '同步项目失败')
  }
}

onMounted(() => {
  loadProjectDetail()
})
</script>

<style scoped>
.project-config {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.project-config :deep(.n-page-header) {
  padding: 12px 24px;
  flex-shrink: 0;
}

.project-config :deep(.n-divider) {
  margin: 0;
  flex-shrink: 0;
}

.project-config > div:not([class*="n-"]) {
  flex: 1;
  overflow-y: auto;
  padding: 16px 24px;
  min-height: 0;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.5;
}

.flex {
  display: flex;
}

.items-center {
  align-items: center;
}

.text-large {
  font-size: 16px;
  font-weight: 600;
}

.font-600 {
  font-weight: 600;
}

.project-config :deep(.n-form-item) {
  margin-bottom: 16px;
}

.project-config :deep(.n-divider) {
  margin: 16px 0;
}
</style>
