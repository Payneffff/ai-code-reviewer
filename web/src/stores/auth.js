import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  // 状态
  const token = ref(localStorage.getItem('token') || null)
  const username = ref(localStorage.getItem('username') || null)
  const role = ref(localStorage.getItem('role') || 'user')
  const userId = ref(parseInt(localStorage.getItem('userId') || '0'))
  const loading = ref(false)
  const error = ref(null)

  // 计算属性
  const isAuthenticated = computed(() => !!token.value)
  const isAdmin = computed(() => role.value === 'admin')

  // 方法
  const login = async (user, pass) => {
    loading.value = true
    error.value = null

    try {
      const data = await authApi.login(user, pass)

      token.value = data.access_token
      username.value = data.username
      role.value = data.role
      userId.value = data.user_id

      // 保存到 localStorage
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('username', data.username)
      localStorage.setItem('role', data.role)
      localStorage.setItem('userId', data.user_id.toString())

      return true
    } catch (err) {
      error.value = err.response?.data?.detail || err.response?.data?.error || err.message || '登录失败'
      return false
    } finally {
      loading.value = false
    }
  }

  const logout = () => {
    token.value = null
    username.value = null
    role.value = 'user'
    userId.value = 0
    error.value = null

    // 清除 localStorage
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    localStorage.removeItem('role')
    localStorage.removeItem('userId')
  }

  const verifyToken = async () => {
    if (!token.value) return false

    try {
      const data = await authApi.verifyToken()
      username.value = data.username
      role.value = data.role
      userId.value = data.user_id
      return true
    } catch (err) {
      logout()
      return false
    }
  }

  return {
    // 状态
    token,
    username,
    role,
    userId,
    loading,
    error,
    // 计算属性
    isAuthenticated,
    isAdmin,
    // 方法
    login,
    logout,
    verifyToken
  }
})
