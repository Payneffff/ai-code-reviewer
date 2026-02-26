/**
 * 审查反馈管理 API
 * 智能策略系统 - 反馈闭环
 */

import request from './request'

/**
 * 反馈管理 API
 */
export const feedbackApi = {
  /**
   * 提交审查反馈
   * @param {Object} data 反馈数据
   * @param {number} data.issue_id 问题ID
   * @param {string} data.status 反馈状态 (accepted/rejected/false_positive)
   * @param {string} data.note 反馈说明
   */
  submitFeedback: (data) => {
    return request.post('/feedback/submit', data)
  },

  /**
   * 获取反馈准确率统计
   * @param {Object} params 查询参数
   * @param {number} params.days 统计天数（默认30天）
   */
  getAccuracy: (params = {}) => {
    return request.get('/feedback/accuracy', { params })
  },

  /**
   * 获取反馈趋势数据
   * @param {Object} params 查询参数
   * @param {number} params.days 统计天数（默认30天）
   */
  getFeedbackTrend: (params = {}) => {
    return request.get('/feedback/trend', { params })
  }
}
