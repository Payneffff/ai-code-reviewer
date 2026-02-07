/**
 * 质量分析和趋势预测 API
 * Phase 3 - 数据洞察与质量分析
 */

import request from './request'

/**
 * 质量概览
 */
export interface QualitySummary {
  quality_score: number
  total_issues: number
  by_type: Record<string, number>
  by_severity: Record<string, number>
  false_positive_rate: number
  coverage_rate: number
  total_commits: number
  reviewed_commits: number
}

/**
 * 趋势预测
 */
export interface TrendPrediction {
  historical: number[]
  predicted: {
    values: number[]
    days: number[]
  }
  degradation: {
    is_degrading: boolean
    degradation_rate: number
    confidence: number
  }
}

/**
 * 团队效能
 */
export interface TeamMetrics {
  author: string
  commit_count: number
  avg_score: number
  total_additions: number
  total_deletions: number
  total_changes: number
  fix_rate?: number
}

/**
 * 问题分布
 */
export interface IssueDistribution {
  by_type: Record<string, number>
  by_severity: Record<string, number>
  by_file: Record<string, number>
}

/**
 * 质量预警
 */
export interface QualityAlert {
  level: 'critical' | 'warning' | 'info'
  title: string
  description: string
}

/**
 * 文件质量分析
 */
export interface FileAnalysis {
  file_path: string
  issue_count: number
  avg_score: number
  last_review_date: string
}

/**
 * 覆盖率数据
 */
export interface CoverageData {
  coverage_rate: number
  total_commits: number
  reviewed_commits: number
}

/**
 * 质量分析 API
 */
export const qualityApi = {
  /**
   * 获取质量概览
   */
  getSummary: (params?: { days?: number; project_id?: number }) => {
    return request.get<QualitySummary>('/api/quality/summary', { params })
  },

  /**
   * 获取质量趋势
   */
  getTrends: (params?: { days?: number; project_id?: number }) => {
    return request.get<TrendPrediction>('/api/quality/trends', { params })
  },

  /**
   * 获取团队效能排行
   */
  getTeamMetrics: (params?: { days?: number; limit?: number }) => {
    return request.get<TeamMetrics[]>('/api/quality/team-metrics', { params })
  },

  /**
   * 获取问题分布
   */
  getIssueDistribution: (params?: { days?: number; project_id?: number }) => {
    return request.get<IssueDistribution>('/api/quality/issue-distribution', { params })
  },

  /**
   * 获取质量预警
   */
  getAlerts: (params?: { threshold?: number }) => {
    return request.get<QualityAlert[]>('/api/quality/alerts', { params })
  },

  /**
   * 获取文件质量分析
   */
  getFileAnalysis: (params: { project_id: number; days?: number }) => {
    return request.get<FileAnalysis[]>('/api/quality/file-analysis', { params })
  },

  /**
   * 获取审查覆盖率
   */
  getCoverageRate: (params?: { days?: number }) => {
    return request.get<CoverageData>('/api/quality/coverage-rate', { params })
  }
}
