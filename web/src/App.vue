<template>
  <n-config-provider :theme="theme" :theme-overrides="themeOverrides">
    <n-message-provider>
      <n-dialog-provider>
        <n-notification-provider>
          <router-view />
        </n-notification-provider>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import { computed } from "vue";
import { darkTheme } from "naive-ui";

// 主题配置
const theme = null; // 使用亮色主题，设置为 darkTheme 可切换到深色主题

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
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

#app {
  min-height: 100vh;
  background-color: #f5f7fa;
}
</style>
