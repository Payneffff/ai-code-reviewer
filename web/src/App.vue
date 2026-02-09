<template>
  <n-config-provider
    :theme="theme"
    :theme-overrides="themeOverrides"
    :locale="zhCN"
    :date-locale="dateZhCN"
  >
    <n-message-provider placement="bottom" :max="3">
      <n-dialog-provider>
        <n-notification-provider>
          <div class="app-wrapper">
            <ErrorHandler />
            <router-view />
          </div>
        </n-notification-provider>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import { zhCN, dateZhCN } from 'naive-ui'
import ErrorHandler from './components/ErrorHandler.vue'

// 主题配置
const theme = null // 使用亮色主题

// 主题覆盖 - 自定义颜色
const themeOverrides = {
  common: {
    primaryColor: '#009688',
    primaryColorHover: '#33a99e',
    primaryColorPressed: '#00796b',
    primaryColorSuppl: '#009688',
    successColor: '#13c2c2',
    warningColor: '#fa8c16',
    errorColor: '#f5222d',
    infoColor: '#909399',
    borderRadius: '8px'
  }
}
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

/* Message 提示样式调整 - 避免遮挡顶部菜单 */
:deep(.n-message-container) {
  top: 70px !important; /* 从顶部菜单下方开始（菜单高度56px + 间距） */
}

/* 抽屉全局样式 - 去除所有抽屉的圆角 */
:deep(.n-drawer) {
  border-radius: 0 !important;
}

:deep(.n-drawer-content) {
  border-radius: 0 !important;
}

:deep(.n-drawer-body-content-wrapper) {
  border-radius: 0 !important;
}

/* 移动端适配 */
@media (max-width: 768px) {
  :deep(.n-message-container) {
    top: 60px !important;
  }
}
</style>
