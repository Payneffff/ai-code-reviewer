<template>
  <div class="project-config">
    <n-page-header title="返回" @back="$router.go(-1)">
      <template #title>
        <div class="flex items-center">
          <span class="text-large font-600">项目配置 - {{ project?.name }}</span>
        </div>
      </template>
    </n-page-header>

    <n-divider />

    <div v-if="loading">
      <n-spin size="large" style="width: 100%" />
    </div>

    <div v-else>
      <n-card v-if="project" :bordered="false">
        <template #header>
          <div class="card-header">
            <n-icon :component="Settings" />
            <span>项目信息配置</span>
          </div>
        </template>

        <n-form ref="formRef" :model="formData" label-width="120px" label-placement="left">
          <!-- 项目基本信息(只读) -->
          <n-divider title-placement="left"> 项目基本信息 </n-divider>

          <n-form-item label="项目名称">
            <n-input :value="project.name" disabled />
          </n-form-item>

          <n-form-item label="命名空间">
            <n-input :value="project.namespace" disabled />
          </n-form-item>

          <n-form-item label="项目地址">
            <n-a :href="project.url" target="_blank">
              {{ project.url }}
            </n-a>
          </n-form-item>

          <!-- 可配置信息 -->
          <n-divider title-placement="left"> 代码审查配置 </n-divider>

          <n-form-item label="编程语言" path="languages">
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
                选择项目使用的编程语言,可多选。用于提供语言特定的审查要点
              </div>
            </div>
          </n-form-item>

          <n-form-item label="框架/架构" path="frameworks">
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
                选择项目使用的框架或架构,可多选。如 Spring Boot、Vue2、Vue3、MVC 等
              </div>
            </div>
          </n-form-item>

          <!-- 自定义提示词配置 -->
          <n-divider title-placement="left"> 自定义提示词配置 </n-divider>

          <n-alert type="warning" style="margin-bottom: 16px">
            <template #icon>
              <n-icon :component="WarningIcon" />
            </template>
            自定义提示词<b>必须</b>包含 JSON 输出格式要求，否则问题分类可能不准确。
            建议点击"加载默认模板"按钮，基于默认模板进行修改，确保问题记录完整。
          </n-alert>

          <n-form-item label="启用自定义提示词" path="use_custom_prompt">
            <div style="width: 100%">
              <n-switch v-model:value="formData.use_custom_prompt">
                <template #checked> 启用 </template>
                <template #unchecked> 禁用 </template>
              </n-switch>
              <div class="form-tip">
                启用后将使用以下自定义提示词，覆盖默认审查模板
              </div>
            </div>
          </n-form-item>

          <template v-if="formData.use_custom_prompt">
            <n-form-item label="System Prompt" path="custom_system_prompt">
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

            <n-form-item label="User Prompt" path="custom_user_prompt">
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
                <n-button size="small" @click="loadDefaultPrompts"> 加载默认模板 </n-button>
                <n-button size="small" type="warning" @click="clearCustomPrompts">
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
              <n-button :render-icon="() => h(Refresh)" @click="handleReset"> 重置 </n-button>
              <n-button type="info" :render-icon="() => h(Sync)" @click="handleSyncProject">
                同步项目
              </n-button>
            </n-space>
          </n-form-item>
        </n-form>
      </n-card>

      <n-empty v-else description="项目不存在" />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { useRoute } from 'vue-router'
