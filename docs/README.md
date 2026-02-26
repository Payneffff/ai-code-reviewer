# AI Code Reviewer 文档中心

项目完整文档索引。

---

## 📖 文档目录

### 核心文档
- [项目主 README](../README.md) - 项目介绍、功能特性、快速开始
- [Claude 开发指南](../CLAUDE.md) - AI 辅助开发指导

### 开发指南
- [测试指南](TEST_GUIDE.md) - 后端/前端测试、Swagger API 测试
- [UV 包管理器](UV_GUIDE.md) - uv 安装、依赖管理、常用命令

### 开发规范
- [时间处理规范](standards/backend-time-standard.md) - UTC 时间戳、前后端格式化
- [安全配置指南](standards/security-guide.md) - 密钥管理、XSS/SQL 注入防护

### 功能指南
- [Phase 2 功能](guides/phase2-features.md) - 智能策略与自定义规则
- [性能优化](guides/performance-guide.md) - 异步架构、数据库连接池

---

## 🛠️ 脚本工具

### 初始化 ([scripts/setup/](../scripts/setup/))
- `check_env.py` - 环境变量检查
- `create_mysql_database.py` - 创建 MySQL 数据库
- `generate_secrets.py` - 生成安全密钥

### 测试 ([scripts/test/](../scripts/test/))
- `test_dependencies.py` - 依赖兼容性测试
- `test_security.py` - 安全配置测试
- `full_functionality_test.py` - 全面功能测试

### 维护 ([scripts/maintenance/](../scripts/maintenance/))
- `upgrade_dependencies.py` - Python 依赖升级（使用 uv）

---

## 🔗 相关资源

- **API 文档**: http://localhost:5001/docs
- **问题反馈**: [GitHub Issues](https://github.com/spherical-up/AI-Code-Reviewer/issues)

---

**最后更新**: 2026-02-26
