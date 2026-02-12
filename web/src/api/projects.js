import api from './index'

export const projectApi = {
  /**
   * 获取项目列表
   * @param {Object} params - 查询参数
   * @param {number} params.page - 页码
   * @param {number} params.page_size - 每页数量
   * @param {string} params.search - 搜索关键词
   * @returns {Promise}
   */
  list(params) {
    return api.get('/projects', { params })
  },

  /**
   * 获取项目详情
   * @param {number} id - 项目 ID
   * @returns {Promise}
   */
  getDetail(id) {
    return api.get(`/projects/${id}`)
  },

  /**
   * 获取项目统计信息
   * @param {number} id - 项目 ID
   * @returns {Promise}
   */
  getStats(id) {
    return api.get(`/projects/${id}/stats`)
  },

  /**
   * 获取项目审查日志
   * @param {number} id - 项目 ID
   * @param {Object} params - 查询参数
   * @returns {Promise}
   */
  getReviews(id, params) {
    return api.get(`/projects/${id}/reviews`, { params })
  },

  /**
   * 更新项目配置
   * @param {number} id - 项目 ID
   * @param {Object} data - 配置数据
   * @returns {Promise}
   */
  updateConfig(id, data) {
    return api.put(`/projects/${id}/config`, data)
  },

  /**
   * 同步项目信息（重新获取项目详情）
   * @param {number} id - 项目 ID
   * @returns {Promise}
   */
  syncProject(id) {
    // 调用 getDetail 重新获取项目信息
    return this.getDetail(id)
  },
}
