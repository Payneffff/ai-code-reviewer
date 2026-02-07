/**
 * API 请求模块
 * 导出 index.js 中的 api 实例供 TypeScript 模块使用
 */

import api from './index'

// 扩展 api 实例以支持泛型
const request = {
  get<T = any>(url: string, config?: any): Promise<T> {
    return api.get(url, config)
  },

  post<T = any>(url: string, data?: any, config?: any): Promise<T> {
    return api.post(url, data, config)
  },

  put<T = any>(url: string, data?: any, config?: any): Promise<T> {
    return api.put(url, data, config)
  },

  delete<T = any>(url: string, config?: any): Promise<T> {
    return api.delete(url, config)
  },

  patch<T = any>(url: string, data?: any, config?: any): Promise<T> {
    return api.patch(url, data, config)
  }
}

export default request
