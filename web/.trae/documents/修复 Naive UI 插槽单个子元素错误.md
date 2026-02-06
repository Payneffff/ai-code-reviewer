## 问题分析

项目中存在多个 Naive UI 组件使用不当导致的 `slot[trigger] should have exactly one child` 错误。Naive UI 的某些组件（如 n-dropdown、n-popover、n-tooltip 等）要求插槽内只能有一个根元素。

## 需要修复的文件

### 1. MainLayout.vue (第24-34行) - 高风险
**问题**: `n-dropdown` 的 `#trigger` 插槽内有多个子元素
**解决方案**: 确保只有一个根元素包裹所有内容

### 2. ReviewDetailDialog.vue (第33-40行) - 中风险
**问题**: `n-a` 组件内部有文本和 `#icon` 插槽
**解决方案**: 将文本包裹在 `span` 中

### 3. ProjectDetail.vue (第62-69行) - 中风险
**问题**: 同上，`n-a` 组件内部有文本和 `#icon` 插槽
**解决方案**: 将文本包裹在 `span` 中

### 4. ReviewLogs.vue (第67-72行) - 中风险
**问题**: `n-button` 同时使用了 `#icon` 插槽和默认文本插槽
**解决方案**: 使用 `render-icon` 属性替代 `#icon` 插槽

### 5. FileReview.vue (第55-63行) - 低风险
**问题**: `n-input` 的 `#suffix` 插槽中 `n-button` 包含文本
**解决方案**: 检查并确保单根元素

## 修复步骤

1. 修复 MainLayout.vue 的 n-dropdown trigger 插槽
2. 修复 ReviewDetailDialog.vue 的 n-a 组件
3. 修复 ProjectDetail.vue 的 n-a 组件
4. 修复 ReviewLogs.vue 的 n-button 组件
5. 检查 FileReview.vue 的 n-input suffix 插槽
6. 验证所有修复并测试

请确认此计划后，我将开始执行修复。