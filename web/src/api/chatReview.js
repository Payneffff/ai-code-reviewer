/**
 * 对话审查 API
 */
import api from './index'
import logger from '../utils/logger'

// 简单缓存配置
const CACHE_CONFIG = {
  enabled: true,
  ttl: 5 * 60 * 1000, // 5分钟过期
  maxSize: 50 // 最多缓存50个会话
}

// 内存缓存
const cache = new Map()

/**
 * 生成缓存键
 */
function getCacheKey(projectId, sessionId, params = '') {
  return `chat_${projectId}_${sessionId}_${params}`
}

/**
 * 检查缓存是否有效
 */
function isCacheValid(timestamp) {
  return Date.now() - timestamp < CACHE_CONFIG.ttl
}

/**
 * 清理过期缓存
 */
function cleanExpiredCache() {
  const now = Date.now()
  for (const [key, value] of cache.entries()) {
    if (!isCacheValid(value.timestamp)) {
      cache.delete(key)
    }
  }

  // 如果缓存过大，删除最老的
  if (cache.size > CACHE_CONFIG.maxSize) {
    const sortedKeys = Array.from(cache.keys()).sort((a, b) => {
      return cache.get(a).timestamp - cache.get(b).timestamp
    })
    const toRemove = sortedKeys.slice(0, cache.size - CACHE_CONFIG.maxSize)
    toRemove.forEach(key => cache.delete(key))
  }
}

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
  if (!CACHE_CONFIG.enabled) {
    return api.get(`/projects/${projectId}/chat/sessions`)
  }

  const cacheKey = getCacheKey(projectId, 'sessions')
  const cached = cache.get(cacheKey)

  if (cached && isCacheValid(cached.timestamp)) {
    logger.info(`[Cache] Using cached sessions for project ${projectId}`)
    return Promise.resolve(cached.data)
  }

  return api.get(`/projects/${projectId}/chat/sessions`).then(data => {
    cache.set(cacheKey, {
      data,
      timestamp: Date.now()
    })
    cleanExpiredCache()
    return data
  })
}

/**
 * 获取会话的历史消息（支持分页）
 * @param {number} projectId - 项目 ID
 * @param {string} sessionId - 会话 ID
 * @param {number} limit - 每次获取数量（默认50）
 * @param {number} offset - 偏移量（默认0）
 * @returns {Promise<{messages: Array<any>, pagination: Object}>}
 */
export function getHistory(projectId, sessionId, limit = 50, offset = 0) {
  if (!CACHE_CONFIG.enabled) {
    return api.get(`/projects/${projectId}/chat/history/${sessionId}`, {
      params: { limit, offset }
    })
  }

  const cacheKey = getCacheKey(projectId, sessionId, `history_${offset}_${limit}`)
  const cached = cache.get(cacheKey)

  if (cached && isCacheValid(cached.timestamp)) {
    logger.info(`[Cache] Using cached messages for session ${sessionId}`)
    return Promise.resolve(cached.data)
  }

  return api
    .get(`/projects/${projectId}/chat/history/${sessionId}`, {
      params: { limit, offset }
    })
    .then(data => {
      cache.set(cacheKey, {
        data,
        timestamp: Date.now()
      })
      cleanExpiredCache()
      return data
    })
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
      Authorization: `Bearer ${token}`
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

/**
 * 获取最新会话
 * @param {number} projectId - 项目 ID
 * @returns {Promise<{session: object|null}>}
 */
export function getLatestSession(projectId) {
  return api.get(`/projects/${projectId}/chat/latest`)
}

/**
 * 搜索消息
 * @param {number} projectId - 项目 ID
 * @param {string} sessionId - 会话 ID
 * @param {string} keyword - 搜索关键词
 * @param {number} limit - 最大数量
 * @returns {Promise<{messages: Array<any>, count: number}>}
 */
export function searchMessages(projectId, sessionId, keyword, limit = 20) {
  return api.get(`/projects/${projectId}/chat/search`, {
    params: { session_id: sessionId, keyword, limit }
  })
}

/**
 * 更新消息（编辑）
 * @param {number} messageId - 消息 ID
 * @param {string} content - 新内容
 * @returns {Promise<{message_id: number}>}
 */
export function updateMessage(messageId, content) {
  return api.put(`/chat/messages/${messageId}`, { content })
}

/**
 * 删除消息
 * @param {number} messageId - 消息 ID
 * @returns {Promise<{message_id: number}>}
 */
export function deleteMessage(messageId) {
  return api.delete(`/chat/messages/${messageId}`)
}

/**
 * 更新会话标签
 * @param {string} sessionId - 会话 ID
 * @param {Array<string>} tags - 标签列表
 * @returns {Promise<{session_id: string, tags: Array<string>>}
 */
export function updateSessionTags(sessionId, tags) {
  return api.put(`/chat/sessions/${sessionId}/tags`, { tags })
}

/**
 * 获取项目的所有标签
 * @param {number} projectId - 项目 ID
 * @returns {Promise<{tags: Array<string>>}
 */
export function getAllTags(projectId) {
  return api.get(`/projects/${projectId}/chat/tags`)
}
