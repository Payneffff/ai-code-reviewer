# 🚀 前端自动格式化 - 快速开始

## ⚡ 3 步完成设置

### 1️⃣ 安装依赖
```bash
cd web
npm install
```

### 2️⃣ 初始化 Git Hooks
```bash
npm run prepare
```

### 3️⃣ 验证配置
```bash
# 测试 ESLint
npm run lint

# 测试格式化
echo "const test='value';" > test.js
# 在 VSCode 打开并保存 test.js
# ✅ 应自动格式化为：const test = 'value'
rm test.js
```

## ✅ 完成！

现在每次保存文件时，ESLint 会自动格式化代码：
- ✅ 移除分号
- ✅ 统一单引号
- ✅ 修复缩进
- ✅ 移除尾随逗号

Git 提交时也会自动检查和格式化代码！

---

## 📚 详细文档

- **快速指南**：[README_AUTOFORMAT.md](README_AUTOFORMAT.md)
- **完整配置**：[docs/AUTO_FORMAT_SETUP.md](../docs/AUTO_FORMAT_SETUP.md)
