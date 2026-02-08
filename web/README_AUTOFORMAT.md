# 前端自动格式化 - 快速设置

## 🚀 一键设置（推荐）

### 第 1 步：安装依赖
```bash
cd web
npm install
```

**会自动安装**：
- ✅ husky - Git hooks 管理
- ✅ lint-staged - 暂存文件格式化
- ✅ eslint - 代码检查
- ✅ eslint-plugin-vue - Vue 支持

### 第 2 步：初始化 Git Hooks
```bash
npm run prepare
```

**会创建**：
- ✅ `.husky/` 目录
- ✅ Git pre-commit hook

### 第 3 步：验证配置
```bash
# 检查配置
npm run lint

# 测试格式化
echo "const test='value';" > test.js
# 在 VSCode 中打开并保存 test.js
# 应该自动格式化为：const test = 'value'

# 清理测试文件
rm test.js
```

---

## ✅ 配置完成后的效果

### 保存文件时
1. 编辑代码
2. 按 `Ctrl+S` / `Cmd+S` 保存
3. ✅ **ESLint 自动修复代码规范问题**
   - 移除分号
   - 统一单引号
   - 修复缩进
   - 移除尾随逗号

### Git 提交时
1. `git add .`
2. `git commit -m "message"`
3. ✅ **自动检查和格式化暂存文件**
   - 运行 ESLint 检查
   - 自动修复暂存文件
   - 如果有错误，阻止提交

---

## 📝 已配置的文件

| 文件 | 作用 | 状态 |
|------|------|------|
| `.vscode/settings.json` | VSCode 配置 | ⚠️ 被 .gitignore 忽略（需手动配置） |
| `.editorconfig` | 编辑器统一配置 | ✅ 已提交 |
| `.eslintrc.cjs` | ESLint 规则配置 | ✅ 已提交 |
| `.husky/pre-commit` | Git pre-commit hook | ✅ 已提交 |
| `.lintstagedrc.js` | lint-staged 配置 | ✅ 已提交 |
| `package.json` | 依赖和脚本 | ✅ 已更新 |

---

## 🎯 使用方式

### 方式 1：保存时自动格式化（默认）

**在 VSCode 中**：
1. 打开任意 `.vue` 或 `.js` 文件
2. 编辑代码（故意写乱一点）
   ```javascript
   const test="value";//故意不规范
   var num=123;
   ```
3. 保存文件 (`Ctrl+S`)
4. ✅ 自动格式化为：
   ```javascript
   const test = 'value'
   const num = 123
   ```

### 方式 2：手动格式化所有文件

```bash
cd web
npm run format
```

### 方式 3：修复特定文件

```bash
# 只格式化 App.vue
npx eslint src/App.vue --fix
```

---

## 🛠️ VSCode 配置（被忽略）

由于 `.gitignore` 忽略了 `.vscode/` 目录，你需要手动创建配置：

### 创建 VSCode 配置
```bash
mkdir -p web/.vscode
cat > web/.vscode/settings.json << 'EOF'
{
  "eslint.enable": true,
  "eslint.run": "onSave",
  "editor.codeActionsOnSave": {
    "source.fixAll.eslint": "explicit"
  },
  "editor.formatOnSave": true
}
EOF
```

### 安装推荐插件
在 VSCode 中安装：
- ESLint (dbaeumer.vscode-eslint)
- Volar (Vue.volar)

---

## ⚙️ 工作原理

### 自动格式化流程

```
保存文件 (Ctrl+S)
    ↓
VSCode 检测到保存
    ↓
调用 ESLint --fix
    ↓
修复代码规范问题
    ✅ 完成
```

### Git 提交流程

```
git add .
    ↓
git commit
    ↓
Husky pre-commit hook 触发
    ↓
lint-staged 格式化暂存文件
    ↓
运行 npm run lint 检查
    ↓
✅ 通过 → 允许提交
❌ 失败 → 阻止提交
```

---

## 🔍 验证配置

### 测试 1：检查 ESLint
```bash
cd web
npm run lint
# 应该显示：✖ 12 problems (0 errors, 12 warnings)
```

### 测试 2：测试格式化
```bash
cd web/src
echo "var x=1;" > test.js
# 在 VSCode 中打开并保存
# 应该格式化为：const x = 1
rm test.js
```

### 测试 3：测试 Git hook
```bash
cd web
echo "var y=2;" > test.js
git add test.js
git commit -m "test"
# 应该自动格式化并检查
rm test.js
```

---

## 📋 常见问题

### Q1：保存时没有自动格式化？

**解决**：
1. 安装 ESLint 插件
2. 确认 `.vscode/settings.json` 配置正确
3. 检查 ESLint 是否启用：`Cmd+Shift+P` → `ESLint: Enable ESLint`

### Q2：Git hook 不生效？

**解决**：
```bash
cd web
npm run prepare
git config core.hooksPath .husky
```

### Q3：格式化后代码出错？

**解决**：
- 临时跳过 hook：`git commit --no-verify`
- 移除特定规则：编辑 `.eslintrc.cjs`
- 查看错误详情：`npm run lint`

---

## 📚 完整文档

详细文档请查看：[docs/AUTO_FORMAT_SETUP.md](docs/AUTO_FORMAT_SETUP.md)

---

## ✅ 配置清单

- [x] ESLint 配置
- [x] EditorConfig 配置
- [x] VSCode settings.json
- [x] Husky Git hooks
- [x] lint-staged 配置
- [x] package.json 脚本
- [x] 使用文档

**配置状态**：✅ **完成**

**首次使用**：
```bash
cd web && npm install && npm run prepare
```
