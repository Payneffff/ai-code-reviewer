import { onUnmounted } from 'vue'
import logger from '@/utils/logger'

/**
 * 自动刷新 Hook
 * @param {Function} callback - 要执行的回调函数
 * @param {number} interval - 刷新间隔（毫秒），默认 30000ms（30秒）
 * @returns {{ start: Function, stop: Function }}
 */
export function useAutoRefresh(callback, interval = 30000) {
  let timer = null

  const start = () => {
    if (timer) {
      clearInterval(timer)
    }
    timer = setInterval(callback, interval)
    if (import.meta.env.MODE === 'development') {
      logger.debug(`[AutoRefresh] Started with interval: ${interval}ms`)
    }
  }

  const stop = () => {
    if (timer) {
      clearInterval(timer)
      timer = null
      if (import.meta.env.MODE === 'development') {
        logger.debug('[AutoRefresh] Stopped')
      }
    }
  }

  // 组件卸载时自动停止
  onUnmounted(() => {
    stop()
  })

  return {
    start,
    stop
  }
}
