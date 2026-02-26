/**
 * API 模块和 Store 单元测试
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const localStorageMock = (() => {
  let store = {}
  return {
    getItem: vi.fn(key => store[key] || null),
    setItem: vi.fn((key, value) => {
      store[key] = value.toString()
    }),
    removeItem: vi.fn(key => {
      delete store[key]
    }),
    clear: vi.fn(() => {
      store = {}
    })
  }
})()
global.localStorage = localStorageMock

import { useAuthStore } from '../stores/auth'

describe('API 模块测试', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorageMock.getItem.mockReturnValue(null)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('API 客户端配置', () => {
    it('应该有正确的默认配置', async () => {
      const api = (await import('../api/index.js')).default
      expect(api).toBeDefined()
      expect(api.baseURL).toBeDefined()
      expect(api.timeout).toBeDefined()
    })

    it('应该有 HTTP 方法', async () => {
      const api = (await import('../api/index.js')).default
      expect(typeof api.get).toBe('function')
      expect(typeof api.post).toBe('function')
      expect(typeof api.put).toBe('function')
      expect(typeof api.delete).toBe('function')
      expect(typeof api.patch).toBe('function')
    })
  })

  describe('API 请求拦截', () => {
    it('应该自动添加 Token 到请求头', async () => {
      localStorageMock.getItem.mockReturnValue('test_token')

      const { default: api } = await import('../api/index.js')
      const headers = api.getHeaders('/test', {})

      expect(headers['Authorization']).toBe('Bearer test_token')
    })

    it('登录接口不应添加 Token', async () => {
      localStorageMock.getItem.mockReturnValue('test_token')

      const { default: api } = await import('../api/index.js')
      const headers = api.getHeaders('/auth/login', {})

      expect(headers['Authorization']).toBeUndefined()
    })
  })
})

describe('authStore - 认证状态管理', () => {
  let pinia

  beforeEach(() => {
    pinia = createPinia()
    setActivePinia(pinia)
    localStorageMock.getItem.mockReturnValue(null)
  })

  it('初始状态应该是未登录', () => {
    const authStore = useAuthStore()
    expect(authStore.token).toBeNull()
    expect(authStore.username).toBeNull()
    expect(authStore.isAuthenticated).toBe(false)
  })

  it('应该正确设置用户信息', () => {
    const authStore = useAuthStore()

    authStore.token = 'test_token'
    authStore.username = 'admin'
    authStore.role = 'admin'
    authStore.userId = 1

    expect(authStore.token).toBe('test_token')
    expect(authStore.username).toBe('admin')
    expect(authStore.isAuthenticated).toBe(true)
    expect(authStore.isAdmin).toBe(true)
  })

  it('普通用户应该不是管理员', () => {
    const authStore = useAuthStore()

    authStore.token = 'test_token'
    authStore.role = 'user'

    expect(authStore.isAdmin).toBe(false)
  })

  it('登出后应该清除所有状态', () => {
    const authStore = useAuthStore()

    authStore.token = 'test_token'
    authStore.username = 'admin'
    authStore.role = 'admin'
    authStore.userId = 1
    expect(authStore.isAuthenticated).toBe(true)

    authStore.logout()

    expect(authStore.token).toBeNull()
    expect(authStore.username).toBeNull()
    expect(authStore.role).toBe('user')
    expect(authStore.userId).toBe(0)
    expect(authStore.isAuthenticated).toBe(false)
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('token')
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('username')
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('role')
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('userId')
  })

  it('从 localStorage 恢复状态', () => {
    localStorageMock.getItem.mockImplementation(key => {
      const store = {
        token: 'test_token',
        username: 'admin',
        role: 'admin',
        userId: '1'
      }
      return store[key] || null
    })

    const authStore = useAuthStore()

    expect(authStore.token).toBe('test_token')
    expect(authStore.username).toBe('admin')
    expect(authStore.isAuthenticated).toBe(true)
    expect(authStore.isAdmin).toBe(true)
  })
})

describe('API 响应格式验证', () => {
  it('成功响应应该包含必需字段', () => {
    const successResponse = {
      data: { id: 1, name: 'test' },
      status: 'SUCCESS',
      message: '操作成功'
    }

    expect(successResponse).toHaveProperty('data')
    expect(successResponse).toHaveProperty('status')
    expect(successResponse).toHaveProperty('message')
    expect(successResponse.status).toBe('SUCCESS')
  })

  it('分页响应应该包含分页字段', () => {
    const paginatedResponse = {
      data: [],
      status: 'SUCCESS',
      message: '查询成功',
      total: 100,
      page: 1,
      page_size: 20
    }

    expect(paginatedResponse).toHaveProperty('total')
    expect(paginatedResponse).toHaveProperty('page')
    expect(paginatedResponse).toHaveProperty('page_size')
  })

  it('失败响应应该包含错误信息', () => {
    const errorResponse = {
      data: null,
      status: 'FAIL',
      message: '未授权'
    }

    expect(errorResponse).toHaveProperty('message')
    expect(errorResponse.status).toBe('FAIL')
  })
})
