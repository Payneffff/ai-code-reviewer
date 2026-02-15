# AI Code Reviewer 文档中心

欢迎查阅 AI Code Reviewer 项目的完整文档。

---

## 📖 快速导航

### 🚀 项目概览

- **[项目主 README](../README.md)** - 项目介绍、功能特性、快速开始
- **[Claude Code 开发指南](../CLAUDE.md)** - AI 辅助开发指导

### 📦 开发工具

- **[UV 包管理器指南](UV_GUIDE.md)** - uv 安装、依赖管理、常用命令

### 📋 开发规范

- **[开发规范目录](standards/README.md)** - 时间处理、安全配置等规范
  - [时间处理规范](standards/backend-time-standard.md) - UTC 时间戳、前后端格式化
  - [安全配置指南](standards/security-guide.md) - 密钥管理、XSS/SQL 注入防护

### 🚀 功能指南

- **[Phase 2 功能指南](guides/phase2-features.md)** - 智能策略与自定义规则系统
  - 自定义审查规则（文件模式、关键词触发）
  - 智能审查策略引擎（MR 类型检测）
  - 审查反馈闭环（准确率统计）
- **[性能优化指南](guides/performance-guide.md)** - 异步架构、数据库连接池、性能优化

### 🧪 测试文档

- **[单元测试总结](../tests/TEST_SUMMARY.md)** - 测试覆盖率、测试用例、测试计划
- **[测试指南](TEST_GUIDE.md)** - 后端测试、前端测试、Swagger API 测试、持续集成

### 🔧 代码质量

- **[Ruff 代码检查报告](../RUFF_REPORT.md)** - Ruff 检查结果、修复建议
- **[API 统一规范测试报告](../tests/reports/API_UNIFICATION_TEST_REPORT.md)** - API 响应格式统一化验证

### 📚 技术指南

- **[性能与异步优化指南](guides/performance-guide.md)** - 异步架构、数据库连接池、性能优化
- **[Swagger API 测试指南](SWAGGER_API_TEST_GUIDE.md)** - API 测试方法、认证流程

---

## 📂 文档分类

### 1. 项目文档

| 文档 | 位置 | 说明 |
|------|------|------|
| 项目主 README | [`README.md`](../README.md) | 项目介绍、功能特性、快速开始指南、配置说明、代码规范 |
| Claude 开发指南 | [`CLAUDE.md`](../CLAUDE.md) | AI 辅助开发的项目指导、常用命令、核心架构 |

### 2. 开发规范

| 文档 | 位置 | 说明 |
|------|------|------|
| 开发规范索引 | [`standards/README.md`](standards/README.md) | 所有规范的总入口 |
| 时间处理规范 | [`standards/backend-time-standard.md`](standards/backend-time-standard.md) | 统一使用 UTC Unix 时间戳存储，系统时区格式化显示 |
| 安全配置指南 | [`standards/security-guide.md`](standards/security-guide.md) | 密钥管理、XSS 防护、SQL 注入防护、认证授权、Webhook 验证 |

### 3. 功能指南

| 文档 | 位置 | 说明 |
|------|------|------|
| Phase 2 功能指南 | [`guides/phase2-features.md`](guides/phase2-features.md) | 智能策略引擎、自定义规则、审查反馈闭环 |
| 性能与异步优化 | [`guides/performance-guide.md`](guides/performance-guide.md) | 异步架构实现、数据库连接池、性能基准测试 |
| UV 包管理器 | [`UV_GUIDE.md`](UV_GUIDE.md) | uv 安装、依赖管理、常用命令、IDE 集成 |
| Swagger API 测试 | [`SWAGGER_API_TEST_GUIDE.md`](SWAGGER_API_TEST_GUIDE.md) | API 测试方法、认证流程、自动化测试 |

### 4. 测试文档

