<template>
  <n-layout class="main-layout" position="absolute">
    <n-layout-header class="app-header" bordered>
      <div class="header-content">
        <div class="logo-section">
          <n-icon :size="24" color="#F97316">
            <CodeSlash />
          </n-icon>
          <span class="app-title">AI Code Review</span>
        </div>

        <n-menu
          v-model:value="activeMenu"
          mode="horizontal"
          :options="menuOptions"
          class="app-nav"
        />

        <div class="user-section">
          <n-dropdown
            trigger="click"
            :options="userDropdownOptions"
            @select="handleUserCommand"
          >
            <div class="user-trigger">
              <n-avatar round :size="28" style="background: #F97316">
                <n-icon><Person /></n-icon>
              </n-avatar>
            </div>
          </n-dropdown>
        </div>
      </div>
    </n-layout-header>

    <n-layout-content class="app-main" content-style="padding: 0;">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </n-layout-content>
  </n-layout>
</template>

<script setup>
import { computed, h, ref, watch } from "vue";
import { useRouter, useRoute, RouterLink } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { useMessage, NIcon } from "naive-ui";
import {
  Home,
  DocumentText,
  TrendingUp,
  CodeSlash,
  Person,
  LogOut,
} from "@vicons/ionicons5";

function renderIcon(icon) {
  return () => h(NIcon, null, { default: () => h(icon) });
}

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();
const message = useMessage();

const activeMenu = ref(route.path);

watch(
  () => route.path,
  (newPath) => {
    activeMenu.value = newPath;
  },
);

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
    label: () =>
      h(RouterLink, { to: "/statistics" }, { default: () => "统计分析" }),
    key: "/statistics",
    icon: renderIcon(TrendingUp),
  },
]);

const userDropdownOptions = computed(() => [
  {
    label: "退出登录",
    key: "logout",
    icon: renderIcon(LogOut),
  },
]);

const handleUserCommand = (key) => {
  if (key === "logout") {
    handleLogout();
  }
};

const handleLogout = () => {
  authStore.logout();
  message.success("已退出登录");
  router.push("/login");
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
  height: 56px;
  padding: 0;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 24px;
  max-width: 1400px;
  margin: 0 auto;
}

.logo-section {
  display: flex;
  align-items: center;
  gap: 8px;
}

.app-title {
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
  margin: 0;
}

.app-nav {
  flex: 1;
  margin: 0 32px;
  background: transparent;
  border: none;
}

.user-trigger {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 4px;
  border-radius: 50%;
  transition: background 0.2s;
}

.user-trigger:hover {
  background: #f3f4f6;
}

.app-main {
  flex: 1;
  width: 100%;
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
  background: #f9fafb;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 768px) {
  .header-content {
    padding: 0 12px;
  }

  .app-nav {
    margin: 0 12px;
  }
}
</style>
