/**
 * 工具函数单元测试
 * 测试核心工具函数的功能
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import {
  formatTimestamp,
  formatRelativeTime,
  formatFileSize,
  formatNumber,
  truncateText
} from '../utils/format'
import { normalizeError, isRetryableError } from '../utils/errorHandler'

// 格式化函数测试
describe('format.js - 格式化工具函数', () => {
  describe('formatTimestamp', () => {
    it('应该正确格式化秒级时间戳', () => {
      const timestamp = 1704067200 // 2024-01-01 00:00:00
      const formatted = formatTimestamp(timestamp, 'datetime')
      expect(formatted).toContain('2024')
      expect(formatted).toContain('01')
      expect(formatted).toContain('01')
    })

    it('应该正确格式化 ISO 字符串', () => {
      const isoString = '2024-01-01T12:00:00'
      const formatted = formatTimestamp(isoString, 'datetime')
      expect(formatted).toContain('2024')
    })

    it('应该正确格式化为日期格式', () => {
      const timestamp = 1704067200
      const formatted = formatTimestamp(timestamp, 'date')
      expect(formatted).toBe('2024-01-01')
    })

    it('应该处理空值', () => {
      expect(formatTimestamp(null)).toBe('-')
      expect(formatTimestamp(undefined)).toBe('-')
      expect(formatTimestamp(0)).toBe('-')
    })

    it('应该处理无效时间戳', () => {
      const invalidTimestamp = 'invalid-date'
      expect(formatTimestamp(invalidTimestamp)).toBe('-')
    })
  })

  describe('formatRelativeTime', () => {
    it('应该显示相对时间', () => {
      const now = Math.floor(Date.now() / 1000)
      const recentTimestamp = now - 3600 // 1小时前
      const formatted = formatRelativeTime(recentTimestamp)
      expect(formatted).toContain('前')
    })

    it('应该显示完整日期（超过30天）', () => {
      const oldTimestamp = 1704067200 // 2024-01-01
      const formatted = formatRelativeTime(oldTimestamp)
      expect(formatted).toMatch(/\d{4}\/\d{2}\/\d{2}/)
    })
  })

  describe('formatFileSize', () => {
    it('应该正确格式化字节', () => {
      expect(formatFileSize(0)).toBe('0 B')
      expect(formatFileSize(1024)).toBe('1 KB')
      expect(formatFileSize(1024 * 1024)).toBe('1 MB')
      expect(formatFileSize(1024 * 1024 * 1024)).toBe('1 GB')
    })

    it('应该正确处理小数', () => {
      expect(formatFileSize(1536)).toBe('1.5 KB')
      expect(formatFileSize(512)).toBe('512 B')
      expect(formatFileSize(1024 * 1.5)).toBe('1.5 KB')
    })
  })

  describe('formatNumber', () => {
    it('应该添加千分位分隔符', () => {
      expect(formatNumber(1000)).toBe('1,000')
      expect(formatNumber(1000000)).toBe('1,000,000')
      expect(formatNumber(1234567)).toBe('1,234,567')
    })

    it('应该处理空值', () => {
      expect(formatNumber(null)).toBe('-')
      expect(formatNumber(undefined)).toBe('-')
    })

    it('应该处理小数', () => {
      expect(formatNumber(1234.56)).toBe('1,234.56')
    })
  })

  describe('truncateText', () => {
    it('应该截断过长的文本', () => {
      const longText = '这是一个非常长的文本内容，需要被截断'
      const truncated = truncateText(longText, 10)
      expect(truncated.length).toBe(13) // 10 + '...'
      expect(truncated).toContain('...')
    })

    it('不应该截断短文本', () => {
      const shortText = '短文本'
      const truncated = truncateText(shortText, 10)
      expect(truncated).toBe(shortText)
    })

    it('应该处理空值', () => {
      expect(truncateText(null)).toBe('')
      expect(truncateText(undefined)).toBe('')
    })
  })
})

// 错误处理函数测试
describe('errorHandler.js - 错误处理工具', () => {
  describe('normalizeError', () => {
    it('应该正确识别网络错误', () => {
      const error = new Error('Network Error')
      const normalized = normalizeError(error, '加载项目')
      expect(normalized.type).toBe('NETWORK_ERROR')
      expect(normalized.message).toContain('网络连接失败')
    })

    it('应该正确识别 401 错误', () => {
      const error = {
        response: {
          status: 401,
          data: { detail: '未授权' }
        }
      }
      const normalized = normalizeError(error)
      expect(normalized.type).toBe('AUTH_ERROR')
      expect(normalized.statusCode).toBe(401)
    })

    it('应该正确识别 404 错误', () => {
      const error = {
        response: {
          status: 404,
          data: { detail: '资源不存在' }
        }
      }
      const normalized = normalizeError(error)
      expect(normalized.type).toBe('NOT_FOUND_ERROR')
      expect(normalized.statusCode).toBe(404)
    })

    it('应该正确识别 500 错误', () => {
      const error = {
        response: {
          status: 500,
          data: { message: '服务器错误' }
        }
      }
      const normalized = normalizeError(error)
      expect(normalized.type).toBe('SERVER_ERROR')
      expect(normalized.statusCode).toBe(500)
    })

    it('应该包含上下文信息', () => {
      const error = {
        response: {
          status: 404,
          data: { detail: '资源不存在' }
        }
      }
      const normalized = normalizeError(error, '加载项目')
      expect(normalized.message).toContain('加载项目')
      expect(normalized.context).toBe('加载项目')
    })
  })

  describe('isRetryableError', () => {
    it('应该判断网络错误可重试', () => {
      const error = { type: 'NETWORK_ERROR' }
      expect(isRetryableError(error)).toBe(true)
    })

    it('应该判断 5xx 错误可重试', () => {
      const error = { type: 'SERVER_ERROR', statusCode: 503 }
      expect(isRetryableError(error)).toBe(true)
    })

    it('应该判断 4xx 错误不可重试', () => {
      const error = { type: 'AUTH_ERROR', statusCode: 401 }
      expect(isRetryableError(error)).toBe(false)
    })

    it('应该判断 404 错误不可重试', () => {
      const error = { type: 'NOT_FOUND_ERROR', statusCode: 404 }
      expect(isRetryableError(error)).toBe(false)
    })
  })
})
