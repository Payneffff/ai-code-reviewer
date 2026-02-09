/**
 * 统一错误处理 Composable
 *
 * 提供统一的错误处理逻辑，避免在多个组件中重复错误处理代码
 *
 * @returns {Object} 错误处理相关的方法
 *
 * @example
 * // 在组件中使用
 * <script setup>
 * import { useErrorHandler } from '@/composables/useErrorHandler'
 *
 * const { handleError } = useErrorHandler()
 *
 * const fetchData = async () => {
 *   try {
 *     // API 调用
 *   } catch (error) {
 *     handleError(error, '加载数据失败')
 *   }
 * }
 * </script>
 */
import { useMessage } from 'naive-ui'

export function useErrorHandler() {
  const message = useMessage()

  /**
   * 统一错误处理
   * @param {Error} error - 错误对象
   * @param {string} defaultMessage - 默认错误消息
   * @param {Object} options - 配置选项
   * @param {boolean} options.showMessage - 是否显示错误消息（默认：true）
   * @param {boolean} options.logToConsole - 是否输出到控制台（默认：true）
   * @returns {string} 错误消息
   */
  const handleError = (error, defaultMessage = '操作失败', options = {})=> {
    const {
      showMessage = true,
      logToConsole = true
    } = options

    let errorMsg = defaultMessage

    // 输出到控制台
    if (logToConsole) {
      console.error('Error:', error)
    }

    // 处理不同类型的错误
    if (error && error.response) {
      // HTTP 错误响应
      const status = error.response.status
      const data = error.response.data

      switch (status) {
        case 400:
          errorMsg = data?.detail || '请求参数错误'
          break
        case 401:
          errorMsg = '登录已过期，请重新登录'
          // 延迟跳转到登录页
          setTimeout(() => {
            localStorage.removeItem('token')
            window.location.href = '/login'
          }, 1000)
          break
        case 403:
          errorMsg = '权限不足，无法访问此资源'
          break
        case 404:
          errorMsg = '请求的资源不存在'
          break
        case 422:
          errorMsg = data?.detail || '数据验证失败'
          break
        case 500:
          errorMsg = '服务器错误，请稍后重试'
          break
        case 502:
        case 503:
        case 504:
          errorMsg = '服务暂时不可用，请稍后重试'
          break
        default:
          errorMsg = data?.detail || defaultMessage
      }
    } else if (error && error.message) {
      // JavaScript 错误
      errorMsg = error.message
    } else if (typeof error === 'string') {
      // 字符串错误
      errorMsg = error
    }

    // 显示错误消息
    if (showMessage) {
      message.error(errorMsg)
    }

    return errorMsg
  }

  /**
   * 处理 API 错误（专门用于 fetch API）
   * @param {Response} response - Fetch Response 对象
   * @param {string} defaultMessage - 默认错误消息
   * @returns {Promise<Error>} 错误对象
   */
  const handleApiError = async (response, defaultMessage = '请求失败') => {
    let errorMsg = defaultMessage

    try {
      const data = await response.json()
      errorMsg = data?.detail || data?.message || defaultMessage
    } catch (e) {
      errorMsg = `HTTP ${response.status}: ${response.statusText}`
    }

    const error = new Error(errorMsg)
    error.status = response.status
    error.response = response

    return handleError(error, errorMsg)
  }

  return {
    handleError,
    handleApiError
  }
}

export default useErrorHandler
