# FileReview 和 ChatReview 页面重构方案

## 一、问题分析

### FileReview.vue (文件审查)
- 布局过于复杂，使用 n-row/n-col 分栏
- 聊天消息样式过于花哨
- CSS 变量使用过多
- 文件树区域高度计算复杂

### ChatReview.vue (对话审查)
- 聊天区域样式过于复杂
- 动画效果过多
- Markdown 样式过度定制

## 二、重构方案

### FileReview.vue
- 简化布局为上下结构
- 左侧面板：分支选择 + 文件树（可勾选）
- 右侧面板：审查结果列表
- 精简消息样式

### ChatReview.vue
- 简化顶部导航
- 聊天消息简洁样式
- 输入区域精简

## 三、文件修改

| 文件 | 修改内容 |
|------|---------|
| `web/src/views/FileReview.vue` | 简化布局、精简样式 |
| `web/src/views/ChatReview.vue` | 简化布局、精简样式 |