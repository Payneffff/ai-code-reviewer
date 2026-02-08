# 前端自动格式化配置指南

**配置日期**：2026-02-08
**前端框架**：Vue 3 + Vite + Naive UI
**格式化工具**：ESLint + EditorConfig + Husky

---

## 📋 配置概览

### 已配置的自动格式化功能

| 功能 | 配置方式 | 触发时机 | 状态 |
|------|----------|----------|------|
| **保存时格式化** | VSCode settings.json | 每次保存文件 | ✅ 已配置 |
| **编辑器配置** | .editorconfig | 打开文件时 | ✅ 已配置 |
| **提交前检查** | Husky pre-commit hook | Git 提交前 | ✅ 已配置 |
| **暂存文件格式化** | lint-staged | Git 提交前 | ✅ 已配置 |

---

## 🎯 配置文件说明

### 1. VSCode 配置

#### 文件：`.vscode/settings.json`

**核心配置**：
```json
{
  // 启用 ESLint
  "eslint.enable": true,
  "eslint.run": "onSave",

  // 保存时自动修复
  "editor.codeActionsOnSave": {
    "source.fixAll.eslint": "explicit"
  },

  // 保存时格式化
  "editor.formatOnSave": true,

  // 针对 Vue 文件使用 ESLint
  "[vue]": {
    "editor.defaultFormatter": "dbaeumer.vscode-eslint"
  }
}
```

**效果**：
- ✅ 保存文件时自动运行 ESLint --fix
- ✅ 自动修复代码规范问题（分号、引号、缩进等）
- ✅ 支持所有前端文件类型

### 2. EditorConfig 配置

#### 文件：`.editorconfig`

**核心配置**：
```ini
[*]
charset = utf-8
indent_style = space
indent_size = 2
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
```

**支持的文件类型**：
- ✅ Vue 文件 (*.vue)
- ✅ JavaScript 文件 (*.js, *.jsx)
- ✅ TypeScript 文件 (*.ts, *.tsx)
- ✅ JSON 文件 (*.json)
- ✅ CSS/SCSS 文件 (*.css, *.scss)
- ✅ Markdown 文件 (*.md)

**效果**：
- ✅ 统一缩进为 2 空格
- ✅ 统一换行符为 LF
- ✅ 自动移除行尾空格
- ✅ 文件末尾添加换行

### 3. Husky + lint-staged 配置

#### Git Hooks

**pre-commit hook** (`.husky/pre-commit`)
```bash
#!/usr/bin/env sh
npm run lint -- --max-warnings=0

if [ $? -ne 0 ]; then
  echo "❌ ESLint 检查失败"
  echo "   运行 'npm run lint:fix' 自动修复"
  exit 1
fi
```

**lint-staged 配置** (`package.json`)
```json
"lint-staged": {
  "*.{js,jsx,ts,tsx,vue}": [
    "eslint --fix"
  ]
}
```

**效果**：
- ✅ Git 提交前自动运行 ESLint
- ✅ 只检查和格式化暂存的文件
- ✅ 如果有错误，阻止提交并提示修复

---

## 🚀 使用指南

### 第一次使用（配置安装）

#### 1. 安装依赖
```bash
cd web
npm install
```

**会自动安装**：
- `husky` - Git hooks 管理
- `lint-staged` - Git 暂存文件处理
- `eslint` - 代码检查
- `eslint-plugin-vue` - Vue 支持

#### 2. 初始化 Husky
```bash
npm run prepare
```

**会创建**：
- `.husky/` 目录
- Git hooks (pre-commit, commit-msg 等)

#### 3. 安装 VSCode 插件
打开 VSCode，会自动推荐安装以下插件：
- ESLint
- Volar (Vue 3 支持)

---

### 日常使用

#### 自动格式化流程

**方式 1：保存时自动格式化（推荐）**
```
1. 编辑文件
2. 保存文件 (Ctrl+S / Cmd+S)
3. ✅ ESLint 自动修复代码规范问题
```

**方式 2：手动格式化**
```bash
# 格式化所有文件
npm run format

# 或使用 lint:fix
npm run lint:fix
```

