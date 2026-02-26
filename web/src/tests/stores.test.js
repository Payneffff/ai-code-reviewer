/**
 * Store 单元测试
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const mockFetch = vi.fn()
global.fetch = mockFetch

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

import { useProjectStore } from '../stores/projects'
import { useReviewStore } from '../stores/review'

describe('ProjectStore', () => {
  let store

  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    store = useProjectStore()
  })

  describe('初始状态', () => {
    it('应该有正确的初始状态', () => {
      expect(store.projects).toEqual([])
      expect(store.currentProject).toBeNull()
      expect(store.stats).toBeNull()
      expect(store.loading).toBe(false)
      expect(store.error).toBeNull()
    })

    it('分页应该有默认值', () => {
      expect(store.pagination.page).toBe(1)
      expect(store.pagination.pageSize).toBe(20)
      expect(store.pagination.total).toBe(0)
    })

    it('计算属性应该正确', () => {
      expect(store.hasProjects).toBe(false)
      expect(store.isLoading).toBe(false)
    })
  })

  describe('updatePagination', () => {
    it('应该更新分页参数', () => {
      store.updatePagination(2, 50)
      expect(store.pagination.page).toBe(2)
      expect(store.pagination.pageSize).toBe(50)
    })

    it('应该只更新页码', () => {
      store.updatePagination(3)
      expect(store.pagination.page).toBe(3)
      expect(store.pagination.pageSize).toBe(20)
    })
  })

  describe('reset', () => {
    it('应该重置所有状态', () => {
      store.projects = [{ id: 1 }]
      store.currentProject = { id: 1 }
      store.stats = { total: 100 }
      store.error = 'some error'
      store.pagination = { page: 5, pageSize: 50, total: 100 }

      store.reset()

      expect(store.projects).toEqual([])
      expect(store.currentProject).toBeNull()
      expect(store.stats).toBeNull()
      expect(store.error).toBeNull()
      expect(store.pagination).toEqual({ page: 1, pageSize: 20, total: 0 })
    })
  })
})

describe('ReviewStore', () => {
  let store

  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    store = useReviewStore()
  })

  describe('初始状态', () => {
    it('应该有正确的初始状态', () => {
      expect(store.logs).toEqual([])
      expect(store.total).toBe(0)
      expect(store.averageScore).toBe(0)
      expect(store.loading).toBe(false)
      expect(store.error).toBeNull()
    })

    it('stats 应该有正确的初始结构', () => {
      expect(store.stats.projectCounts).toEqual([])
      expect(store.stats.projectScores).toEqual([])
      expect(store.stats.authorCounts).toEqual([])
    })
  })

  describe('getters', () => {
    it('getScoreColor 应该返回正确的颜色类型', () => {
      expect(store.getScoreColor(85)).toBe('success')
      expect(store.getScoreColor(65)).toBe('warning')
      expect(store.getScoreColor(45)).toBe('error')
    })

    it('hasData 应该正确判断', () => {
      expect(store.hasData).toBe(false)
      store.logs = [{ id: 1 }]
      expect(store.hasData).toBe(true)
    })
  })

  describe('clearData', () => {
    it('应该清除所有数据', () => {
      store.logs = [{ id: 1 }]
      store.total = 100
      store.averageScore = 85
      store.error = 'some error'

      store.clearData()

      expect(store.logs).toEqual([])
      expect(store.total).toBe(0)
      expect(store.averageScore).toBe(0)
      expect(store.error).toBeNull()
    })
  })
})
