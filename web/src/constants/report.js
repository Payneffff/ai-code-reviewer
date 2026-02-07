/**
 * 报告相关常量
 */

export const REPORT_TYPES = {
  DAILY: 'daily',
  WEEKLY: 'weekly',
  MONTHLY: 'monthly'
}

export const REPORT_TYPE_LABELS = {
  daily: '日报',
  weekly: '周报',
  monthly: '月报'
}

export const REPORT_TYPE_OPTIONS = [
  { label: '全部', value: null },
  { label: '日报', value: 'daily' },
  { label: '周报', value: 'weekly' },
  { label: '月报', value: 'monthly' }
]

export const REPORT_STATUS = {
  PENDING: 'pending',
  COMPLETED: 'completed',
  FAILED: 'failed'
}

export const REPORT_STATUS_LABELS = {
  pending: '生成中',
  completed: '已完成',
  failed: '失败'
}

export const REPORT_STATUS_OPTIONS = [
  { label: '全部', value: null },
  { label: '已完成', value: 'completed' },
  { label: '生成中', value: 'pending' },
  { label: '失败', value: 'failed' }
]

/**
 * 获取报告类型标签
 * @param {string} type - 报告类型
 * @returns {string} 类型标签
 */
export function getReportTypeLabel(type) {
  return REPORT_TYPE_LABELS[type] || type
}

/**
 * 获取报告状态标签
 * @param {string} status - 报告状态
 * @returns {string} 状态标签
 */
export function getReportStatusLabel(status) {
  return REPORT_STATUS_LABELS[status] || status
}

export default {
  REPORT_TYPES,
  REPORT_TYPE_LABELS,
  REPORT_TYPE_OPTIONS,
  REPORT_STATUS,
  REPORT_STATUS_LABELS,
  REPORT_STATUS_OPTIONS,
  getReportTypeLabel,
  getReportStatusLabel
}
