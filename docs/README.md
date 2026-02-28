# 📚 AI Code Reviewer 文档中心

> 根据你的角色和需求，快速找到需要的文档

---

## 🎯 快速导航

### 我是新手用户

如果你是**第一次使用**这个项目：

1. 📖 先阅读 [项目主 README](../README.md)
   - 了解项目是什么
   - 按步骤完成部署
   - 配置 GitLab Webhook
   - 开始第一次代码审查

2. 🔧 遇到问题？查看 [常见问题 FAQ](../README.md#常见问题faq)
   - 部署失败
   - AI 没有响应
   - Webhook 配置错误

---

### 我是开发者

如果你想参与开发或二次开发：

#### 必读文档

1. **[CLAUDE.md](../CLAUDE.md)** - AI 辅助开发指南（快速参考）
   - 项目架构
   - 核心设计模式
   - 开发注意事项
   - 调试技巧

2. **[后端时间处理规范](standards/backend-time-standard.md)** - 时间戳存储规范
   - 数据库存储格式（UTC Unix 时间戳）
   - API 响应格式
   - 前后端时间处理

3. **[安全配置指南](standards/security-guide.md)** - 密钥管理
   - 密钥生成
   - 文件权限设置
   - 部署前检查清单

#### 测试相关

4. **[测试指南](TEST_GUIDE.md)** - 如何运行测试
   - 后端测试命令
   - 前端测试命令
   - 测试最佳实践

---

### 我是运维人员

如果你负责部署和维护：

#### 部署相关

1. **[项目主 README - 快速开始](../README.md#快速开始新手必读)**
   - Docker 部署（推荐）
   - 本地开发部署
   - 环境要求检查

2. **[安全配置指南](standards/security-guide.md)** - 生产环境安全
   - 密钥轮换周期
   - Webhook 签名验证
   - 安全检查清单

#### 故障排查

3. **[故障排除指南](troubleshooting.md)** ⭐ 新增
   - GitLab API 问题诊断
   - 对话审查工具问题
   - 数据库配置问题
   - LLM 连接问题

4. **[项目主 README - 常见问题](../README.md#常见问题faq)**
   - MySQL 连接失败
   - Ollama 启动问题
   - 服务启动失败

---

### 我想了解功能特性

#### 核心功能

1. **[智能策略系统](guides/strategy-system.md)** - 高级功能使用指南
   - 自定义审查规则（让 AI 检查特定问题）
   - 智能审查策略（根据 MR 类型自动调整）
   - 误报规则管理（标记误报，避免重复报告）
   - 提示词工程优化（项目上下文注入）
   - 审查反馈闭环（追踪准确率）

---

## 📂 文档分类索引

### 按角色分类

| 角色 | 推荐文档 | 说明 |
|------|----------|------|
| 👤 新手用户 | [主 README](../README.md) | 部署和使用教程 |
| 👨‍💻 开发者 | [CLAUDE.md](../CLAUDE.md) + [测试指南](TEST_GUIDE.md) | 开发参考 |
| 🔧 运维人员 | [主 README](../README.md) + [安全指南](standards/security-guide.md) | 部署与维护 |
| 🎨 产品经理 | [智能策略系统](guides/strategy-system.md) | 功能特性说明 |

### 按主题分类

#### 部署与配置

| 文档 | 说明 | 优先级 |
|------|------|--------|
| [主 README - 快速开始](../README.md#快速开始) | 部署教程 | ⭐⭐⭐ |
| [主 README - 核心配置](../README.md#核心配置) | 环境变量配置 | ⭐⭐⭐ |
| [安全配置指南](standards/security-guide.md) | 密钥管理 | ⭐⭐ |

#### 开发指南

| 文档 | 说明 | 优先级 |
|------|------|--------|
| [CLAUDE.md](../CLAUDE.md) | 快速参考指南 | ⭐⭐⭐ |
| [后端时间处理规范](standards/backend-time-standard.md) | 时间戳规范 | ⭐⭐ |
| [测试指南](TEST_GUIDE.md) | 测试命令和最佳实践 | ⭐⭐ |

#### 功能特性

| 文档 | 说明 | 优先级 |
|------|------|--------|
| [智能策略系统](guides/strategy-system.md) | 高级功能使用 | ⭐⭐⭐ |

---

## 🔄 文档更新记录

| 文档 | 最后更新 | 主要内容 |
|------|----------|----------|
| 主 README | 2026-02-27 | 新手友好部署教程 |
| CLAUDE.md | 2026-02-27 | 精简到 180 行 |
| 智能策略系统 | 2026-02-26 | 误报管理 + 提示词优化 |
| 测试指南 | 2026-02-26 | pytest + vitest |

---

## 🤝 贡献文档

如果你发现文档有错误或需要补充：

1. Fork 项目
2. 修改文档
3. 提交 Pull Request

**文档编写建议**：
- 简洁明了，避免过多技术术语
- 提供代码示例和命令输出
- 添加必要的截图（如适用）
- 保持更新日期同步

---

## 📞 获取帮助

- 📖 [完整文档](../README.md)
- 🐛 [问题反馈](https://github.com/Payneffff/ai-code-reviewer/issues)
- 💬 [讨论区](https://github.com/Payneffff/ai-code-reviewer/discussions)

---

**技术栈参考**：

| 类别 | 技术 | 版本 |
|------|------|------|
| 后端 | Python | 3.11+ |
| 后端框架 | FastAPI | 最新 |
| 前端 | Vue | 3.x |
| 构建工具 | Vite | 7.x |
| UI 组件 | Naive UI | 最新 |
| 数据库 | MySQL | 5.7+ |
| LLM | Ollama/vLLM/OpenAI | 兼容 OpenAI API |
| 消息推送 | 钉钉 | - |
| Git 平台 | GitLab | - |
