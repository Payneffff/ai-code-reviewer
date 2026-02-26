/**
 * 质量分析和趋势预测 API
 * Phase 3 - 数据洞察与质量分析
 */

import request from './request'

/**
 * 质量分析 API
 */
export const qualityApi = {
  /**
   * 获取质量概览
   */
  getSummary: params => {
    return request.get('/quality/summary', { params })
  },

  /**
   * 获取质量趋势
   */
  getTrends: params => {
    return request.get('/quality/trends', { params })
  },

  /**
   * 获取团队效能排行
   */
  getTeamMetrics: params => {
    return request.get('/quality/team-metrics', { params })
  },

  /**
   * 获取问题分布
   */
  getIssueDistribution: params => {
    return request.get('/quality/issue-distribution', { params })
  },

  /**
   * 获取质量预警
   */
  getAlerts: params => {
    return request.get('/quality/alerts', { params })
  },

  /**
   * 获取文件质量分析
   */
  getFileAnalysis: params => {
    return request.get('/quality/file-analysis', { params })
  },

  /**
   * 获取审查覆盖率
   */
  getCoverageRate: params => {
    return request.get('/quality/coverage-rate', { params })
  },

  /**
   * 获取 Top 问题文件
   */
  getTopFiles: params => {
    return request.get('/quality/top-files', { params })
  }
}
