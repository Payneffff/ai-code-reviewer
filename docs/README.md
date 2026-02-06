# 文档中心

本目录包含 Easy-AI-CodeReview 项目的核心文档。

## 架构说明

项目使用**统一服务架构**，所有功能通过单一端口（默认 5001）提供：

- 🎯 **Dashboard**: 前端管理界面（Vue 3 + Element Plus）
- 🔌 **API**: RESTful API 接口
- 🪝 **Webhook**: GitLab/GitHub/Gitea 事件接收
- ⏰ **定时任务**: 代码日报自动发送

**启动方式**: `python main.py`

---

## 📋 文档索引

### 🎯 快速开始

| 文档 | 说明 | 适用场景 |
|------|------|---------|
| [FILE_REVIEW_QUICKSTART.md](FILE_REVIEW_QUICKSTART.md) | 文件审查快速指南 | 快速了解文件审查功能 |
| [CONFIGURATION_GUIDE.md](CONFIGURATION_GUIDE.md) | 配置指南 | 环境配置和功能配置 |
| [faq.md](faq.md) | 常见问题解答 | 遇到问题时查看 |

### 📖 功能文档

| 文档 | 说明 | 状态 |
|------|------|------|
| [FILE_REVIEW_GUIDE.md](FILE_REVIEW_GUIDE.md) | 文件审查详细指南 | ✅ 完整 |

### 📚 参考文档

| 文档 | 说明 |
|------|------|
| [PLATFORM_COMPARISON.md](PLATFORM_COMPARISON.md) | GitLab/GitHub/Gitea 平台对比 |

---

## 📝 文档规范

### 命名规范

- **指南类**: `*_GUIDE.md` (如 CONFIGURATION_GUIDE.md)
- **快速入门**: `*_QUICKSTART.md` (如 FILE_REVIEW_QUICKSTART.md)

### 文档结构

```markdown
# 文档标题

## 简要说明
1-2 句话描述文档内容和目的

## 前置条件
使用本文档前需要了解的内容或准备工作

## 主要内容
详细的步骤说明或技术文档

## 示例代码
如需要，提供示例代码

## 相关文档
链接到相关文档
```

---

## 🔍 快速查找

### 我想...

**开始使用项目** → 查看 [FILE_REVIEW_QUICKSTART.md](FILE_REVIEW_QUICKSTART.md)

**配置环境** → 查看 [CONFIGURATION_GUIDE.md](CONFIGURATION_GUIDE.md)

**解决问题** → 查看 [faq.md](faq.md)

**对比不同平台** → 查看 [PLATFORM_COMPARISON.md](PLATFORM_COMPARISON.md)

---

## 📅 文档更新记录

| 日期 | 文档 | 更新内容 |
|------|------|---------|
| 2025-02-06 | 本文档 | 精简为核心文档，删除冗余实现报告 |
| 2025-02-06 | 全部文档 | 统一更新为单服务架构（端口 5001） |
| 2025-02-05 | FILE_REVIEW_*.md | 添加文件审查文档 |

---

**最后更新**: 2025-02-06
**维护者**: Easy-AI-CodeReview Team
