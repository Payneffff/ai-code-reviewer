/**
 * 统一的日志工具
 * 在开发环境输出日志，生产环境不输出
 */

const isDev = import.meta.env.MODE === 'development'

export const logger = {
  debug: (...args) => {
    if (isDev) {
      console.log('[DEBUG]', ...args)
    }
  },

  info: (...args) => {
    if (isDev) {
      console.info('[INFO]', ...args)
    }
  },

  warn: (...args) => {
    if (isDev) {
      console.warn('[WARN]', ...args)
    }
  },

  error: (...args) => {
    // 错误日志始终输出
    console.error('[ERROR]', ...args)
  }
}

export default logger
