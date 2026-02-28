/**
 * 公共工具函数
 *
 * 提供项目中常用的工具函数，避免代码重复
 */

/**
 * 格式化分数
 * @param {number} score - 分数
 * @returns {string} 格式化后的分数（保留一位小数）
 * @example
 * formatScore(85.678) // => "85.7"
 * formatScore(NaN) // => "-"
 * formatScore(null) // => "-"
 */
export function formatScore(score) {
  if (typeof score !== 'number' || isNaN(score)) return '-'
  return score.toFixed(1)
}

/**
 * 获取分数类型（用于 Naive UI 标签颜色）
 * @param {number} score - 分数
 * @returns {string} success | warning | error | default
 * @example
 * getScoreType(85) // => "success"
 * getScoreType(65) // => "warning"
 * getScoreType(45) // => "error"
 */
export function getScoreType(score) {
  if (typeof score !== 'number' || isNaN(score)) return 'default'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'error'
}

/**
 * 获取严重程度标签类型（用于 Naive UI 标签颜色）
 * @param {string} severity - 严重程度 (critical | major | minor | info)
 * @returns {string} 标签类型
 * @example
 * getSeverityTagType('critical') // => "error"
 * getSeverityTagType('major') // => "error"
 * getSeverityTagType('minor') // => "warning"
 * getSeverityTagType('info') // => "info"
 */
export function getSeverityTagType(severity) {
  const types = {
    critical: 'error',
    major: 'error',
    minor: 'warning',
    info: 'info'
  }
  return types[severity] || 'default'
}

/**
 * 获取问题类型标签类型（用于 Naive UI 标签颜色）
 * @param {string} issueType - 问题类型
 * @returns {string} 标签类型
 * @example
 * getIssueTypeTagType('bug') // => "error"
 * getIssueTypeTagType('improvement') // => "info"
 */
export function getIssueTypeTagType(issueType) {
  const types = {
    bug: 'error',
    vulnerability: 'error',
    code_smell: 'warning',
    improvement: 'info',
    suggestion: 'default'
  }
  return types[issueType] || 'default'
}

/**
 * 计算百分比
 * @param {number} value - 当前值
 * @param {number} total - 总值
 * @returns {string} 百分比字符串（保留一位小数）
 * @example
 * calculatePercentage(75, 100) // => "75.0%"
 * calculatePercentage(75, 0) // => "0.0%"
 */
export function calculatePercentage(value, total) {
  if (!total || total === 0) return '0.0'
  return ((value / total) * 100).toFixed(1)
}

/**
 * 截断文本（如果超过最大长度）
 * @param {string} text - 原文本
 * @param {number} maxLength - 最大长度
 * @returns {string} 截断后的文本
 * @example
 * truncateText('Hello World', 5) // => "Hello..."
 */
export function truncateText(text, maxLength = 100) {
  if (!text) return ''
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

/**
 * 深度克隆对象
 * @param {any} obj - 要克隆的对象
 * @returns {any} 克隆后的对象
 */
export function deepClone(obj) {
  if (obj === null || typeof obj !== 'object') return obj
  if (obj instanceof Date) return new Date(obj.getTime())
  if (obj instanceof Array) return obj.map(item => deepClone(item))

  const clonedObj = {}
  for (const key in obj) {
    if (Object.prototype.hasOwnProperty.call(obj, key)) {
      clonedObj[key] = deepClone(obj[key])
    }
  }
  return clonedObj
}

/**
 * 从审查结果中提取 Markdown 内容（移除 JSON 结构化数据）
 *
 * 审查结果可能包含两部分：
 * 1. Markdown 报告（供人类阅读）
 * 2. JSON 结构化数据（供系统处理）
 *
 * 此方法提取并返回 Markdown 部分，移除 JSON 部分
 *
 * @param {string} reviewResult - 完整的审查结果
 * @returns {string} 清理后的 Markdown 内容
 */
export function extractMarkdownFromReview(reviewResult) {
  if (!reviewResult) return ''

  // 匹配 ```json ... ``` 代码块（包含 JSON 结构化数据）
  const jsonPattern = /```json\s*\{[\s\S]*?\}\s*```/g

  // 移除 JSON 代码块
  let cleaned = reviewResult.replace(jsonPattern, '')

  // 清理多余的空行（连续3个及以上换行符替换为2个）
  cleaned = cleaned.replace(/\n{3,}/g, '\n\n')

  // 清理首尾空白
  cleaned = cleaned.trim()

  return cleaned
}

export default {
  formatScore,
  getScoreType,
  getSeverityTagType,
  getIssueTypeTagType,
  calculatePercentage,
  truncateText,
  deepClone,
  extractMarkdownFromReview
}
