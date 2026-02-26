/**
 * 公共工具函数单元测试
 */

import { describe, it, expect } from 'vitest'
import {
  formatScore,
  getScoreType,
  getSeverityTagType,
  getIssueTypeTagType,
  calculatePercentage,
  truncateText,
  deepClone
} from '../utils/common'

describe('common.js - 公共工具函数', () => {
  describe('formatScore', () => {
    it('应该正确格式化分数', () => {
      expect(formatScore(85.678)).toBe('85.7')
      expect(formatScore(100)).toBe('100.0')
      expect(formatScore(0)).toBe('0.0')
      expect(formatScore(50.55)).toBe('50.5')
      expect(formatScore(50.56)).toBe('50.6')
    })

    it('应该处理无效值', () => {
      expect(formatScore(NaN)).toBe('-')
      expect(formatScore(null)).toBe('-')
      expect(formatScore(undefined)).toBe('-')
      expect(formatScore('string')).toBe('-')
    })
  })

  describe('getScoreType', () => {
    it('高分应返回 success', () => {
      expect(getScoreType(80)).toBe('success')
      expect(getScoreType(90)).toBe('success')
      expect(getScoreType(100)).toBe('success')
    })

    it('中等分数应返回 warning', () => {
      expect(getScoreType(60)).toBe('warning')
      expect(getScoreType(70)).toBe('warning')
      expect(getScoreType(79)).toBe('warning')
    })

    it('低分应返回 error', () => {
      expect(getScoreType(0)).toBe('error')
      expect(getScoreType(30)).toBe('error')
      expect(getScoreType(59)).toBe('error')
    })

    it('无效值应返回 default', () => {
      expect(getScoreType(NaN)).toBe('default')
      expect(getScoreType(null)).toBe('default')
      expect(getScoreType('string')).toBe('default')
    })
  })

  describe('getSeverityTagType', () => {
    it('critical 和 major 应返回 error', () => {
      expect(getSeverityTagType('critical')).toBe('error')
      expect(getSeverityTagType('major')).toBe('error')
    })

    it('minor 应返回 warning', () => {
      expect(getSeverityTagType('minor')).toBe('warning')
    })

    it('info 应返回 info', () => {
      expect(getSeverityTagType('info')).toBe('info')
    })

    it('未知类型应返回 default', () => {
      expect(getSeverityTagType('unknown')).toBe('default')
      expect(getSeverityTagType('')).toBe('default')
    })
  })

  describe('getIssueTypeTagType', () => {
    it('bug 和 vulnerability 应返回 error', () => {
      expect(getIssueTypeTagType('bug')).toBe('error')
      expect(getIssueTypeTagType('vulnerability')).toBe('error')
    })

    it('code_smell 应返回 warning', () => {
      expect(getIssueTypeTagType('code_smell')).toBe('warning')
    })

    it('improvement 应返回 info', () => {
      expect(getIssueTypeTagType('improvement')).toBe('info')
    })

    it('suggestion 应返回 default', () => {
      expect(getIssueTypeTagType('suggestion')).toBe('default')
    })
  })

  describe('calculatePercentage', () => {
    it('应该正确计算百分比', () => {
      expect(calculatePercentage(75, 100)).toBe('75.0')
      expect(calculatePercentage(50, 200)).toBe('25.0')
      expect(calculatePercentage(1, 3)).toBe('33.3')
    })

    it('应该处理零值', () => {
      expect(calculatePercentage(75, 0)).toBe('0.0')
      expect(calculatePercentage(0, 100)).toBe('0.0')
    })
  })

  describe('truncateText', () => {
    it('应该截断过长文本', () => {
      const longText = '这是一个非常长的文本内容，需要被截断处理'
      const result = truncateText(longText, 10)
      expect(result.length).toBe(13)
      expect(result.endsWith('...')).toBe(true)
    })

    it('不应该截断短文本', () => {
      expect(truncateText('短文本', 10)).toBe('短文本')
    })

    it('应该处理空值', () => {
      expect(truncateText(null)).toBe('')
      expect(truncateText(undefined)).toBe('')
      expect(truncateText('')).toBe('')
    })
  })

  describe('deepClone', () => {
    it('应该深度克隆对象', () => {
      const obj = { a: 1, b: { c: 2 } }
      const cloned = deepClone(obj)
      expect(cloned).toEqual(obj)
      expect(cloned).not.toBe(obj)
      expect(cloned.b).not.toBe(obj.b)
    })

    it('应该深度克隆数组', () => {
      const arr = [1, { a: 2 }, [3, 4]]
      const cloned = deepClone(arr)
      expect(cloned).toEqual(arr)
      expect(cloned).not.toBe(arr)
    })

    it('应该处理原始值', () => {
      expect(deepClone(null)).toBe(null)
      expect(deepClone(undefined)).toBe(undefined)
      expect(deepClone(42)).toBe(42)
      expect(deepClone('string')).toBe('string')
    })

    it('应该克隆 Date 对象', () => {
      const date = new Date('2024-01-01')
      const cloned = deepClone(date)
      expect(cloned).toEqual(date)
      expect(cloned).not.toBe(date)
    })
  })
})
