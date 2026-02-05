## 目标
将 Element Plus 和 Element Plus Icons 改为自动导入方式，减少手动导入代码，优化开发体验。

## 当前状态
- `main.js` 中全局注册 Element Plus 和所有图标
- 各 Vue 文件中手动导入组件和图标（如 `import { Search, FolderOpened } from '@element-plus/icons-vue'`）
- 手动导入消息组件（如 `import { ElMessage } from 'element-plus'`）

## 修改计划

### 1. 安装依赖
需要安装以下开发依赖：
- `unplugin-auto-import` - 自动导入 API（如 ElMessage）
- `unplugin-vue-components` - 自动导入 Vue 组件
- `unplugin-icons` - 自动导入图标（可选，但推荐）

### 2. 修改 `vite.config.js`
添加自动导入插件配置：
- 配置 `AutoImport` 插件，自动导入 Element Plus 的 API（ElMessage, ElMessageBox 等）
- 配置 `Components` 插件，自动导入 Element Plus 组件
- 配置 `IconsResolver` 自动解析图标

### 3. 修改 `main.js`
- 移除 `import ElementPlus from 'element-plus'`
- 移除 `app.use(ElementPlus)`
- 移除图标的全局注册循环
- 保留样式导入 `import 'element-plus/dist/index.css'`

### 4. 清理 Vue 文件中的手动导入
移除以下手动导入语句：
- `import { ElMessage, ElMessageBox } from 'element-plus'`
- `import { User, Lock, Search, FolderOpened } from '@element-plus/icons-vue'`

### 5. 添加类型声明（可选但推荐）
创建 `auto-imports.d.ts` 和 `components.d.ts` 类型声明文件

## 预期效果
- 组件自动导入：`<el-button>` 无需手动 import
- API 自动导入：`ElMessage.success()` 无需手动 import
- 图标自动导入：`<el-icon><Search /></el-icon>` 无需手动 import

请确认后，我将开始执行这些修改。