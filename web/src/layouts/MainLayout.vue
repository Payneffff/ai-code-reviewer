<template>
  <el-container class="main-layout">
    <el-header class="app-header">
      <div class="header-content">
        <h1 class="app-title">AI Code Review</h1>
        <el-menu
          :default-active="activeMenu"
          mode="horizontal"
          :ellipsis="false"
          router
          class="app-nav"
        >
          <el-menu-item index="/">仪表盘</el-menu-item>
          <el-menu-item index="/logs">审查日志</el-menu-item>
          <el-menu-item index="/statistics">统计分析</el-menu-item>
          <el-sub-menu index="settings">
            <template #title>设置</template>
            <el-menu-item index="/settings/notification">通知配置</el-menu-item>
          </el-sub-menu>
        </el-menu>
        <div class="user-info">
          <span class="username">{{ authStore.username || "Guest" }}</span>
          <el-button @click="handleLogout" type="danger" size="small" plain
            >退出</el-button
          >
        </div>
      </div>
    </el-header>
    <el-main class="app-main">
      <router-view />
    </el-main>
    <el-footer class="app-footer">
      <p>&copy; 2026 Easy-AI-CodeReview. All rights reserved.</p>
    </el-footer>
  </el-container>
</template>

<script setup>
import { computed } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();

const activeMenu = computed(() => route.path);

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm("确定要退出登录吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });
    authStore.logout();
    router.push("/login");
  } catch {
    // 用户取消
  }
};
</script>

<style scoped>
.main-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  background-color: #2c3e50;
  padding: 0;
  height: 60px;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 2rem;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
}

.app-title {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 600;
  color: white;
  white-space: nowrap;
}

.app-nav {
  flex: 1;
  margin: 0 2rem;
  background-color: transparent;
  border-bottom: none;
}

:deep(.app-nav .el-menu-item) {
  color: #ecf0f1;
  border-bottom: 2px solid transparent;
}

:deep(.app-nav .el-menu-item:hover) {
  background-color: #34495e;
  color: #3498db;
}

:deep(.app-nav .el-menu-item.is-active) {
  background-color: #34495e;
  color: #3498db;
  border-bottom-color: #3498db;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.username {
  font-size: 0.875rem;
  color: #ecf0f1;
  white-space: nowrap;
}

.app-main {
  flex: 1;
  width: 100%;
  padding: 2rem;
}

.app-footer {
  background-color: #ecf0f1;
  color: #7f8c8d;
  text-align: center;
  border-top: 1px solid #e4e7ed;
}

.app-footer p {
  margin: 0;
  font-size: 0.875rem;
}

@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    gap: 1rem;
    padding: 0 1rem;
  }

  .app-nav {
    margin: 0;
    width: 100%;
  }

  .user-info {
    width: 100%;
    justify-content: center;
  }

  .app-main {
    padding: 1rem;
  }
}
</style>
