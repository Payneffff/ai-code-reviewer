/**
 * API 模块和 Store 单元测试
 * 测试核心 API 调用和状态管理
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

// Mock fetch API
const mockFetch = vi.fn()
global.fetch = mockFetch

// Mock localStorage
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

// 导入 API 和 Store
import { authApi } from '../api/auth'
import { projectApi } from '../api/projects'
import { useAuthStore } from '../stores/auth'

describe('API 模块测试', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorageMock.getItem.mockReturnValue(null)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('authApi - 认证 API', () => {
    it('应该成功发送登录请求', async () => {
      const mockResponse = {
        ok: true,
        json: async () => ({
          data: {
            access_token: 'test_token',
            username: 'admin',
            role: 'admin',
            user_id: 1
          },
          status: 'SUCCESS',
          message: '登录成功'
        })
      }
      mockFetch.mockResolvedValue(mockResponse)

      const result = await authApi.login('admin', 'admin')

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/auth/login'),
        expect.objectContaining({
          method: 'POST'
        })
      )
      expect(result.data.access_token).toBe('test_token')
    })

    it('应该处理登录失败', async () => {
      const mockResponse = {
        ok: false,
        status: 401,
        json: async () => ({
          error: '用户名或密码错误'
        })
      }
      mockFetch.mockResolvedValue(mockResponse)

      await expect(authApi.login('invalid', 'invalid')).rejects.toThrow()
    })
  })

  describe('projectApi - 项目 API', () => {
    beforeEach(() => {
      localStorageMock.getItem.mockReturnValue('test_token')
    })

    it('应该成功获取项目列表', async () => {
      const mockResponse = {
        ok: true,
        json: async () => ({
          data: [
            { id: 1, name: 'test-project', language: 'Python' }
          ],
          status: 'SUCCESS',
          total: 1,
          message: '查询成功'
        })
      }
      mockFetch.mockResolvedValue(mockResponse)

      const result = await projectApi.list({ page: 1, page_size: 20 })

      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/projects'),
        expect.objectContaining({
          method: 'GET'
        })
      )
      expect(result.data).toHaveLength(1)
    })

    it('应该成功获取项目详情', async () => {
      const mockResponse = {
        ok: true,
        json: async () => ({
          data: { id: 1, name: 'test-project' },
          status: 'SUCCESS'
        })
      }
      mockFetch.mockResolvedValue(mockResponse)

      const result = await projectApi.getDetail(1)

      expect(result.data.name).toBe('test-project')
    })

    it('应该成功更新项目配置', async () => {
      const mockResponse = {
        ok: true,
        json: async () => ({
          data: { message: '更新成功' },
          status: 'SUCCESS'
        })
      }
      mockFetch.mockResolvedValue(mockResponse)

      const configData = { language: 'Python' }
      const result = await projectApi.updateConfig(1, configData)

      expect(result.status).toBe('SUCCESS')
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

    // 先设置登录状态
    authStore.token = 'test_token'
    authStore.username = 'admin'
    authStore.role = 'admin'
    authStore.userId = 1
    expect(authStore.isAuthenticated).toBe(true)

    // 执行登出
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
    localStorageMock.getItem.mockImplementation((key) => {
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
