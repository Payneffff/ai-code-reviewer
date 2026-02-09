/**
 * 格式化工具函数
 *
 * 时区策略：使用浏览器本地时区
 */
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

// 配置 dayjs
dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

/**
 * 格式化时间戳（本地时区）
 * @param {number|string} timestamp - Unix 时间戳（秒）或 ISO 字符串
 * @param {string} format - 格式类型：'date', 'time', 'datetime', 'full'
 * @returns {string} 格式化后的时间字符串（本地时区）
 */
export function formatTimestamp(timestamp, format = 'datetime') {
  if (!timestamp) return '-'

  // 处理时间戳
  let date
  if (typeof timestamp === 'string') {
    // 如果是 ISO 字符串
    if (timestamp.includes('T') || timestamp.includes('-')) {
      date = dayjs(timestamp)
    } else {
      // 如果是字符串形式的数字（秒级时间戳）
      date = dayjs.unix(parseInt(timestamp))
    }
  } else if (typeof timestamp === 'number') {
    // 如果是数字时间戳，可能是秒或毫秒
    // 判断：大于 10000000000（2286-11-20）则认为是毫秒
    if (timestamp > 10000000000) {
      date = dayjs(timestamp)  // 毫秒时间戳
    } else {
      date = dayjs.unix(timestamp)  // 秒时间戳
    }
  } else {
    return '-'
  }

  // 检查日期是否有效
  if (!date.isValid()) return '-'

  if (format === 'date') {
    return date.format('YYYY-MM-DD')  // 使用 ISO 格式（用于 API 参数）
  }

  if (format === 'time') {
    return date.format('HH:mm')
  }

  if (format === 'full') {
    return date.format('YYYY/MM/DD HH:mm:ss')
  }

  // 默认 datetime (年/月/日 时:分)
  return date.format('YYYY/MM/DD HH:mm')
}

/**
 * 格式化相对时间（本地时区）
 * @param {number|string} timestamp - Unix 时间戳（秒）或 ISO 字符串
 * @returns {string} 相对时间字符串
 */
export function formatRelativeTime(timestamp) {
  if (!timestamp) return '-'

  // 处理时间戳
  let date
  if (typeof timestamp === 'string') {
    if (timestamp.includes('T') || timestamp.includes('-')) {
      date = dayjs(timestamp)
    } else {
      date = dayjs.unix(parseInt(timestamp))
    }
  } else if (typeof timestamp === 'number') {
    date = dayjs.unix(timestamp)
  } else {
    return '-'
  }

  // 检查日期是否有效
  if (!date.isValid()) return '-'

  const now = dayjs()
  const diffDays = now.diff(date, 'day')

  // 如果超过30天，显示完整日期
  if (Math.abs(diffDays) >= 30) {
    return date.format('YYYY/MM/DD')
  }

  // 使用相对时间插件
  return date.fromNow()
}

/**
 * 格式化文件大小
 * @param {number} bytes - 字节数
 * @returns {string} 格式化后的文件大小
 */
export function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 B'

  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))

  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i]
}

/**
 * 格式化数字（添加千分位）
 * @param {number} num - 数字
 * @returns {string} 格式化后的数字字符串
 */
export function formatNumber(num) {
  if (num === null || num === undefined) return '-'
  return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',')
}

/**
 * 截断文本
 * @param {string} text - 原文本
 * @param {number} maxLength - 最大长度
 * @returns {string} 截断后的文本
 */
export function truncateText(text, maxLength = 100) {
  if (!text) return ''
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

export default {
  formatTimestamp,
  formatRelativeTime,
  formatFileSize,
  formatNumber,
  truncateText
}
