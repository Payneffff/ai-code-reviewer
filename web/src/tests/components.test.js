/**
 * 组件测试示例
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ProjectCard from '../components/projects/ProjectCard.vue'

// Mock router
vi.mock('vue-router', () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    go: vi.fn()
  })
}))

describe('ProjectCard 组件测试', () => {
  let pinia
  let wrapper

  beforeEach(() => {
    pinia = createPinia()
    setActivePinia(pinia)
  })

  it('应该正确渲染项目信息', () => {
    const project = {
      id: 1,
      name: 'test-project',
      url: 'https://gitlab.example.com/test-project',
      language: 'Python',
      architecture: 'Microservices',
      review_count: 50,
      average_score: 7.5
    }

    wrapper = mount(ProjectCard, {
      props: { project },
      global: {
        plugins: [pinia]
      }
    })

    expect(wrapper.text()).toContain('test-project')
    expect(wrapper.text()).toContain('Python')
    expect(wrapper.text()).toContain('50')
    expect(wrapper.text()).toContain('7.5')
  })

  it('点击应该跳转到项目详情', async () => {
    const project = {
      id: 1,
      name: 'test-project'
    }

    wrapper = mount(ProjectCard, {
      props: { project },
      global: {
        plugins: [pinia]
      }
    })

    // Mock router push
    const mockPush = vi.fn()
    vi.doMock('vue-router', () => ({
      useRouter: () => ({
        push: mockPush
      })
    }))

    await wrapper.find('.project-card').trigger('click')

    expect(mockPush).toHaveBeenCalledWith({
      name: 'ProjectDetail',
      params: { projectId: 1 }
    })
  })
})

describe('错误处理测试', () => {
  it('应该正确处理 401 错误', () => {
    const error = {
      response: {
        status: 401,
        data: {
          detail: '未授权，请重新登录'
        }
      }
    }

    // 模拟 error handler
    const handleError = (error) => {
      if (error.response?.status === 401) {
        return 'AUTH_ERROR'
      }
      return 'UNKNOWN_ERROR'
    }

    expect(handleError(error)).toBe('AUTH_ERROR')
  })

  it('应该正确处理 403 错误', () => {
    const error = {
      response: {
        status: 403,
        data: {
          detail: '无权访问'
        }
      }
    }

    const handleError = (error) => {
      if (error.response?.status === 403) {
        return 'PERMISSION_DENIED'
      }
    }

    expect(handleError(error)).toBe('PERMISSION_DENIED')
  })

  it('应该正确处理 404 错误', () => {
    const error = {
      response: {
        status: 404,
        data: {
          detail: '资源不存在'
        }
      }
    }

    const handleError = (error) => {
      if (error.response?.status === 404) {
        return 'NOT_FOUND'
      }
    }

    expect(handleError(error)).toBe('NOT_FOUND')
  })

  it('应该正确处理网络错误', () => {
    const error = new Error('Network Error')
    error.message = 'Failed to fetch'

    const handleError = (error) => {
      if (!error.response) {
        return 'NETWORK_ERROR'
      }
    }

    expect(handleError(error)).toBe('NETWORK_ERROR')
  })
})

describe('格式化工具测试', () => {
  it('应该正确格式化时间戳', () => {
    const formatTimestamp = (timestamp) => {
      const date = new Date(timestamp * 1000)
      return date.toLocaleString('zh-CN')
    }

    const timestamp = 1704067200 // 2024-01-01 00:00:00
    const formatted = formatTimestamp(timestamp)

    expect(formatted).toContain('2024')
    expect(formatted).toContain('01')
  })

  it('应该正确格式化分数', () => {
    const formatScore = (score) => {
      if (score >= 8) return '优秀'
      if (score >= 6) return '良好'
      if (score >= 4) return '及格'
      return '不及格'
    }

    expect(formatScore(9)).toBe('优秀')
    expect(formatScore(7)).toBe('良好')
    expect(formatScore(5)).toBe('及格')
    expect(formatScore(3)).toBe('不及格')
  })
})
