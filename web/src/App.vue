<template>
  <n-config-provider
    :theme="theme"
    :theme-overrides="themeOverrides"
  >
    <n-message-provider>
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
</style>
