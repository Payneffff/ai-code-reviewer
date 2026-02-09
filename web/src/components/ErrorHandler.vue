<template>
  <div class="error-handler">
    <!-- 此组件只用于错误处理，不渲染任何内容 -->
  </div>
</template>

<script setup>
import { onErrorCaptured, onUnmounted } from 'vue'
import { useMessage } from 'naive-ui'
import logger from '@/utils/logger'

const message = useMessage()

// 捕获组件错误
onErrorCaptured((err, instance, info) => {
  // 捕获组件错误
  logger.error('Vue component error:', err)
  logger.error('Error info:', info)

  // 显示用户友好的错误提示
  message.error('应用发生错误，请刷新页面重试')

  // 阻止错误继续传播
  return false
})

// 全局错误处理
const handleUnhandledRejection = (event) => {
  logger.error('Unhandled promise rejection:', event.reason)
  message.error('操作失败，请稍后重试')
}

const handleGlobalError = (event) => {
  logger.error('Global error:', event.error)
}

window.addEventListener('unhandledrejection', handleUnhandledRejection)
window.addEventListener('error', handleGlobalError)

// 组件卸载时移除事件监听器
onUnmounted(() => {
  window.removeEventListener('unhandledrejection', handleUnhandledRejection)
  window.removeEventListener('error', handleGlobalError)
})
</script>

<style scoped>
.error-handler {
  display: none;
}
</style>
