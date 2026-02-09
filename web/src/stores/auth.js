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
      const response = await authApi.login(user, pass)

      token.value = response.data.access_token
      username.value = response.data.username
      role.value = response.data.role
      userId.value = response.data.user_id

      // 保存到 localStorage
      localStorage.setItem('token', response.data.access_token)
      localStorage.setItem('username', response.data.username)
      localStorage.setItem('role', response.data.role)
      localStorage.setItem('userId', response.data.user_id.toString())

      return true
    } catch (err) {
      error.value = err.message || '登录失败'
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
      const response = await authApi.verifyToken()
      username.value = response.data.username
      role.value = response.data.role
      userId.value = response.data.user_id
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
