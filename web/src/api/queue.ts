/**
 * 队列管理和增量审查 API
 * Phase 2 - 性能优化与审查加速
 */

import request from './request'

/**
 * 队列状态
 */
export interface QueueStatus {
  queue_size: number
  active_count: number
  total_created: number
  total_processed: number
  current_workers: number
  estimated_wait_seconds: number
  usage_rate: number
}

/**
 * 入队请求
 */
export interface EnqueueRequest {
  project_id: number
  branch: string
  file_paths: string[]
  user_id: string
  task_type?: string
}

/**
 * 入队响应
 */
export interface EnqueueResponse {
  task_id: string
  position: number
  estimated_wait_seconds: number
}

/**
 * 审查任务
 */
export interface ReviewTask {
  task_id: string
  project_id: number
  branch: string
  file_paths: string[]
  user_id: string
  priority: number
  created_at: number
}

/**
 * 增量审查请求
 */
export interface DiffReviewRequest {
  diff_content: string
  file_path: string
  context_lines?: number
}

/**
 * 增量审查响应
 */
export interface DiffReviewResponse {
  message?: string
  chunks: any[]
  slices: any[]
  results: any[]
}

/**
 * 并发信息
 */
export interface ConcurrencyInfo {
  current_workers: number
  min_workers: number
  max_workers: number
  avg_review_time: number
}

/**
 * 缓存统计
 */
export interface CacheStats {
  hits: number
  misses: number
  hit_rate: number
  size: number
}

/**
 * 队列管理 API
 */
export const queueApi = {
  /**
   * 获取队列状态
   */
  getStatus: () => {
    return request.get<QueueStatus>('/api/queue/status')
  },

  /**
   * 任务入队
   */
  enqueue: (data: EnqueueRequest) => {
    return request.post<EnqueueResponse>('/api/queue/enqueue', data)
  },

  /**
   * 取消任务
   */
  cancelTask: (taskId: string) => {
    return request.delete<{ success: boolean; message: string }>(`/api/queue/cancel/${taskId}`)
  },

  /**
   * 获取前N个任务
   */
  getTopTasks: (n: number = 10) => {
    return request.get<ReviewTask[]>('/api/queue/top-tasks', { params: { n } })
  },

  /**
   * 增量审查
   */
  incrementalReview: (data: DiffReviewRequest) => {
    return request.post<DiffReviewResponse>('/api/queue/incremental-review', data)
  },

  /**
   * 获取并发信息
   */
  getConcurrencyInfo: () => {
    return request.get<ConcurrencyInfo>('/api/queue/concurrency')
  },

  /**
   * 调整并发数
   */
  adjustWorkers: () => {
    return request.post<{ current_workers: number; message: string }>('/api/queue/adjust-workers')
  },

  /**
   * 获取缓存统计
   */
  getCacheStats: () => {
    return request.get<CacheStats>('/api/queue/cache-stats')
  },

  /**
   * 清空缓存
   */
  clearCache: () => {
    return request.delete<{ success: boolean; message: string }>('/api/queue/cache')
  }
}