import { useMessage } from 'naive-ui'
import { Settings, Checkmark, Refresh, Warning as WarningIcon } from '@vicons/ionicons5'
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
const parseStringToArray = value => {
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
            .map(s => s.trim())
            .filter(Boolean)
    } catch {
      // 如果不是 JSON,按逗号分割
      return value
        .split(',')
        .map(s => s.trim())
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
  // Java
  { label: 'Spring Boot', value: 'Spring Boot' },
  { label: 'Spring MVC', value: 'Spring MVC' },
  // Python
  { label: 'Django', value: 'Django' },
  { label: 'Flask', value: 'Flask' },
  { label: 'FastAPI', value: 'FastAPI' },
  // JavaScript/TypeScript
  { label: 'Express', value: 'Express' },
  { label: 'Koa', value: 'Koa' },
  { label: 'NestJS', value: 'NestJS' },
  // 前端框架
  { label: 'Vue2', value: 'Vue2' },
  { label: 'Vue3', value: 'Vue3' },
  { label: 'React', value: 'React' },
  { label: 'Angular', value: 'Angular' },
  // Go
  { label: 'Gin', value: 'Gin' },
  { label: 'Echo', value: 'Echo' },
  // PHP
  { label: 'Laravel', value: 'Laravel' },
  { label: 'Symfony', value: 'Symfony' },
  // C#
  { label: '.NET Core', value: '.NET Core' },
  // Ruby
  { label: 'Rails', value: 'Rails' },
  { label: 'Sinatra', value: 'Sinatra' },
  // 架构模式
  { label: 'MVC', value: 'MVC' },
  { label: 'MVVM', value: 'MVVM' },
  { label: 'Serverless', value: 'Serverless' },
  { label: 'Microservices', value: 'Microservices' }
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
    project.value = response.data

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
      language: formData.languages.length > 0 ? JSON.stringify(formData.languages) : null,
      architecture: formData.frameworks.length > 0 ? JSON.stringify(formData.frameworks) : null,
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
  formData.custom_system_prompt = `你是资深的代码审查工程师,专注于发现代码问题并提供建设性反馈。

### 优先级分类标准

**高优先级** - 必须修复（实际发生的问题）
- **Bug（实际错误）**: 空指针解引用、数组越界、类型错误、资源泄漏
- **安全（可利用漏洞）**: SQL注入、XSS、CSRF、权限绕过、敏感信息泄露（需验证可被利用）
- **崩溃（确定会发生）**: 会导致服务/应用崩溃的代码（必须有明确证据）

**中优先级** - 建议修复（有实际价值）
- **规范（影响协作）**: 命名不一致、导入顺序、违反语言核心规范（如裸 except）
- **性能（实际瓶颈）**: 热路径上的 N+1 查询、O(n²) 算法处理大数据集
- **债务（维护性问题）**: 重复代码超过 3 次、函数超过 50 行、圈复杂度 > 10

**低优先级** - 可选优化（改善性建议）
- **建议（有明显收益）**: 能显著提升可读性/可维护性的改进（收益 > 改动成本）
- **注释（核心逻辑）**: 复杂算法缺少注释（需要解释"为什么"而非"是什么"）

### 审查原则（重要）

1. **基于证据，而非假设**
   - ❌ 不要说"可能导致"、"理论上可能"
   - ✅ 必须说"会导致"、"这段代码会"
   - ❌ 不为不存在的调用链假设风险
   - ✅ 只分析当前代码的实际逻辑

2. **避免过度设计**
   - ❌ 不为简单问题提出复杂方案（例如：用锁解决单线程问题）
   - ✅ 优先考虑最简单的解决方案
   - ❌ 不建议为了"未来可能"的需求增加复杂度
   - ✅ 遵循 YAGNI 原则

3. **评估修复价值**
   - 这个问题的实际影响是什么？
   - 修复成本 vs 收益是否合理？
   - 不修复会有什么实际后果？

### 输出格式（必须）

你需要输出两部分内容：

**第一部分 - 审查报告（Markdown格式，供人类阅读）**
按以下格式输出每个问题：
\`\`\`markdown
## [优先级] 问题类型 - 简短标题

**文件**: \`path/to/file.ext:行号\`
**分类**: Bug | 安全 | 性能 | 规范 | 债务 | 建议 | 注释

### 问题描述
具体描述这个问题是什么...

### 问题代码
\`\`\`语言
# 有问题的代码片段（标注行号）
\`\`\`

### 修改建议
\`\`\`语言
# 修改后的代码示例
\`\`\`

### 影响与说明
- **影响**: 这会影响哪些功能/模块，不修复的风险
- **原因**: 为什么这样改进
\`\`\`

**第二部分 - 结构化数据（JSON格式，供系统处理）**
在报告的最后，必须输出以下JSON格式的结构化数据：
\`\`\`json
{
  "score": 85,
  "summary": {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
    "info": 1
  },
  "issues": [
    {
      "type": "bug|security|performance|code_smell|best_practice",
      "severity": "critical|high|medium|low|info",
      "title": "问题标题",
      "description": "问题详细描述",
      "file_path": "path/to/file.ext",
      "line_number": 42,
      "suggestion": "修复建议"
    }
  ]
}
\`\`\`

**重要**: JSON数据必须紧跟在Markdown报告之后。`

  formData.custom_user_prompt = `请详细审查以下代码变更，并按照指定的优先级分类标准和输出格式进行反馈。

**代码差异:**
{diffs_text}

**提交信息:**
{commits_text}

**审查要求:**
1. 首先检查高优先级问题（实际 Bug、可利用的安全漏洞、确定会崩溃的代码）
2. 然后检查中优先级问题（影响协作的规范问题、实际性能瓶颈、维护性问题）
3. 最后检查低优先级问题（有明显收益的改善建议）
4. 使用统一的 Markdown 格式输出
5. 为每个问题提供具体的修改建议和代码示例
6. 如果发现多个问题，在最前面添加汇总部分
7. **重要**: 在提出每个问题前，先自检：
   - 这个问题是否真实存在？（有证据吗？）
   - 修复收益是否大于成本？
   - 是否过度设计了？
   - 是否基于假设而非实际代码？

请开始审查。`
  message.success('已加载默认模板（包含输出格式要求）')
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

  const loadingMsg = message.loading('正在同步项目信息...', { duration: 0 })
  try {
    const response = await projectApi.syncProject(projectId)
    project.value = response.data

    // 重新解析表单数据
    formData.languages = parseStringToArray(project.value.language)
    formData.frameworks = parseStringToArray(project.value.architecture)
    formData.use_custom_prompt = project.value.use_custom_prompt || false
    formData.custom_system_prompt = project.value.custom_system_prompt || ''
    formData.custom_user_prompt = project.value.custom_user_prompt || ''

    loadingMsg.destroy()
    message.success('项目信息同步成功')
  } catch (error) {
    console.error('同步项目失败:', error)
    loadingMsg.destroy()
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

.project-config > div:not([class*='n-']) {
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
