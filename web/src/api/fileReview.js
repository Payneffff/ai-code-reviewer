import api from './index'

export const fileReviewApi = {
  /**
   * 获取项目分支列表
   */
  getBranches(projectId) {
    return api.get(`/projects/${projectId}/branches`)
  },

  /**
   * 获取文件树
   */
  getFileTree(projectId, params) {
    return api.get(`/projects/${projectId}/filetree`, { params })
  },

  /**
   * 获取文件内容
   */
  getFileContent(projectId, params) {
    return api.get(`/projects/${projectId}/file-content`, { params })
  },

  /**
   * 审查文件（支持多个文件）- 同步方式
   */
  reviewFiles(projectId, data) {
    return api.post(`/projects/${projectId}/review/file`, data)
  },

  /**
   * SSE 流式审查文件（支持多个文件）
   * @param {number} projectId - 项目 ID
   * @param {Object} data - 审查数据
   * @param {string} data.branch - 分支名称
   * @param {string[]} data.file_paths - 文件路径列表
   * @param {Object} callbacks - 回调函数
   * @param {Function} callbacks.onStart - 开始回调
   * @param {Function} callbacks.onProgress - 进度回调 (current, total, filePath)
   * @param {Function} callbacks.onResult - 单个文件结果回调 (fileIndex, data)
   * @param {Function} callbacks.onDone - 完成回调 (totalResults, totalErrors)
   * @param {Function} callbacks.onError - 错误回调 (error)
   * @param {Function} callbacks.onRetrying - 重试回调 (retryCount, maxRetries)
   * @returns {Function} - 取消函数
   */
  reviewFilesStream(
    projectId,
    data,
    { onStart, onProgress, onResult, onDone, onError, onRetrying }
  ) {
    const token = localStorage.getItem('token')
    const baseURL = import.meta.env.VITE_API_BASE_URL || '/api'
    const url = `${baseURL}/projects/${projectId}/review/file/stream`

    const controller = new AbortController()
    const maxRetries = 3
    let retryCount = 0
    let isCancelled = false

    const connectStream = () => {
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
          if (isCancelled) return

          // 成功连接后重置重试计数
          retryCount = 0

          if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
          }

          const reader = response.body.getReader()
          const decoder = new TextDecoder()
          let buffer = ''

          const processText = ({ done, value }) => {
            if (done || isCancelled) {
              if (!isCancelled) onDone && onDone()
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
                  const eventData = JSON.parse(jsonStr)

                  if (eventData.type === 'start') {
                    onStart && onStart(eventData.total)
                  } else if (eventData.type === 'progress') {
                    onProgress &&
                      onProgress(eventData.current, eventData.total, eventData.file_path)
                  } else if (eventData.type === 'result') {
                    onResult && onResult(eventData.file_index, eventData.data)
                  } else if (eventData.type === 'done') {
                    onDone && onDone(eventData.total_results, eventData.total_errors)
                    return
                  } else if (eventData.type === 'error') {
                    // 文件级别的错误，通过 onResult 回调传递
                    if (eventData.file_index !== undefined) {
                      onResult &&
                        onResult(eventData.file_index, {
                          file_path: eventData.file_path,
                          error: eventData.message
                        })
                    } else {
                      // 全局错误，不重试
                      onError && onError(new Error(eventData.message))
                      return
                    }
                  }
                } catch (e) {
                  console.error('Failed to parse SSE data:', jsonStr, e)
                }
              }
            }

            return reader.read().then(processText)
          }

          return reader.read().then(processText)
        })
        .catch(error => {
          if (isCancelled) return

          if (error.name === 'AbortError') {
            // 用户主动取消，不输出日志
            return
          }

          // 网络错误或超时，尝试重连
          if (retryCount < maxRetries) {
            retryCount++
            // 重试日志由调用方处理

            // 通知重试状态
            onRetrying && onRetrying(retryCount, maxRetries)

            // 延迟重连（递增延迟：1s, 2s, 3s）
            setTimeout(() => {
              if (!isCancelled) connectStream()
            }, 1000 * retryCount)
          } else {
            // 错误通过 onError 回调传递
            onError && onError(new Error(`连接失败，已重试 ${maxRetries} 次`))
          }
        })
    }

    // 开始连接
    connectStream()

    // 返回取消函数
    return () => {
      isCancelled = true
      controller.abort()
    }
  },

  /**
   * 获取项目文件审查记录（历史记录）
   */
  getFileReviewLogs(projectId, params = {}) {
    return api.get(`/projects/${projectId}/file-review/logs`, { params })
  },

  /**
   * 获取审查队列状态
   * @returns {Promise} 队列状态信息
   */
  getQueueStatus() {
    return api.get('/review/queue/status')
  }
}
