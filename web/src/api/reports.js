import api from './index'

export const reportsApi = {
  /**
   * 获取报告列表
   * @param {Object} params - 查询参数
   * @param {string} params.report_type - 报告类型过滤
   * @param {string} params.start_date - 开始日期 (YYYY-MM-DD)
   * @param {string} params.end_date - 结束日期 (YYYY-MM-DD)
   * @param {number} params.page - 页码
   * @param {number} params.page_size - 每页数量
   * @returns {Promise<Object>} 报告列表数据
   */
  getReports(params) {
    return api.get('/reports', { params })
  },

  /**
   * 获取报告详情
   * @param {number} reportId - 报告 ID
   * @returns {Promise<Object>} 报告详情数据
   */
  getReportDetail(reportId) {
    return api.get(`/reports/${reportId}`)
  },

  /**
   * 生成报告
   * @param {Object} data - 生成报告参数
   * @param {string} data.report_type - 报告类型 (daily/weekly/monthly)
   * @returns {Promise<Object>} 生成结果
   */
  generateReport(data) {
    return api.post('/reports/generate', data)
  },

  /**
   * 下载报告文件
   * @param {number} reportId - 报告 ID
   * @returns {Promise<Blob>} 文件流
   */
  downloadReport(reportId) {
    // 下载文件需要特殊处理，直接使用原生 fetch
    const token = localStorage.getItem('token')
    return fetch(`${api.baseURL}/reports/${reportId}/download`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    }).then(response => {
      if (!response.ok) {
        throw new Error('下载失败')
      }
      return response.blob()
    })
  },

  /**
   * 获取最新报告摘要
   * @param {string} reportType - 报告类型 (daily/weekly/monthly)
   * @returns {Promise<Object>} 最新报告摘要
   */
  getLatestReport(reportType) {
    return api.get(`/reports/latest/${reportType}`)
  }
}