**方式 3：Git 提交前自动格式化**
```bash
git add .
git commit -m "feat: 添加新功能"
# ✅ Husky 自动运行 ESLint 并格式化暂存文件
```

---

## ✅ 验证配置

### 测试自动格式化

#### 1. 创建测试文件
```bash
cd web/src
echo "const test='value';" >> test.js
```

#### 2. 在 VSCode 中打开并保存
- 打开 `test.js`
- 保存文件 (Ctrl+S)
- ✅ 文件自动格式化为：`const test = 'value'`

#### 3. 检查 Git hook
```bash
cd web
git add test.js
git commit -m "test: 测试自动格式化"
# ✅ Husky 自动运行 ESLint
```

---

## 🛠️ 常见问题解决

### 问题 1：保存时没有自动格式化

**检查项**：
1. ✅ 确认安装了 ESLint 插件
2. ✅ 确认启用了 ESLint (`View -> Command Palette -> ESLint: Enable ESLint`)
3. ✅ 确认 VSCode 设置已生效

**解决方法**：
```bash
# 1. 重启 VSCode
# 2. 检查 ESLint 插件是否启用
# 3. 运行 npm run lint 检查配置
```

### 问题 2：Git hook 不生效

**检查项**：
1. ✅ 运行了 `npm run prepare`
2. ✅ `.husky/` 目录存在
3. ✅ Git hooks 已配置

**解决方法**：
```bash
# 重新初始化 Husky
cd web
npm run prepare
git config core.hooksPath .husky

# 验证 hook
cat .husky/pre-commit
```

### 问题 3：格式化导致功能错误

**临时禁用**：
```bash
# 跳过 hook 提交
git commit -m "fix: 紧急修复" --no-verify
```

**永久禁用**：
```bash
# 删除 .husky 目录
rm -rf .husky
git config core.hooksPath ''
```

---

## 📝 ESLint 规则说明

### 核心规则

| 规则 | 级别 | 说明 |
|------|------|------|
| `no-console` | warn | 生产环境警告 |
| `no-var` | error | 禁止使用 var |
| `semi` | error | 禁止使用分号 |
| `quotes` | warn | 优先使用单引号 |
| `comma-dangle` | error | 禁止尾随逗号 |
| `no-duplicate-imports` | warn | 禁止重复导入 |

### Vue 特定规则

| 规则 | 状态 | 说明 |
|------|------|------|
| `vue/multi-word-component-names` | off | 允许单词组件名 |
| `vue/max-attributes-per-line` | off | 不限制每行属性数量 |
| `vue/html-indent` | off | 不检查 HTML 缩进 |

---

## 🔧 自定义配置

### 修改规则强度

编辑 `.eslintrc.cjs`：

```javascript
rules: {
  // 更严格
  'no-console': 'error',  // 开发环境也禁止 console

  // 更宽松
  'no-unused-vars': 'off',  // 忽略未使用变量
  'quotes': 'off'          // 允许双引号
}
```

### 添加新的规则

```javascript
rules: {
  // 新增规则
  'no-magic-numbers': 'warn',
  'prefer-const': 'error'
}
```

---

## 📚 相关资源

- [ESLint 官方文档](https://eslint.org/)
- [Husky 文档](https://typicode.github.io/husky/)
- [lint-staged 文档](https://github.com/okonet/lint-staged)
- [EditorConfig 文档](https://editorconfig.org/)
- [VSCode ESLint 插件](https://marketplace.visualstudio.com/items?itemName=dbaeumer.vscode-eslint)

---

## 🎯 最佳实践

### 日常开发流程
1. ✅ 编辑代码
2. ✅ 保存文件（自动格式化）
3. ✅ 查看修改（Git diff）
4. ✅ 提交代码（自动检查）

### 代码审查
1. ✅ ESLint 零错误
2. ✅ 代码风格统一
3. ✅ 减少审查时间

### 团队协作
1. ✅ 统一代码风格
2. ✅ 自动化格式化
3. ✅ 防止不规范代码进入仓库

---

**配置完成时间**：2026-02-08
**配置状态**：✅ **已完成**
**自动格式化**：✅ **已启用**
