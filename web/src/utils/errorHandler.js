/**
 * 统一错误处理工具
 * M-07: 统一前端 API 错误处理
 */

/**
 * 错误类型枚举
 */
export const ErrorTypes = {
  NETWORK_ERROR: 'NETWORK_ERROR',
  AUTH_ERROR: 'AUTH_ERROR',
  VALIDATION_ERROR: 'VALIDATION_ERROR',
  NOT_FOUND_ERROR: 'NOT_FOUND_ERROR',
  SERVER_ERROR: 'SERVER_ERROR',
  UNKNOWN_ERROR: 'UNKNOWN_ERROR'
}

/**
 * HTTP 状态码映射
 */
const StatusCodeMap = {
  400: { type: ErrorTypes.VALIDATION_ERROR, message: '请求参数错误' },
  401: { type: ErrorTypes.AUTH_ERROR, message: '未授权，请重新登录' },
  403: { type: ErrorTypes.AUTH_ERROR, message: '无权访问' },
  404: { type: ErrorTypes.NOT_FOUND_ERROR, message: '资源不存在' },
  500: { type: ErrorTypes.SERVER_ERROR, message: '服务器错误' },
  502: { type: ErrorTypes.SERVER_ERROR, message: '网关错误' },
  503: { type: ErrorTypes.SERVER_ERROR, message: '服务不可用' }
}

/**
 * 标准化错误对象
 * @param {Error} error - 原始错误对象
 * @param {string} context - 错误上下文（操作描述）
 * @returns {Object} 标准化的错误对象
 */
export function normalizeError(error, context = '') {
  // 网络错误
  if (!error.response) {
    return {
      type: ErrorTypes.NETWORK_ERROR,
      message: context ? `${context}失败：网络连接失败` : '网络连接失败',
      originalError: error,
      context
    }
  }

  // HTTP 错误
  const status = error.response.status
  const errorConfig = StatusCodeMap[status] || {
    type: ErrorTypes.UNKNOWN_ERROR,
    message: '未知错误'
  }

  // 尝试从响应中提取详细错误信息
  let detailMessage = errorConfig.message
  if (error.response.data) {
    if (typeof error.response.data === 'string') {
      detailMessage = error.response.data
    } else if (error.response.data.detail) {
      detailMessage = error.response.data.detail
    } else if (error.response.data.message) {
      detailMessage = error.response.data.message
    }
  }

  return {
    type: errorConfig.type,
    message: context ? `${context}失败：${detailMessage}` : detailMessage,
    statusCode: status,
    originalError: error,
    context,
    detail: error.response.data
  }
}

/**
 * 处理 API 错误并显示提示
 * @param {Error} error - 错误对象
 * @param {string} context - 错误上下文
 * @param {Object} options - 配置选项
 * @param {Function} options.showMessage - 是否显示错误消息（如 window.$message）
 * @param {Function} options.onError - 自定义错误处理回调
 * @returns {Object} 标准化的错误对象
 */
export function handleApiError(error, context = '', options = {}) {
  const normalizedError = normalizeError(error, context)

  // 默认控制台输出
  console.error(`[API Error] ${context || '未知操作'}:`, normalizedError)

  // 自定义错误处理回调
  if (options.onError) {
    options.onError(normalizedError)
  }

  // 显示错误消息（如果提供了 showMessage 函数）
  if (options.showMessage && normalizedError.message) {
    options.showMessage('error', normalizedError.message)
  }

  // 特殊处理：未授权错误，清除 token 并跳转登录
  if (normalizedError.type === ErrorTypes.AUTH_ERROR) {
    localStorage.removeItem('token')
    if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
      window.location.href = '/login'
    }
  }

  return normalizedError
}

/**
 * 包装 API 调用，自动处理错误
 * @param {Function} apiCall - API 调用函数
 * @param {string} context - 操作上下文
 * @param {Object} options - 配置选项（传递给 handleApiError）
 * @returns {Promise} API 调用结果
 */
export function withErrorHandling(apiCall, context = '', options = {}) {
  return apiCall().catch(error => {
    const normalizedError = handleApiError(error, context, options)
    // 重新抛出错误，让调用者可以进一步处理
    throw normalizedError
  })
}

/**
 * 创建带有错误处理的 API 包装器
 * @param {Function} apiFunction - 原始 API 函数
 * @param {string} context - 操作上下文
 * @param {Object} defaultOptions - 默认错误处理选项
 * @returns {Function} 包装后的 API 函数
 */
export function createApiWrapper(apiFunction, context, defaultOptions = {}) {
  return function(...args) {
    return withErrorHandling(
      () => apiFunction(...args),
      context,
      defaultOptions
    )
  }
}

/**
 * 批量错误处理
 * @param {Array<Promise>} promises - Promise 数组
 * @param {string} context - 错误上下文
 * @param {Object} options - 配置选项
 * @returns {Promise<Array>} 结果数组
 */
export async function handleBatchErrors(promises, context = '', options = {}) {
  try {
    return await Promise.all(promises)
  } catch (error) {
    handleApiError(error, context, options)
    throw error
  }
}

/**
 * 判断错误是否可重试
 * @param {Object} normalizedError - 标准化的错误对象
 * @returns {boolean} 是否可重试
 */
export function isRetryableError(normalizedError) {
  return normalizedError.type === ErrorTypes.NETWORK_ERROR ||
         (normalizedError.type === ErrorTypes.SERVER_ERROR &&
          normalizedError.statusCode >= 500)
}

/**
 * 导出默认的错误处理器
 */
export default {
  normalizeError,
  handleApiError,
  withErrorHandling,
  createApiWrapper,
  handleBatchErrors,
  isRetryableError,
  ErrorTypes
}
