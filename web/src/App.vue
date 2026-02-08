<template>
  <n-config-provider :theme="theme" :theme-overrides="themeOverrides">
    <n-message-provider>
      <n-dialog-provider>
        <n-notification-provider>
          <div class="app-wrapper">
            <router-view />
          </div>
        </n-notification-provider>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import { onErrorCaptured } from 'vue';
import { useMessage } from 'naive-ui';
import logger from './utils/logger';

// 主题配置
const theme = null; // 使用亮色主题

// 主题覆盖 - 自定义颜色
const themeOverrides = {
  common: {
    primaryColor: "#009688",
    primaryColorHover: "#33a99e",
    primaryColorPressed: "#00796b",
    primaryColorSuppl: "#009688",
    successColor: "#13c2c2",
    warningColor: "#fa8c16",
    errorColor: "#f5222d",
    infoColor: "#909399",
    borderRadius: "8px",
  },
};

// 错误处理
const message = useMessage();

onErrorCaptured((err, instance, info) => {
  // 捕获组件错误
  logger.error('Vue component error:', err);
  logger.error('Error info:', info);

  // 显示用户友好的错误提示
  message.error('应用发生错误，请刷新页面重试');

  // 阻止错误继续传播
  return false;
});

// 全局错误处理
window.addEventListener('unhandledrejection', (event) => {
  logger.error('Unhandled promise rejection:', event.reason);
  message.error('操作失败，请稍后重试');
});

window.addEventListener('error', (event) => {
  logger.error('Global error:', event.error);
});
</script>

<style>
*,
*::before,
*::after {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html,
body {
  height: 100%;
  overflow: hidden;
}

#app {
  height: 100%;
  background-color: #f5f7fa;
  overflow: hidden;
}

.app-wrapper {
  height: 100%;
  width: 100%;
  overflow: hidden;
}
</style>
