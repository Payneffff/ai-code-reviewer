/**
 * API 请求模块
 * 导出 index.js 中的 api 实例供使用
 */

import api from './index'

// 扩展 api 实例
const request = {
  get(url, config) {
    return api.get(url, config)
  },

  post(url, data, config) {
    return api.post(url, data, config)
  },

  put(url, data, config) {
    return api.put(url, data, config)
  },

  delete(url, config) {
    return api.delete(url, config)
  },

  patch(url, data, config) {
    return api.patch(url, data, config)
  }
}

export default request
