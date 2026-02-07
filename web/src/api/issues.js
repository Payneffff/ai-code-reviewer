/**
 * 问题管理 API
 * Phase 1 - 智能问题分类与分级系统
 */

import request from './request'

export const issuesApi = {
  /**
   * 获取问题列表
   */
  getIssues: (params) => {
    return request.get('/issues/', { params })
  },

  /**
   * 获取问题详情
   */
  getIssue: (id) => {
    return request.get(`/issues/${id}`)
  },

  /**
   * 标记误报
   */
  markFalsePositive: (id, data) => {
    return request.put(`/issues/${id}/false-positive`, data)
  },

  /**
   * 获取统计摘要
   */
  getStats: () => {
    return request.get('/issues/stats/summary')
  },

  /**
   * 创建误报规则
   */
  createFalsePositiveRule: (data) => {
    return request.post('/issues/rules/false-positive', data)
  },

  /**
   * 获取误报规则列表
   */
  getFalsePositiveRules: (params) => {
    return request.get('/issues/rules/false-positive', { params })
  }
}
