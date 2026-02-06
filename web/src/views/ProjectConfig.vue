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
          :rules="formRules"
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

          <el-form-item label="编程语言" prop="language">
            <el-select
              v-model="formData.language"
              placeholder="请选择项目主要编程语言"
              filterable
              allow-create
              clearable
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
              选择项目主要使用的编程语言，用于选择合适的代码审查提示词模板
            </div>
          </el-form-item>

          <el-form-item label="项目架构" prop="architecture">
            <el-select
              v-model="formData.architecture"
              placeholder="请选择项目架构类型"
              filterable
              allow-create
              clearable
              style="width: 100%"
            >
              <el-option
                v-for="arch in architectureOptions"
                :key="arch.value"
                :label="arch.label"
                :value="arch.value"
              />
            </el-select>
            <div class="form-tip">
              选择项目的架构类型，如单体应用、微服务、Serverless 等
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
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Setting, Check, RefreshLeft } from '@element-plus/icons-vue'
import { projectApi } from '@/api/projects'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const submitting = ref(false)
const project = ref(null)
const formRef = ref(null)

const formData = reactive({
  language: '',
  architecture: ''
})

const formRules = {
  // language 和 architecture 都是可选的，所以不需要验证规则
}

// 编程语言选项
const languageOptions = [
  { label: 'Java', value: 'Java' },
  { label: 'Python', value: 'Python' },
  { label: 'JavaScript', value: 'JavaScript' },
  { label: 'TypeScript', value: 'TypeScript' },
  { label: 'Vue2', value: 'Vue2' },
  { label: 'Vue3', value: 'Vue3' },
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

// 项目架构选项
const architectureOptions = [
  { label: 'Spring Boot', value: 'Spring Boot' },
  { label: 'Spring MVC', value: 'Spring MVC' },
  { label: 'TypeScript', value: 'TypeScript' },
  { label: 'JavaScript', value: 'JavaScript' },
  { label: '单体应用 (Monolith)', value: 'monolith' },
  { label: '微服务 (Microservices)', value: 'microservices' },
  { label: 'Serverless', value: 'serverless' },
  { label: 'MVC', value: 'mvc' },
  { label: 'MVVM', value: 'mvvm' },
  { label: '分层架构 (Layered)', value: 'layered' },
  { label: '事件驱动 (Event-Driven)', value: 'event-driven' },
  { label: 'Clean Architecture', value: 'clean' }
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
    project.value = response  // API 直接返回项目对象，不需要 .data

    // 初始化表单数据
    formData.language = project.value.language || ''
    formData.architecture = project.value.architecture || ''
  } catch (error) {
    console.error('加载项目详情失败:', error)
    ElMessage.error(error.response?.data?.error || '加载项目详情失败')
  } finally {
    loading.value = false
  }
}

// 提交表单
const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) {
    return
  }

  const projectId = route.params.id
  submitting.value = true

  try {
    const response = await projectApi.updateConfig(projectId, {
      language: formData.language || null,
      architecture: formData.architecture || null
    })

    ElMessage.success('配置保存成功')

    // 更新本地项目数据
    if (response.data.project) {
      Object.assign(project.value, response.data.project)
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
  formData.language = project.value?.language || ''
  formData.architecture = project.value?.architecture || ''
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
