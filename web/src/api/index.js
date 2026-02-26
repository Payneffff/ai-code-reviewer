/**
 * API 基础配置
 * 使用 fetch 封装统一的 HTTP 请求
 */

import logger from '../utils/logger'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'
const TIMEOUT = 180000 // 3分钟超时，适配 AI 审查耗时操作

class ApiClient {
  constructor(baseURL, timeout) {
    this.baseURL = baseURL
    this.timeout = timeout
  }

  /**
   * 构建完整 URL
   */
  buildUrl(url) {
    return url.startsWith('http') ? url : `${this.baseURL}${url}`
  }

  /**
   * 将 params 对象转换为查询字符串
   */
  buildQueryString(params) {
    if (!params) return ''
    const searchParams = new URLSearchParams()
    Object.keys(params).forEach(key => {
      const value = params[key]
      if (value !== undefined && value !== null && value !== '') {
        if (Array.isArray(value)) {
          value.forEach(v => searchParams.append(key, v))
        } else {
          searchParams.append(key, value)
        }
      }
    })
    return searchParams.toString()
  }

  /**
   * 获取请求头（自动添加 Token）
   */
  getHeaders(url, customHeaders = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...customHeaders
    }

    // 自动添加 Token（除了登录接口）
    const token = localStorage.getItem('token')
    if (token && !url.includes('/auth/login')) {
      headers['Authorization'] = `Bearer ${token}`
    }

    return headers
  }

  /**
   * 处理 401 错误
   */
  handle401Error() {
    localStorage.removeItem('token')
    localStorage.removeItem('username')

    // 使用 hash 路由跳转到登录页
    if (!window.location.hash.includes('#/login')) {
      window.location.href = '#/login'
    }
  }

  /**
   * 核心 request 方法
   */
  async request(url, options = {}) {
    const { method = 'GET', params, data, headers, ...restOptions } = options

    // 构建完整 URL
    let fullUrl = this.buildUrl(url)

    // 添加查询参数
    if (params && method === 'GET') {
      const queryString = this.buildQueryString(params)
      if (queryString) {
        fullUrl += `?${queryString}`
      }
    }

    // 构建 fetch 配置
    const fetchOptions = {
      method,
      headers: this.getHeaders(url, headers),
      ...restOptions
    }

    // 添加请求体
    if (data && method !== 'GET') {
      fetchOptions.body = JSON.stringify(data)
    }

    // 生产环境不输出调试日志
    if (import.meta.env.MODE === 'development') {
      logger.debug(`[API] ${method} ${fullUrl}`)
    }

    // 设置超时（支持请求级别的超时配置）
    const controller = new AbortController()
    const requestTimeout = restOptions.timeout || this.timeout
    const timeoutId = setTimeout(() => controller.abort(), requestTimeout)
    fetchOptions.signal = controller.signal

    try {
      const response = await fetch(fullUrl, fetchOptions)
      clearTimeout(timeoutId)

      // 处理 401 错误
      if (response.status === 401) {
        // 尝试获取后端返回的错误消息
        let errorMessage = '登录已过期，请重新登录'
        try {
          const errorData = await response.json()
          if (errorData.message) {
            errorMessage = errorData.message
          }
        } catch {
          // 忽略解析错误
        }
        
        // 如果不是登录接口，清除 token 并跳转
        if (!url.includes('/auth/login')) {
          this.handle401Error()
        }
        throw new Error(errorMessage)
      }

      // 处理其他 HTTP 错误
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ error: response.statusText }))
        console.error('[API Response Error]', errorData)
        throw new Error(errorData.error || errorData.message || '请求失败')
      }

      // 解析响应数据
      const contentType = response.headers.get('content-type')
      if (contentType && contentType.includes('application/json')) {
        const data = await response.json()

        // 统一格式：检查 status 字段判断错误
        if (data.status !== 'SUCCESS') {
          throw new Error(data.message || '请求失败')
        }

        // 返回完整响应（包含 data, status, message, 以及可能的 total, page, page_size）
        return data
      }

      return await response.text()
    } catch (error) {
      if (error.name === 'AbortError') {
        console.error('[API Request Timeout]', url)
        throw new Error('请求超时（3分钟）。文件审查已提交，请稍后在历史记录中查看结果。')
      }
      console.error('[API Request Error]', error)
      throw error
    }
  }

  /**
   * GET 请求
   */
  get(url, config = {}) {
    return this.request(url, {
      method: 'GET',
      ...config
    })
  }

  /**
   * POST 请求
   */
  post(url, data, config = {}) {
    return this.request(url, {
      method: 'POST',
      data,
      ...config
    })
  }

  /**
   * PUT 请求
   */
  put(url, data, config = {}) {
    return this.request(url, {
      method: 'PUT',
      data,
      ...config
    })
  }

  /**
   * DELETE 请求
   */
  delete(url, config = {}) {
    return this.request(url, {
      method: 'DELETE',
      ...config
    })
  }

  /**
   * PATCH 请求
   */
  patch(url, data, config = {}) {
    return this.request(url, {
      method: 'PATCH',
      data,
      ...config
    })
  }
}

// 创建并导出 API 实例
const api = new ApiClient(BASE_URL, TIMEOUT)

export default api
