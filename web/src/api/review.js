import api from './index'

export const reviewApi = {
  // 获取审查日志
  getLogs(params) {
    return api.get('/review/logs', { params })
  },

  // 获取统计数据
  getStats(params) {
    return api.get('/review/stats', { params })
  },

  // 获取筛选选项
  getFilterOptions(params) {
    return api.get('/review/filter-options', { params })
  },

  // 获取审查日志详情
  getLogDetail(logId, params) {
    return api.get(`/review/logs/${logId}`, { params })
  },

  // 更新审查日志状态
  updateLogStatus(logId, data) {
    return api.put(`/review/logs/${logId}/status`, data)
  },

  // 获取文件审查记录列表
  getFileReviewLogs(projectId, params) {
    return api.get(`/projects/${projectId}/file-review/logs`, { params })
  },

  // 获取审查趋势数据
  getTrends(params) {
    return api.get('/review/trends', { params })
  },

  // 获取项目质量摘要
  getProjectQualitySummary(projectName, params) {
    return api.get(`/projects/${projectName}/quality-summary`, { params })
  },

  // 获取作者绩效
  getAuthorPerformance(author, params) {
    return api.get(`/authors/${author}/performance`, { params })
  },

  // 获取多维度统计数据
  getStatistics(params) {
    return api.get('/review/statistics', { params })
  },

  // ==================== 批量操作 API ====================

  // 批量重新审查
  batchRecheck(data) {
    return api.post('/batch/recheck', data)
  },

  // 批量导出
  batchExport(data) {
    return api.post('/batch/export', data)
  },

  // 批量标记已处理
  batchMarkProcessed(data) {
    return api.post('/batch/mark-processed', data)
  },

  // ==================== 高级筛选 API ====================

  // 高级筛选审查记录
  filterReviewLogs(params) {
    return api.get('/review/filter', { params })
  },

  // ==================== 误报规则管理 API ====================

  // 标记问题为误报
  markAsFalsePositive(issueId) {
    return api.post(`/issues/${issueId}/false-positive`)
  },

  // 获取误报规则列表
  getFalsePositiveRules(params) {
    return api.get('/false-positive/rules', { params })
  }
}
