# AI Code Reviewer 文档

欢迎查阅 AI Code Reviewer 项目的文档。

## 📖 快速开始

所有项目文档都集中在 **[主 README](../README.md)** 中，包括：

- 🚀 快速开始指南
- ⚙️ 环境配置说明
- 📚 核心功能介绍
- 🏗️ 项目架构说明
- 🎨 开发规范指南

## 🛠️ 脚本工具

项目包含多个实用脚本，按功能分类：

### 初始化脚本 ([scripts/setup/](../scripts/setup/))
- `check_env.py` - 环境变量检查
- `create_mysql_database.py` - 创建 MySQL 数据库
- `generate_secrets.py` - 生成安全密钥

### 测试脚本 ([scripts/test/](../scripts/test/))
- `test_dependencies.py` - 依赖兼容性测试
- `test_security.py` - 安全配置测试
- `full_functionality_test.py` - 全面功能测试

### 迁移脚本 ([scripts/migration/](../scripts/migration/))
- `migrate_sqlite_to_mysql.py` - SQLite 到 MySQL 数据迁移

### 维护脚本 ([scripts/maintenance/](../scripts/maintenance/))
- `upgrade_dependencies.py` - Python 依赖升级
- `upgrade_dependencies.sh` - Linux/macOS 依赖升级
- `upgrade_dependencies.bat` - Windows 依赖升级

## 💡 常见问题

遇到问题？按以下步骤排查：

1. **查看配置** - 确认 `config/.env` 配置正确
2. **检查日志** - 查看 `logs/code_review.log`
3. **运行验证** - 执行 `python scripts/setup/check_env.py`
4. **查看 Issues** - [GitHub Issues](https://github.com/spherical-up/AI-Code-Reviewer/issues)

## 📝 文档贡献

欢迎改进文档！请确保：
1. 保持简洁明了
2. 包含实际示例
3. 及时更新过时内容

---

**最后更新**: 2026-02-08
**维护者**: AI Code Reviewer Team
