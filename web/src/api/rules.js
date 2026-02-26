/**
 * 自定义审查规则管理 API
 * 智能策略系统 - 规则 CRUD
 */

import request from './request'

/**
 * 规则管理 API
 */
export const rulesApi = {
  /**
   * 获取规则列表
   * @param {Object} params 查询参数
   * @param {number} params.project_id 项目ID
   * @param {string} params.rule_type 规则类型
   * @param {boolean} params.enabled 是否启用
   * @param {number} params.page 页码
   * @param {number} params.page_size 每页数量
   */
  getRules: (params = {}) => {
    return request.get('/rules/', { params })
  },

  /**
   * 获取规则详情
   * @param {number} ruleId 规则ID
   */
  getRule: (ruleId) => {
    return request.get(`/rules/${ruleId}`)
  },

  /**
   * 创建规则
   * @param {Object} data 规则数据
   * @param {string} data.name 规则名称
   * @param {string} data.rule_type 规则类型
   * @param {string[]} data.keywords 触发关键词
   * @param {string} data.prompt_template 提示词模板
   * @param {string[]} data.file_patterns 文件匹配模式
   * @param {number} data.priority 优先级 (0-10)
   * @param {number} data.project_id 项目ID
   * @param {boolean} data.enabled 是否启用
   * @param {string} data.description 规则描述
   */
  createRule: (data) => {
    return request.post('/rules/', data)
  },

  /**
   * 更新规则
   * @param {number} ruleId 规则ID
   * @param {Object} data 更新数据
   */
  updateRule: (ruleId, data) => {
    return request.put(`/rules/${ruleId}`, data)
  },

  /**
   * 删除规则
   * @param {number} ruleId 规则ID
   */
  deleteRule: (ruleId) => {
    return request.delete(`/rules/${ruleId}`)
  },

  /**
   * 切换规则启用状态
   * @param {number} ruleId 规则ID
   */
  toggleRule: (ruleId) => {
    return request.post(`/rules/${ruleId}/toggle`)
  }
}
