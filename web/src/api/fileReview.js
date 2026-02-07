import api from "./index";

export const fileReviewApi = {
  /**
   * 获取项目分支列表
   */
  getBranches(projectId) {
    return api.get(`/projects/${projectId}/branches`);
  },

  /**
   * 获取文件树
   */
  getFileTree(projectId, params) {
    return api.get(`/projects/${projectId}/filetree`, { params });
  },

  /**
   * 审查文件（支持多个文件）- 同步方式
   */
  reviewFiles(projectId, data) {
    return api.post(`/projects/${projectId}/review/file`, data);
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
   * @returns {Function} - 取消函数
   */
  reviewFilesStream(projectId, data, { onStart, onProgress, onResult, onDone, onError }) {
    const token = localStorage.getItem('token')
    const baseURL = import.meta.env.VITE_API_BASE_URL || "/api"
    const url = `${baseURL}/projects/${projectId}/review/file/stream`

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

                if (data.type === 'start') {
                  onStart && onStart(data.total)
                } else if (data.type === 'progress') {
                  onProgress && onProgress(data.current, data.total, data.file_path)
                } else if (data.type === 'result') {
                  onResult && onResult(data.file_index, data.data)
                } else if (data.type === 'done') {
                  onDone && onDone(data.total_results, data.total_errors)
                  return
                } else if (data.type === 'error') {
                  // 文件级别的错误，通过 onResult 回调传递
                  if (data.file_index !== undefined) {
                    onResult && onResult(data.file_index, { file_path: data.file_path, error: data.message })
                  } else {
                    // 全局错误
                    onError && onError(new Error(data.message))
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
        if (error.name === 'AbortError') {
          console.log('Stream cancelled by user')
        } else {
          onError && onError(error)
        }
      })

    // 返回取消函数
    return () => controller.abort()
  },

  /**
   * 获取项目文件审查记录（历史记录）
   */
  getFileReviewLogs(projectId, params = {}) {
    return api.get(`/projects/${projectId}/file-review/logs`, { params });
  },
};
