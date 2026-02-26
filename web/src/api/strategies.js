/**
 * 智能审查策略管理 API
 * 智能策略系统 - 策略 CRUD
 */

import request from './request'

/**
 * 策略管理 API
 */
export const strategiesApi = {
  /**
   * 获取策略列表
   * @param {Object} params 查询参数
   * @param {number} params.project_id 项目ID
   * @param {boolean} params.enabled 是否启用
   * @param {number} params.page 页码
   * @param {number} params.page_size 每页数量
   */
  getStrategies: (params = {}) => {
    return request.get('/strategies/', { params })
  },

  /**
   * 获取策略详情
   * @param {number} strategyId 策略ID
   */
  getStrategy: (strategyId) => {
    return request.get(`/strategies/${strategyId}`)
  },

  /**
   * 创建策略
   * @param {Object} data 策略数据
   * @param {string} data.name 策略名称
   * @param {string} data.description 策略描述
   * @param {Object} data.trigger_conditions 触发条件
   * @param {string[]} data.trigger_conditions.mr_types MR类型列表
   * @param {string[]} data.trigger_conditions.branch_patterns 分支模式列表
   * @param {number} data.trigger_conditions.max_files 最大文件数
   * @param {number} data.trigger_conditions.max_lines 最大行数
   * @param {string} data.review_depth 审查深度 (quick/standard/thorough)
   * @param {string[]} data.focus_areas 重点关注领域
   * @param {number} data.strictness 严格程度 (1-10)
   * @param {number} data.project_id 项目ID
   * @param {string} data.developer_level 开发者级别
   * @param {boolean} data.enabled 是否启用
   */
  createStrategy: (data) => {
    return request.post('/strategies/', data)
  },

  /**
   * 更新策略
   * @param {number} strategyId 策略ID
   * @param {Object} data 更新数据
   */
  updateStrategy: (strategyId, data) => {
    return request.put(`/strategies/${strategyId}`, data)
  },

  /**
   * 删除策略
   * @param {number} strategyId 策略ID
   */
  deleteStrategy: (strategyId) => {
    return request.delete(`/strategies/${strategyId}`)
  },

  /**
   * 切换策略启用状态
   * @param {number} strategyId 策略ID
   */
  toggleStrategy: (strategyId) => {
    return request.post(`/strategies/${strategyId}/toggle`)
  }
}
