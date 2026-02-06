## 彻底重构前端样式计划

### 目标
完全清理所有自定义 CSS，使用 Element Plus SCSS 主题系统重新构建样式。

---

### 实施步骤

#### Step 1: 备份当前样式文件
```bash
# 备份现有样式
mkdir -p web/src/styles/backup
cp web/src/styles/global.css web/src/styles/backup/
cp web/src/style.css web/src/styles/backup/
```

#### Step 2: 创建 Element Plus 主题配置文件
**文件**: `web/src/styles/element-plus.scss`

```scss
// 覆盖 Element Plus 默认变量
@forward 'element-plus/theme-chalk/src/common/var.scss' with (
  $colors: (
    'primary': ('base': #409EFF),
    'success': ('base': #67C23A),
    'warning': ('base': #E6A23C),
    'danger': ('base': #F56C6C),
    'info': ('base': #909399),
  ),
  $text-color: (
    'primary': #303133,
    'regular': #606266,
    'secondary': #909399,
    'placeholder': #C0C4CC,
  ),
  $border-color: (
    'base': #dcdfe6,
    'light': #e4e7ed,
    'lighter': #ebeef5,
  ),
  $fill-color: (
    'base': #f0f2f5,
    'light': #f5f7fa,
    'blank': #ffffff,
  ),
  $border-radius: (
    'base': 8px,
    'small': 4px,
    'round': 20px,
    'circle': 100%,
  ),
  $box-shadow: (
    'base': 0 2px 12px 0 rgba(0, 0, 0, 0.1),
    'light': 0 2px 4px rgba(0, 0, 0, 0.12),
  ),
  $font-size: (
    'extra-large': 20px,
    'large': 18px,
    'medium': 16px,
    'base': 14px,
    'small': 13px,
    'extra-small': 12px,
  )
);

// 导入 Element Plus 样式
@use 'element-plus/theme-chalk/src/index.scss' as *;
```

#### Step 3: 修改 Vite 配置
**文件**: `web/vite.config.js`

添加 CSS 预处理器配置：
```javascript
css: {
  preprocessorOptions: {
    scss: {
      additionalData: `@use "@/styles/element-plus.scss" as *;`
    }
  }
}
```

#### Step 4: 重写全局样式（极简版）
**文件**: `web/src/styles/global.scss`

只保留业务必需的工具类：
```scss
// 只保留页面布局、工具类等非组件样式
.page-container { padding: 20px; }
.text-center { text-align: center; }
// ... 其他工具类
```

#### Step 5: 清理所有 Vue 组件样式
逐个清理以下文件中的 `<style>` 块：
- `web/src/views/ReviewLogs.vue` - 删除所有自定义样式
- `web/src/components/ReviewDetailDialog.vue` - 删除所有自定义样式
- `web/src/views/Dashboard.vue` - 删除所有自定义样式
- `web/src/views/ProjectConfig.vue` - 删除所有自定义样式
- `web/src/views/FileReview.vue` - 删除所有自定义样式
- `web/src/views/ChatReview.vue` - 删除所有自定义样式
- `web/src/layouts/MainLayout.vue` - 删除所有自定义样式
- 其他组件...

#### Step 6: 修改 main.js 入口
**文件**: `web/src/main.js`

```javascript
import { createApp } from "vue";
import { createPinia } from "pinia";
import router from "./router";

// 只导入主题和极简全局样式
import "@/styles/element-plus.scss";
import "@/styles/global.scss";

import App from "./App.vue";

const app = createApp(App);
const pinia = createPinia();

app.use(pinia);
app.use(router);
app.mount("#app");
```

#### Step 7: 删除旧样式文件
```bash
rm web/src/style.css
rm web/src/styles/global.css
```

---

### 需要修改的文件清单

| 序号 | 文件路径 | 操作 |
|------|----------|------|
| 1 | `web/src/styles/element-plus.scss` | 新建 |
| 2 | `web/src/styles/global.scss` | 新建（替换 global.css）|
| 3 | `web/vite.config.js` | 修改 |
| 4 | `web/src/main.js` | 修改 |
| 5 | `web/src/style.css` | 删除 |
| 6 | `web/src/styles/global.css` | 删除 |
| 7 | `web/src/views/ReviewLogs.vue` | 清理样式 |
| 8 | `web/src/components/ReviewDetailDialog.vue` | 清理样式 |
| 9 | `web/src/views/Dashboard.vue` | 清理样式 |
| 10 | `web/src/views/*.vue` | 清理样式 |
| 11 | `web/src/components/**/*.vue` | 清理样式 |

---

### 预期结果
- 自定义 CSS 从 ~1000+ 行减少到 ~50 行
- 所有样式通过 Element Plus 主题变量控制
- 统一的设计风格
- 易于维护和主题切换

---

请确认后，我将开始执行这个彻底重构计划。