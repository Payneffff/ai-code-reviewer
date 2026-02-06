<template>
  <div class="project-config">
    <el-page-header @back="$router.go(-1)" title="返回">
      <template #content>
        <div class="flex items-center">
          <span class="text-large font-600">项目配置 - {{ project?.name }}</span>
        </div>
      </template>
    </el-page-header>

    <el-divider />

    <div v-loading="loading" style="max-width: 800px; margin: 0 auto;">
      <el-card v-if="project" shadow="never">
        <template #header>
          <div class="card-header">
            <el-icon><Setting /></el-icon>
            <span>项目信息配置</span>
          </div>
        </template>

        <el-form
          ref="formRef"
          :model="formData"
          label-width="120px"
          label-position="left"
        >
          <!-- 项目基本信息（只读） -->
          <el-divider content-position="left">项目基本信息</el-divider>

          <el-form-item label="项目名称">
            <el-input v-model="project.name" disabled />
          </el-form-item>

          <el-form-item label="命名空间">
            <el-input v-model="project.namespace" disabled />
          </el-form-item>

          <el-form-item label="项目地址">
            <el-link :href="project.url" target="_blank" type="primary">
              {{ project.url }}
            </el-link>
          </el-form-item>

          <!-- 可配置信息 -->
          <el-divider content-position="left">代码审查配置</el-divider>

          <el-form-item label="编程语言" prop="languages">
            <el-select
              v-model="formData.languages"
              placeholder="请选择项目使用的编程语言（可多选）"
              filterable
              clearable
              multiple
              collapse-tags
              collapse-tags-tooltip
              style="width: 100%"
            >
              <el-option
                v-for="lang in languageOptions"
                :key="lang.value"
                :label="lang.label"
                :value="lang.value"
              />
            </el-select>
            <div class="form-tip">
              选择项目使用的编程语言，可多选。用于选择合适的代码审查提示词模板
            </div>
          </el-form-item>

          <el-form-item label="框架/架构" prop="frameworks">
            <el-select
              v-model="formData.frameworks"
              placeholder="请选择项目使用的框架或架构（可多选）"
              filterable
              clearable
              multiple
              collapse-tags
              collapse-tags-tooltip
              style="width: 100%"
            >
              <el-option
                v-for="fw in frameworkOptions"
                :key="fw.value"
                :label="fw.label"
                :value="fw.value"
              />
            </el-select>
            <div class="form-tip">
              选择项目使用的框架或架构，可多选。如 Spring Boot、Vue2、Vue3、MVC 等
            </div>
          </el-form-item>

          <el-form-item>
            <el-space>
              <el-button type="primary" @click="handleSubmit" :loading="submitting">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
              <el-button @click="handleReset">
                <el-icon><RefreshLeft /></el-icon>
                重置
              </el-button>
            </el-space>
          </el-form-item>
        </el-form>
      </el-card>

      <el-empty v-else-if="!loading" description="项目不存在" />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Setting, Check, RefreshLeft } from '@element-plus/icons-vue'
import { projectApi } from '@/api/projects'

const route = useRoute()

const loading = ref(false)
const submitting = ref(false)
const project = ref(null)
const formRef = ref(null)

const formData = reactive({
  languages: [],
  frameworks: []
})

// 辅助函数：将字符串或数组转换为数组
const parseStringToArray = (value) => {
  if (!value) return []
  if (Array.isArray(value)) return value
  if (typeof value === 'string') {
    // 尝试解析 JSON 数组
    try {
      const parsed = JSON.parse(value)
      return Array.isArray(parsed) ? parsed : value.split(',').map(s => s.trim()).filter(Boolean)
    } catch {
      // 如果不是 JSON，按逗号分割
      return value.split(',').map(s => s.trim()).filter(Boolean)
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
    ElMessage.error('项目ID不能为空')
    return
  }

  loading.value = true
  try {
    const response = await projectApi.getDetail(projectId)
    project.value = response

    // 初始化表单数据 - 从字符串解析为数组
    formData.languages = parseStringToArray(project.value.language)
    formData.frameworks = parseStringToArray(project.value.architecture)
  } catch (error) {
    console.error('加载项目详情失败:', error)
    ElMessage.error(error.response?.data?.error || '加载项目详情失败')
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
      architecture: formData.frameworks.length > 0 ? JSON.stringify(formData.frameworks) : null
    })

    ElMessage.success('配置保存成功')

    // 更新本地项目数据
    if (response.project) {
      Object.assign(project.value, response.project)
      // 重新解析为数组以保持表单状态
      formData.languages = parseStringToArray(response.project.language)
      formData.frameworks = parseStringToArray(response.project.architecture)
    }
  } catch (error) {
    console.error('保存配置失败:', error)
    ElMessage.error(error.response?.data?.error || '保存配置失败')
  } finally {
    submitting.value = false
  }
}

// 重置表单
const handleReset = () => {
  formData.languages = parseStringToArray(project.value?.language)
  formData.frameworks = parseStringToArray(project.value?.architecture)
  ElMessage.info('表单已重置')
}

onMounted(() => {
  loadProjectDetail()
})
</script>

<style scoped>
.project-config {
  padding: 24px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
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
  font-size: 18px;
}

.font-600 {
  font-weight: 600;
}

:deep(.el-page-header__content) {
  display: flex;
  align-items: center;
}
</style>
