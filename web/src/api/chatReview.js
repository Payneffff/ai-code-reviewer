/**
 * 对话审查 API
 */
import api from './index'
import logger from '../utils/logger'

/**
 * 创建新的对话会话
 * @param {number} projectId - 项目 ID
 * @param {Object} data - 会话数据
 * @param {string} data.branch - 分支名称（可选）
 * @param {string} data.title - 会话标题（可选）
 * @returns {Promise<{session_id: string}>}
 */
export function createSession(projectId, data = {}) {
  return api.post(`/projects/${projectId}/chat/session`, data)
}

/**
 * 获取项目的对话会话列表
 * @param {number} projectId - 项目 ID
 * @returns {Promise<{sessions: Array<any>>}
 */
export function getSessions(projectId) {
  return api.get(`/projects/${projectId}/chat/sessions`)
}

/**
 * 获取会话的历史消息
 * @param {number} projectId - 项目 ID
 * @param {string} sessionId - 会话 ID
 * @returns {Promise<{messages: Array<any>>}
 */
export function getHistory(projectId, sessionId) {
  return api.get(`/projects/${projectId}/chat/history/${sessionId}`)
}

/**
 * SSE 流式对话
 * @param {number} projectId - 项目 ID
 * @param {Object} data - 对话数据
 * @param {string} data.session_id - 会话 ID
 * @param {string} data.message - 用户消息
 * @param {Function} onChunk - 接收数据块的回调函数
 * @param {Function} onDone - 完成回调函数
 * @param {Function} onError - 错误回调函数
 * @returns {Function} - 取消函数
 */
export function chatStream(projectId, data, { onChunk, onDone, onError }) {
  const token = localStorage.getItem('token')
  const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'
  const url = `${baseURL}/projects/${projectId}/chat/review`

  const controller = new AbortController()

  fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify(data),
    signal: controller.signal
  })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      const processText = ({ done, value }) => {
        if (done) {
          onDone && onDone()
          return
        }

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')

        // 保留最后一个不完整的行
        buffer = lines.pop()

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6).trim()

            if (!jsonStr) continue

            try {
              const data = JSON.parse(jsonStr)

              if (data.type === 'chunk') {
                onChunk && onChunk(data.content)
              } else if (data.type === 'done') {
                onDone && onDone()
                return
              } else if (data.type === 'error') {
                onError && onError(new Error(data.message))
                return
              }
            } catch (e) {
              logger.error('Failed to parse SSE data:', jsonStr, e)
            }
          }
        }

        return reader.read().then(processText)
      }

      return reader.read().then(processText)
    })
    .catch(error => {
      if (error.name === 'AbortError') {
        // 用户主动取消，不输出日志
      } else {
        onError && onError(error)
      }
    })

  // 返回取消函数
  return () => controller.abort()
}

// 导出统一的对象（使用命名导出与其他 API 保持一致）
export const chatReviewApi = {
  createSession,
  getSessions,
  getHistory,
  chatStream
}
