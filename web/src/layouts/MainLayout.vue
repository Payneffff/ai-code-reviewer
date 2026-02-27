<template>
  <n-layout position="absolute">
    <div class="main-layout">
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
            <n-dropdown trigger="click" :options="userDropdownOptions" @select="handleUserCommand">
              <div class="user-trigger">
                <n-avatar round :size="28" style="background: #f97316">
                  <n-icon><Person /></n-icon>
                </n-avatar>
              </div>
            </n-dropdown>
          </div>
        </div>
      </n-layout-header>

      <n-layout-content class="app-main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <div class="app-content">
              <component :is="Component" />
            </div>
          </transition>
        </router-view>
      </n-layout-content>
    </div>
  </n-layout>
</template>

<script setup>
import { computed, h, ref, watch } from 'vue'
import { useRouter, useRoute, RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useMessage, NIcon } from 'naive-ui'
import {
  Home,
  DocumentText,
  TrendingUp,
  CodeSlash,
  Person,
  LogOut,
  People,
  Warning,
  Document,
  Settings,
  List,
  GitBranch,
  CheckmarkCircle,
  BarChart,
  Albums,
  Book
} from '@vicons/ionicons5'

function renderIcon(icon) {
  return () => h(NIcon, null, { default: () => h(icon) })
}

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const message = useMessage()

const activeMenu = ref(route.path)

watch(
  () => route.path,
  newPath => {
    activeMenu.value = newPath
  }
)

const menuOptions = computed(() => {
  const options = [
    {
      label: () => h(RouterLink, { to: '/' }, { default: () => '仪表盘' }),
      key: '/',
      icon: renderIcon(Home)
    },
    {
      label: () => h(RouterLink, { to: '/logs' }, { default: () => '审查日志' }),
      key: '/logs',
      icon: renderIcon(DocumentText)
    },
    {
      label: () => h(RouterLink, { to: '/issues' }, { default: () => '问题列表' }),
      key: '/issues',
      icon: renderIcon(Warning)
    },
    {
      label: () => h(RouterLink, { to: '/statistics' }, { default: () => '数据统计' }),
      key: '/statistics',
      icon: renderIcon(TrendingUp)
    },
    {
      label: () => h(RouterLink, { to: '/reports' }, { default: () => '报告中心' }),
      key: '/reports',
      icon: renderIcon(Document)
    }
  ]

  // 如果是管理员，添加管理菜单
  if (authStore.isAdmin) {
    options.push({
      label: '管理',
      key: 'admin',
      icon: renderIcon(Settings),
      children: [
        {
          label: () => h(RouterLink, { to: '/rules' }, { default: () => '审查规则' }),
          key: '/rules',
          icon: renderIcon(List)
        },
        {
          label: () => h(RouterLink, { to: '/strategies' }, { default: () => '审查策略' }),
          key: '/strategies',
          icon: renderIcon(GitBranch)
        },
        {
          label: () => h(RouterLink, { to: '/false-positive-rules' }, { default: () => '误报规则' }),
          key: '/false-positive-rules',
          icon: renderIcon(CheckmarkCircle)
        },
        {
          label: () => h(RouterLink, { to: '/feedback' }, { default: () => '反馈统计' }),
          key: '/feedback',
          icon: renderIcon(BarChart)
        },
        {
          label: () => h(RouterLink, { to: '/queue' }, { default: () => '队列管理' }),
          key: '/queue',
          icon: renderIcon(Albums)
        },
        {
          label: () => h(RouterLink, { to: '/users' }, { default: () => '用户管理' }),
          key: '/users',
          icon: renderIcon(People)
        }
      ]
    })
  }

  return options
})

const userDropdownOptions = computed(() => [
  {
    label: '用户手册',
    key: 'manual',
    icon: renderIcon(Book)
  },
  {
    label: '退出登录',
    key: 'logout',
    icon: renderIcon(LogOut)
  }
])

const handleUserCommand = key => {
  if (key === 'logout') {
    handleLogout()
  } else if (key === 'manual') {
    router.push('/manual')
  }
}

const handleLogout = () => {
  authStore.logout()
  message.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
.main-layout {
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 1000;
  height: 56px;
  padding: 0;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  flex-shrink: 0;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 24px;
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
  margin: 0 auto;
  background: #f9fafb;
  overflow: hidden;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.app-content {
  padding: 24px;
  height: 100%;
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
