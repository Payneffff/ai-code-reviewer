<template>
  <el-container class="main-layout">
    <!-- 顶部导航栏 -->
    <el-header class="app-header">
      <div class="header-content">
        <!-- Logo 和标题 -->
        <div class="logo-section">
          <el-icon class="logo-icon" :size="28" color="#409EFF">
            <IconEpPlatform />
          </el-icon>
          <h1 class="app-title">AI Code Review</h1>
        </div>

        <!-- 导航菜单 -->
        <el-menu
          :default-active="activeMenu"
          mode="horizontal"
          :ellipsis="false"
          router
          class="app-nav"
        >
          <el-menu-item index="/">
            <el-icon><IconEpHomeFilled /></el-icon>
            <span>仪表盘</span>
          </el-menu-item>
          <el-menu-item index="/logs">
            <el-icon><IconEpDocument /></el-icon>
            <span>审查日志</span>
          </el-menu-item>
          <el-menu-item index="/statistics">
            <el-icon><IconEpDataAnalysis /></el-icon>
            <span>统计分析</span>
          </el-menu-item>
          <el-sub-menu index="settings">
            <template #title>
              <el-icon><IconEpSetting /></el-icon>
              <span>设置</span>
            </template>
            <el-menu-item index="/settings/notification">
              <el-icon><IconEpBell /></el-icon>
              通知配置
            </el-menu-item>
          </el-sub-menu>
        </el-menu>

        <!-- 用户信息 -->
        <div class="user-section">
          <el-dropdown @command="handleUserCommand" trigger="click">
            <div class="user-info">
              <el-avatar class="user-avatar" :size="32">
                <el-icon><IconEpUser /></el-icon>
              </el-avatar>
              <span class="username">{{ authStore.username || "Guest" }}</span>
              <el-icon class="dropdown-icon"><IconEpArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <el-icon><IconEpUser /></el-icon>
                  <span>当前用户</span>
                  <span style="color: var(--text-secondary); margin-left: 8px;">{{ authStore.username || "Guest" }}</span>
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><IconEpSwitchButton /></el-icon>
                  <span>退出登录</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </el-header>

    <!-- 主内容区 -->
    <el-main class="app-main">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </el-main>

    <!-- 页脚 -->
    <el-footer class="app-footer">
      <div class="footer-content">
        <p>&copy; 2026 Easy-AI-CodeReview. All rights reserved.</p>
        <p class="footer-links">
          <a href="https://github.com" target="_blank">Documentation</a>
          <span>•</span>
          <a href="https://github.com" target="_blank">Support</a>
        </p>
      </div>
    </el-footer>
  </el-container>
</template>

<script setup>
import { computed } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { ElMessage, ElMessageBox } from "element-plus";

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();

const activeMenu = computed(() => route.path);

const handleUserCommand = async (command) => {
  if (command === "logout") {
    handleLogout();
  }
};

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm("确定要退出登录吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });
    authStore.logout();
    ElMessage.success("已退出登录");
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
  background-color: var(--bg-color, #f5f7fa);
}

/* ==================== 顶部导航栏 ==================== */
.app-header {
  background: linear-gradient(135deg, #1e3a8a 0%, #2c3e50 100%);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  padding: 0;
  height: 64px;
  position: sticky;
  top: 0;
  z-index: 1000;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 24px;
  max-width: 1600px;
  margin: 0 auto;
  width: 100%;
}

/* Logo 区域 */
.logo-section {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
   50% {
    opacity: 0.7;
  }
}

.app-title {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  color: white;
  letter-spacing: 0.5px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

/* 导航菜单 */
.app-nav {
  flex: 1;
  margin: 0 32px;
  background-color: transparent;
  border-bottom: none;
}

:deep(.app-nav .el-menu-item) {
  color: #ecf0f1;
  border-bottom: 2px solid transparent;
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 6px;
  height: 64px;
  line-height: 64px;
  transition: all 0.3s ease;
}

:deep(.app-nav .el-menu-item .el-icon) {
  font-size: 18px;
}

:deep(.app-nav .el-menu-item:hover) {
  background-color: rgba(52, 152, 219, 0.1);
  color: #66b1ff;
}

:deep(.app-nav .el-menu-item.is-active) {
  background-color: rgba(52, 152, 219, 0.15);
  color: #66b1ff;
  border-bottom-color: #66b1ff;
}

/* 子菜单 */
:deep(.app-nav .el-sub-menu__title) {
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 6px;
  color: #ecf0f1;
}

/* 用户区域 */
.user-section {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.user-info:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.user-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.username {
  font-size: 14px;
  color: #ecf0f1;
  font-weight: 500;
}

.dropdown-icon {
  font-size: 12px;
  color: #909399;
  transition: transform 0.3s ease;
}

/* ==================== 主内容区 ==================== */
.app-main {
  flex: 1;
  width: 100%;
  padding: 24px;
  max-width: 1600px;
  margin: 0 auto;
}

/* 页面切换动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

/* ==================== 页脚 ==================== */
.app-footer {
  background-color: white;
  border-top: 1px solid var(--border-color-light);
  padding: 20px 0;
  margin-top: auto;
}

.footer-content {
  text-align: center;
}

.app-footer p {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.footer-links {
  margin-top: 8px;
}

.footer-links a {
  color: var(--text-secondary);
  text-decoration: none;
  margin: 0 8px;
  transition: color 0.2s ease;
}

.footer-links a:hover {
  color: var(--primary-color);
}

/* ==================== 响应式设计 ==================== */
@media (max-width: 768px) {
  .header-content {
    padding: 0 16px;
  }

  .logo-section {
    gap: 8px;
  }

  .app-title {
    font-size: 16px;
  }

  .app-nav {
    margin: 0 16px;
    display: none; /* 移动端可以改为汉堡菜单 */
  }

  .user-info {
    padding: 4px 8px;
  }

  .username {
    display: none; /* 移动端隐藏用户名 */
  }

  .app-main {
    padding: 16px;
  }

  .footer-content {
    padding: 0 16px;
  }
}
</style>
