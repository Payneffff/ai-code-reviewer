/**
 * 队列管理和增量审查 API
 * Phase 2 - 性能优化与审查加速
 */

import request from './request'

/**
 * 队列管理 API
 */
export const queueApi = {
  /**
   * 获取队列状态
   */
  getStatus: () => {
    return request.get('/queue/status')
  },

  /**
   * 任务入队
   */
  enqueue: (data) => {
    return request.post('/queue/enqueue', data)
  },

  /**
   * 取消任务
   */
  cancelTask: (taskId) => {
    return request.delete(`/queue/cancel/${taskId}`)
  },

  /**
   * 获取前N个任务
   */
  getTopTasks: (n = 10) => {
    return request.get('/queue/top-tasks', { params: { n } })
  },

  /**
   * 增量审查
   */
  incrementalReview: (data) => {
    return request.post('/queue/incremental-review', data)
  },

  /**
   * 获取并发信息
   */
  getConcurrencyInfo: () => {
    return request.get('/queue/concurrency')
  },

  /**
   * 调整并发数
   */
  adjustWorkers: () => {
    return request.post('/queue/adjust-workers')
  },

  /**
   * 获取缓存统计
   */
  getCacheStats: () => {
    return request.get('/queue/cache-stats')
  },

  /**
   * 清空缓存
   */
  clearCache: () => {
    return request.delete('/queue/cache')
  }
}
