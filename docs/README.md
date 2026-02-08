# Easy-AI-CodeReview 文档

欢迎查阅 Easy-AI-CodeReview 项目的文档。

## 📚 文档目录

### 快速开始

- **[配置指南](CONFIGURATION_GUIDE.md)** - 环境配置、数据库设置、LLM 配置
- **[FAQ](faq.md)** - 常见问题和故障排查

### 核心功能

- **[文件审查指南](FILE_REVIEW_GUIDE.md)** - 如何使用文件审查功能
- **[用户系统指南](USER_SYSTEM_GUIDE.md)** - 用户管理和权限配置

### 数据库

- **[数据库架构](DATABASE_SCHEMA.md)** - 表结构、字段说明、关系图
- **[MySQL 迁移指南](MYSQL_MIGRATION_GUIDE.md)** - 从 SQLite 迁移到 MySQL

## 🎯 快速导航

### 我想...

**配置项目** → 查看 [配置指南](CONFIGURATION_GUIDE.md)

**使用文件审查** → 查看 [文件审查指南](FILE_REVIEW_GUIDE.md)

**解决数据库问题** → 查看 [FAQ](faq.md) 或 [数据库架构](DATABASE_SCHEMA.md)

**迁移到 MySQL** → 查看 [MySQL 迁移指南](MYSQL_MIGRATION_GUIDE.md)

## 📖 项目架构

项目使用**统一服务架构**（FastAPI），所有功能通过单一端口（默认 5001）提供：

- 🎯 **Dashboard**: 前端管理界面（Vue 3 + Naive UI）
- 🔌 **API**: RESTful API 接口
- 🪝 **Webhook**: GitLab/GitHub/Gitea 事件接收
- ⏰ **定时任务**: 代码日报自动发送

**启动方式**: `python main.py`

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

## 📝 文档贡献

欢迎改进文档！请确保：
1. 保持简洁明了
2. 包含实际示例
3. 及时更新过时内容

---

**最后更新**: 2026-02-08
**维护者**: Easy-AI-CodeReview Team
