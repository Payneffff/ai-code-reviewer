import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

// 布局组件
import MainLayout from '@/layouts/MainLayout.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    component: MainLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue')
      },
      {
        path: 'logs',
        name: 'ReviewLogs',
        component: () => import('@/views/ReviewLogs.vue')
      },
      {
        path: 'logs/:id',
        name: 'ReviewDetail',
        component: () => import('@/views/ReviewDetail.vue'),
        meta: { title: '审查详情' }
      },
      {
        path: 'statistics',
        name: 'Statistics',
        component: () => import('@/views/DataStatistics.vue'),
        meta: { title: '数据统计' }
      },
      {
        path: 'project/:id',
        name: 'ProjectDetail',
        component: () => import('@/views/ProjectDetail.vue'),
        meta: { title: '项目详情' }
      },
      {
        path: 'project/:id/file-review',
        name: 'FileReview',
        component: () => import('@/views/FileReview.vue'),
        meta: { title: '文件审查' }
      },
      {
        path: 'project/:id/file-review/history',
        name: 'FileReviewHistory',
        component: () => import('@/views/FileReviewHistory.vue'),
        meta: { title: '文件审查历史' }
      },
      {
        path: 'project/:id/chat-review',
        name: 'ChatReview',
        component: () => import('@/views/ChatReview.vue'),
        meta: { title: '对话审查' }
      },
      {
        path: 'project/:id/config',
        name: 'ProjectConfig',
        component: () => import('@/views/ProjectConfig.vue'),
        meta: { title: '项目配置' }
      },
      {
        path: 'settings/notification',
        name: 'NotificationSettings',
        component: () => import('@/views/NotificationSettings.vue'),
        meta: { title: '通知配置' }
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('@/views/Users.vue'),
        meta: { title: '用户管理', adminOnly: true }
      },
      {
        path: 'issues',
        name: 'Issues',
        component: () => import('@/views/Issues.vue'),
        meta: { title: '问题列表' }
      },
      {
        path: 'rules',
        name: 'RulesManagement',
        component: () => import('@/views/RulesManagement.vue'),
        meta: { title: '审查规则管理' }
      },
      {
        path: 'strategies',
        name: 'StrategiesManagement',
        component: () => import('@/views/StrategiesManagement.vue'),
        meta: { title: '审查策略管理' }
      },
      {
        path: 'false-positive-rules',
        name: 'FalsePositiveRules',
        component: () => import('@/views/FalsePositiveRules.vue'),
        meta: { title: '误报规则管理' }
      },
      {
        path: 'feedback',
        name: 'FeedbackStats',
        component: () => import('@/views/FeedbackStats.vue'),
        meta: { title: '反馈统计' }
      },
      {
        path: 'queue',
        name: 'QueueManagement',
        component: () => import('@/views/QueueManagement.vue'),
        meta: { title: '队列管理' }
      },
      {
        path: 'quality',
        name: 'Quality',
        component: () => import('@/views/QualityView.vue'),
        meta: { title: '质量仪表盘' }
      },
      {
        path: 'reports',
        name: 'Reports',
        component: () => import('@/views/Reports.vue'),
        meta: { title: '报告中心' }
      },
      {
        path: 'reports/:id',
        name: 'ReportDetail',
        component: () => import('@/views/ReportDetail.vue'),
        meta: { title: '报告详情' }
      },
      {
        path: 'manual',
        name: 'UserManual',
        component: () => import('@/views/UserManual.vue'),
        meta: { title: '用户手册' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

// 路由守卫 - 验证认证状态
router.beforeEach((to, _from, next) => {
  const authStore = useAuthStore()

  // 设置页面标题
  document.title = to.meta.title ? `${to.meta.title} - AI Code Reviewer` : 'AI Code Reviewer'

  // 不需要认证的页面（登录页）
  if (to.meta.requiresAuth === false) {
    // 如果已登录，访问登录页时重定向到首页
    if (authStore.isAuthenticated && to.name === 'Login') {
      next('/')
    } else {
      next()
    }
    return
  }

  // 需要认证的页面
  if (to.meta.requiresAuth !== false) {
    if (authStore.isAuthenticated) {
      // 已登录，直接放行（Token 有效性在 API 调用时验证）
      next()
    } else {
      // 未登录，跳转到登录页
      next('/login')
    }
    return
  }

  next()
})

export default router
