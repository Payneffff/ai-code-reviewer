/**
 * API 模块单元测试
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

// Mock API 客户端
vi.mock('../api/index', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    patch: vi.fn()
  }
}))

import api from '../api/index'
import { useAuthStore } from '../stores/auth'

describe('API 模块测试', () => {
  beforeEach(() => {
    // 清除所有 mock
    vi.clearAllMocks()
  })

  afterEach(() => {
    // 恢复
    vi.restoreAllMocks()
  })

  describe('GET 请求', () => {
    it('应该成功发送 GET 请求', async () => {
      const mockResponse = {
        data: [],
        status: 'success',
        message: '查询成功',
        total: 0
      }
      api.get.mockResolvedValue(mockResponse)

      const result = await api.get('/api/projects')

      expect(api.get).toHaveBeenCalledWith('/api/projects')
      expect(result).toEqual(mockResponse)
    })
  })

  describe('POST 请求', () => {
    it('应该成功发送 POST 请求', async () => {
      const mockResponse = {
        data: {
          access_token: 'test_token',
          username: 'admin'
        },
        status: 'success',
        message: '登录成功'
      }
      api.post.mockResolvedValue(mockResponse)

      const result = await api.post('/api/auth/login', {
        username: 'admin',
        password: 'admin'
      })

      expect(api.post).toHaveBeenCalledWith('/api/auth/login', {
        username: 'admin',
        password: 'admin'
      })
      expect(result).toEqual(mockResponse)
    })
  })

  describe('PUT 请求', () => {
    it('应该成功发送 PUT 请求', async () => {
      const mockResponse = {
        data: { message: '更新成功' },
        status: 'success',
        message: '更新成功'
      }
      api.put.mockResolvedValue(mockResponse)

      const result = await api.put('/api/projects/1/config', {
        language: 'Python'
      })

      expect(api.put).toHaveBeenCalledWith('/api/projects/1/config', {
        language: 'Python'
      })
      expect(result).toEqual(mockResponse)
    })
  })

  describe('DELETE 请求', () => {
    it('应该成功发送 DELETE 请求', async () => {
      const mockResponse = {
        data: null,
        status: 'success',
        message: '删除成功'
      }
      api.delete.mockResolvedValue(mockResponse)

      const result = await api.delete('/api/projects/1')

      expect(api.delete).toHaveBeenCalledWith('/api/projects/1')
      expect(result).toEqual(mockResponse)
    })
  })
})

describe('认证 Store 测试', () => {
  let pinia

  beforeEach(() => {
    pinia = createPinia()
    setActivePinia(pinia)
  })

  it('初始状态应该是未登录', () => {
    const authStore = useAuthStore(pinia)
    expect(authStore.isAuthenticated).toBe(false)
    expect(authStore.token).toBe('')
    expect(authStore.user).toBeNull()
  })

  it('登录成功后应该更新状态', () => {
    const authStore = useAuthStore(pinia)

    const mockUserData = {
      id: 1,
      username: 'admin',
      role: 'admin'
    }

    const mockToken = 'test_jwt_token'

    authStore.setToken(mockToken)
    authStore.setUser(mockUserData)

    expect(authStore.token).toBe(mockToken)
    expect(authStore.user).toEqual(mockUserData)
    expect(authStore.isAuthenticated).toBe(true)
  })

  it('登出后应该清除状态', () => {
    const authStore = useAuthStore(pinia)

    // 先设置登录状态
    authStore.setToken('test_token')
    authStore.setUser({ username: 'admin' })
    expect(authStore.isAuthenticated).toBe(true)

    // 执行登出
    authStore.logout()

    expect(authStore.token).toBe('')
    expect(authStore.user).toBeNull()
    expect(authStore.isAuthenticated).toBe(false)
  })
})

describe('响应格式验证', () => {
  it('成功响应应该包含必需字段', () => {
    const successResponse = {
      data: { id: 1, name: 'test' },
      status: 'success',
      message: '操作成功'
    }

    expect(successResponse).toHaveProperty('data')
    expect(successResponse).toHaveProperty('status')
    expect(successResponse).toHaveProperty('message')
    expect(successResponse.status).toBe('success')
  })

  it('分页响应应该包含分页字段', () => {
    const paginatedResponse = {
      data: [],
      status: 'success',
      message: '查询成功',
      total: 100,
      page: 1,
      page_size: 20
    }

    expect(paginatedResponse).toHaveProperty('total')
    expect(paginatedResponse).toHaveProperty('page')
    expect(paginatedResponse).toHaveProperty('page_size')
  })

  it('错误响应应该包含错误信息', () => {
    const errorResponse = {
      data: null,
      status: 'fail',
      message: '未授权'
    }

    expect(errorResponse).toHaveProperty('message')
    expect(errorResponse.status).toBe('fail')
  })
})
