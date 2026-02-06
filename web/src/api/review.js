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
  }
}
