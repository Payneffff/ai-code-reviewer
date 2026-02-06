<template>
  <n-layout class="main-layout" position="absolute">
    <!-- 顶部导航栏 -->
    <n-layout-header class="app-header" bordered>
      <div class="header-content">
        <!-- Logo 和标题 -->
        <div class="logo-section">
          <n-icon class="logo-icon" :size="28" color="#009688">
            <CodeSlash />
          </n-icon>
          <h1 class="app-title">AI Code Review</h1>
        </div>

        <!-- 导航菜单 -->
        <n-menu
          v-model:value="activeMenu"
          mode="horizontal"
          :options="menuOptions"
          class="app-nav"
        />

        <!-- 用户信息 -->
        <div class="user-section">
          <n-dropdown
            trigger="click"
            :options="userDropdownOptions"
            @select="handleUserCommand"
          >
            <div class="user-trigger">
              <n-avatar round :size="32">
                <n-icon><Person /></n-icon>
              </n-avatar>
              <span class="username">{{ authStore.username || "Guest" }}</span>
              <n-icon><ChevronDown /></n-icon>
            </div>
          </n-dropdown>
        </div>
      </div>
    </n-layout-header>

    <!-- 主内容区 -->
    <n-layout-content class="app-main" content-style="padding: 0;">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </n-layout-content>

    <!-- 页脚 -->
    <n-layout-footer class="app-footer" bordered>
      <div class="footer-content">
        <n-text depth="3"
          >&copy; 2026 Easy-AI-CodeReview. All rights reserved.</n-text
        >
        <div class="footer-links">
          <n-a href="https://github.com" target="_blank">Documentation</n-a>
          <n-text depth="3">•</n-text>
          <n-a href="https://github.com" target="_blank">Support</n-a>
        </div>
      </div>
    </n-layout-footer>
  </n-layout>
</template>

<script setup>
import { computed, h, ref, watch } from "vue";
import { useRouter, useRoute, RouterLink } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { useDialog, useMessage, NIcon } from "naive-ui";
import {
  Home,
  DocumentText,
  TrendingUp,
  CodeSlash,
  Person,
  ChevronDown,
  LogOut,
} from "@vicons/ionicons5";

function renderIcon(icon) {
  return () => h(NIcon, null, { default: () => h(icon) });
}

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();
const dialog = useDialog();
const message = useMessage();

const activeMenu = ref(route.path);

// 监听路由变化，更新菜单选中状态
watch(() => route.path, (newPath) => {
  activeMenu.value = newPath;
});

// 菜单选项
const menuOptions = computed(() => [
  {
    label: () => h(RouterLink, { to: "/" }, { default: () => "仪表盘" }),
    key: "/",
    icon: renderIcon(Home),
  },
  {
    label: () => h(RouterLink, { to: "/logs" }, { default: () => "审查日志" }),
    key: "/logs",
    icon: renderIcon(DocumentText),
  },
  {
    label: () => h(RouterLink, { to: "/statistics" }, { default: () => "统计分析" }),
    key: "/statistics",
    icon: renderIcon(TrendingUp),
  },
]);

// 用户下拉菜单选项
const userDropdownOptions = computed(() => [
  {
    label: "当前用户",
    key: "current-user",
    disabled: true,
    type: "group",
    children: [
      {
        label: authStore.username || "Guest",
        key: "username",
        disabled: true,
      },
    ],
  },
  {
    type: "divider",
    key: "d1",
  },
  {
    label: "退出登录",
    key: "logout",
  },
]);

const handleUserCommand = (key) => {
  if (key === "logout") {
    handleLogout();
  }
};

const handleLogout = () => {
  dialog.warning({
    title: "提示",
    content: "确定要退出登录吗？",
    positiveText: "确定",
    negativeText: "取消",
    onPositiveClick: () => {
      authStore.logout();
      message.success("已退出登录");
      router.push("/login");
    },
  });
};
</script>

<style scoped>
.main-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 1000;
  height: 64px;
  padding: 0;
  background-color: #ffffff;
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

.logo-section {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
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
  color: #303133;
}

.app-nav {
  flex: 1;
  margin: 0 32px;
  background-color: transparent;
  border-bottom: none;
}

.user-section {
  display: flex;
  align-items: center;
}

.user-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.user-trigger:hover {
  background-color: #f5f7fa;
}

.username {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.dropdown-icon {
  font-size: 12px;
  color: #909399;
}

.app-main {
  flex: 1;
  width: 100%;
  padding: 24px;
  max-width: 1600px;
  margin: 0 auto;
  background-color: #f5f7fa;
}

.fade-enter-active,
.fade-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

.app-footer {
  padding: 20px 0;
  margin-top: auto;
  background-color: #ffffff;
}

.footer-content {
  text-align: center;
}

.footer-links {
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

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
  }

  .user-trigger {
    padding: 4px 8px;
  }

  .username {
    display: none;
  }

  .app-main {
    padding: 16px;
  }
}
</style>