| 文档 | 位置 | 说明 |
|------|------|------|
| 单元测试总结 | [`tests/TEST_SUMMARY.md`](../tests/TEST_SUMMARY.md) | 测试覆盖率、测试用例、下一步测试计划 |
| API 统一规范测试报告 | [`tests/reports/API_UNIFICATION_TEST_REPORT.md`](../tests/reports/API_UNIFICATION_TEST_REPORT.md) | API 响应格式统一化验证、修复问题清单 |
| 测试指南 | [`TEST_GUIDE.md`](TEST_GUIDE.md) | 后端测试、前端测试、Swagger API 测试、持续集成 |

### 5. 代码质量

| 文档 | 位置 | 说明 |
|------|------|------|
| Ruff 代码检查报告 | [`../RUFF_REPORT.md`](../RUFF_REPORT.md) | Ruff 检查结果、修复建议 |

---

## 🛠️ 脚本工具索引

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

- `upgrade_dependencies.py` - Python 依赖升级（使用 uv）
- `upgrade_dependencies.sh` - Linux/macOS 依赖升级
- `upgrade_dependencies.bat` - Windows 依赖升级

---

## 💡 常见问题排查

遇到问题？按以下步骤排查：

1. **查看配置** - 确认 `config/.env` 配置正确
2. **检查日志** - 查看 `logs/code_review.log`
3. **运行验证** - 执行 `uv run python scripts/setup/check_env.py`
4. **查看文档** - 阅读相关主题的规范文档
5. **提交 Issue** - [GitHub Issues](https://github.com/spherical-up/AI-Code-Reviewer/issues)

---

## 📝 文档贡献指南

欢迎改进文档！请确保：

1. **保持简洁明了** - 使用清晰的语言和结构
2. **包含实际示例** - 提供可运行的代码示例
3. **及时更新** - 保持文档与代码同步
4. **遵循格式** - 使用 Markdown 规范语法

### 文档命名规范

- **项目文档**: `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`
- **开发规范**: `<topic>-standard.md` (如 `backend-time-standard.md`)
- **指南文档**: `<topic>-guide.md` (如 `security-guide.md`, `performance-guide.md`)
- **测试报告**: `TEST_SUMMARY.md`, `<topic>-TEST-REPORT.md`

---

## 🗂️ 推荐目录结构

```
项目根目录/
├── README.md                    # 项目主文档
├── CLAUDE.md                    # AI 开发指导
├── docs/                        # 文档目录
│   ├── README.md                # 文档索引（本文件）
│   ├── guides/                 # 功能和指南文档
│   │   ├── phase2-features.md   # Phase 2 功能指南
│   │   └── performance-guide.md # 性能优化指南
│   ├── standards/               # 开发规范
│   │   ├── README.md            # 规范索引
│   │   ├── backend-time-standard.md
│   │   └── security-guide.md
│   ├── TEST_GUIDE.md            # 测试指南
│   ├── SWAGGER_API_TEST_GUIDE.md
│   └── UV_GUIDE.md              # UV 包管理器指南
├── tests/                       # 测试目录
│   ├── TEST_SUMMARY.md          # 测试总结
│   ├── test_rule_service.py     # Phase 2 规则服务测试
│   ├── test_strategy_engine.py  # Phase 2 策略引擎测试
│   ├── test_e2e_phase2.py       # Phase 2 端到端测试
│   └── reports/                 # 测试报告
│       └── API_UNIFICATION_TEST_REPORT.md
├── scripts/                     # 工具脚本
│   ├── setup/                   # 初始化脚本
│   ├── test/                    # 测试脚本
│   ├── migration/               # 迁移脚本
│   └── maintenance/             # 维护脚本
└── web/                         # 前端
```

---

## 🔗 相关资源

- **项目地址**: [AI Code Reviewer](https://github.com/spherical-up/AI-Code-Reviewer)
- **问题反馈**: [GitHub Issues](https://github.com/spherical-up/AI-Code-Reviewer/issues)
- **API 文档**: http://localhost:5001/docs (服务启动后访问)

---

**最后更新**: 2026-02-13
**维护者**: AI Code Reviewer Team
