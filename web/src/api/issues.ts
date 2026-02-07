/**
 * 问题管理 API
 * Phase 1 - 智能问题分类与分级系统
 */

import request from './request'

export interface Issue {
  id: number
  review_log_id: number
  issue_type: string
  severity: string
  rule_id?: string
  title: string
  description?: string
  file_path?: string
  line_number?: number
  suggestion?: string
  confidence?: number
  is_false_positive: boolean
  created_at: number
}

export interface IssueStats {
  total: number
  by_type: Record<string, number>
  by_severity: Record<string, number>
  false_positive_rate: number
}

export interface FalsePositiveRule {
  id: number
  project_id?: number
  rule_id: string
  file_pattern?: string
  line_pattern?: string
  created_by?: number
  created_at: number
}

export interface MarkFalsePositiveRequest {
  is_false_positive: boolean
  reason?: string
}

export interface CreateFalsePositiveRuleRequest {
  project_id?: number
  rule_id: string
  file_pattern?: string
  line_pattern?: string
}

export const issuesApi = {
  /**
   * 获取问题列表
   */
  getIssues(params: {
    review_log_id?: number
    issue_type?: string
    severity?: string
    is_false_positive?: boolean
    page?: number
    page_size?: number
  }) {
    return request.get<Issue[]>('/api/issues/', { params })
  },

  /**
   * 获取问题详情
   */
  getIssue(id: number) {
    return request.get<Issue>(`/api/issues/${id}`)
  },

  /**
   * 标记误报
   */
  markFalsePositive(id: number, data: MarkFalsePositiveRequest) {
    return request.put(`/api/issues/${id}/false-positive`, data)
  },

  /**
   * 获取统计摘要
   */
  getStats() {
    return request.get<IssueStats>('/api/issues/stats/summary')
  },

  /**
   * 创建误报规则
   */
  createFalsePositiveRule(data: CreateFalsePositiveRuleRequest) {
    return request.post('/api/issues/rules/false-positive', data)
  },

  /**
   * 获取误报规则列表
   */
  getFalsePositiveRules(params?: {
    project_id?: number
    rule_id?: string
  }) {
    return request.get<{ data: FalsePositiveRule[], total: number }>('/api/issues/rules/false-positive', { params })
  }
}
