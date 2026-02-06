<template>
  <div class="login-container">
    <el-card class="login-card" shadow="always">
      <div class="login-header">
        <h1>AI Code Review</h1>
        <p>智能代码质量分析平台</p>
      </div>

      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        @submit.prevent="handleLogin"
        class="login-form"
        label-position="top"
      >
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="formData.username"
            placeholder="请输入用户名"
            :disabled="loading"
            autocomplete="username"
            size="large"
            clearable
          >
            <template #prefix>
              <el-icon><IconEpUser /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input
            v-model="formData.password"
            type="password"
            placeholder="请输入密码"
            :disabled="loading"
            autocomplete="current-password"
            size="large"
            show-password
          >
            <template #prefix>
              <el-icon><IconEpLock /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-alert
          v-if="error"
          :title="error"
          type="error"
          :closable="false"
          show-icon
          style="margin-bottom: 20px"
        />

        <el-form-item>
          <el-button
            type="primary"
            native-type="submit"
            :loading="loading"
            size="large"
            style="width: 100%"
          >
            {{ loading ? "登录中..." : "登录" }}
          </el-button>
        </el-form-item>
      </el-form>

      <div class="login-footer"></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = useRouter();
const authStore = useAuthStore();

const formRef = ref();
const loading = ref(false);
const error = ref("");

const formData = reactive({
  username: "",
  password: "",
});

const formRules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
};

const handleLogin = async () => {
  if (!formRef.value) return;

  try {
    await formRef.value.validate();
  } catch {
    return;
  }

  error.value = "";
  loading.value = true;

  try {
    const success = await authStore.login(formData.username, formData.password);

    if (success) {
      ElMessage.success("登录成功");
      router.push("/");
    } else {
      error.value = authStore.error || "用户名或密码错误";
    }
  } catch (err) {
    error.value = "登录失败，请稍后重试";
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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
  color: #2c3e50;
  font-weight: 700;
}

.login-header p {
  margin: 0;
  color: #7f8c8d;
  font-size: 0.875rem;
}

.login-form {
  margin-top: 1.5rem;
}

.login-footer {
  margin-top: 2rem;
  text-align: center;
  padding-top: 1.5rem;
  border-top: 1px solid #ecf0f1;
}

.login-footer p {
  margin: 0;
  font-size: 0.75rem;
  color: #95a5a6;
}
</style>
