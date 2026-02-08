<template>
  <div class="login-container">
    <n-card
      class="login-card"
      :bordered="false"
    >
      <div class="login-header">
        <h1>AI Code Review</h1>
        <p>智能代码质量分析平台</p>
      </div>

      <n-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        class="login-form"
        label-placement="top"
        size="large"
        @submit.prevent="handleLogin"
      >
        <n-form-item
          label="用户名"
          path="username"
        >
          <n-input
            v-model:value="formData.username"
            placeholder="请输入用户名"
            :disabled="loading"
            autocomplete="username"
            clearable
          >
            <template #prefix>
              <n-icon><Person /></n-icon>
            </template>
          </n-input>
        </n-form-item>

        <n-form-item
          label="密码"
          path="password"
        >
          <n-input
            v-model:value="formData.password"
            type="password"
            placeholder="请输入密码"
            :disabled="loading"
            autocomplete="current-password"
            show-password-on="click"
          >
            <template #prefix>
              <n-icon><LockClosed /></n-icon>
            </template>
          </n-input>
        </n-form-item>

        <n-alert
          v-if="error"
          :title="error"
          type="error"
          :closable="false"
          style="margin-bottom: 20px"
        />

        <n-form-item>
          <n-button
            type="primary"
            attr-type="submit"
            :loading="loading"
            size="large"
            block
            strong
          >
            {{ loading ? "登录中..." : "登录" }}
          </n-button>
        </n-form-item>
      </n-form>

      <div class="login-footer" />
    </n-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useMessage } from 'naive-ui'
import { Person, LockClosed } from '@vicons/ionicons5'

const router = useRouter()
const authStore = useAuthStore()
const message = useMessage()

const formRef = ref()
const loading = ref(false)
const error = ref('')

const formData = reactive({
  username: '',
  password: ''
})

const formRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const handleLogin = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
  } catch {
    return
  }

  error.value = ''
  loading.value = true

  try {
    const success = await authStore.login(formData.username, formData.password)

    if (success) {
      message.success('登录成功')
      router.push('/')
    } else {
      error.value = authStore.error || '用户名或密码错误'
    }
  } catch (err) {
    error.value = '登录失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f5f7fa;
  padding: 1rem;
}

.login-card {
  width: 100%;
  max-width: 420px;
}

.login-header {
  text-align: center;
  margin-bottom: 2rem;
}

.login-header h1 {
  margin: 0 0 0.5rem 0;
  font-size: 1.75rem;
  color: #303133;
  font-weight: 700;
}

.login-header p {
  margin: 0;
  color: #606266;
  font-size: 0.875rem;
}

.login-form {
  margin-top: 1.5rem;
}

.login-footer {
  margin-top: 2rem;
  text-align: center;
  padding-top: 1.5rem;
  border-top: 1px solid #ebeef5;
}

.login-footer p {
  margin: 0;
  font-size: 0.75rem;
  color: #909399;
}
</style>
