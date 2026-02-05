# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Easy-AI-CodeReview 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab/GitHub/Gitea 事件，调用 LLM 进行代码审查，并将结果发布回平台和 IM 工具。

## 开发命令

### 本地开发启动

```bash
# 启动 API 服务（端口 5001）
python api.py

# 启动 Dashboard 服务（端口 5002）
python ui_server.py

# Docker 部署
docker-compose up -d
```

### 依赖安装

```bash
pip install -r requirements.txt
```

### 配置文件

复制 `config/.env.dist` 到 `config/.env` 并配置相关参数。

## 项目架构

### 核心流程

1. **Webhook 接收** → `api.py` 的 `/review/webhook` 路由
2. **平台识别** → 根据 HTTP Header 判断 GitLab/GitHub/Gitea
3. **异步处理** → `handle_queue()` 将任务放入队列
4. **事件处理** → `src/queue/worker.py` 中的各个 `handle_*_event` 函数
5. **代码审查** → `src/utils/code_reviewer.py` 调用 LLM
6. **结果发布** → 发布评论到平台 + 发送 IM 通知
7. **数据持久化** → 事件监听器写入 SQLite 数据库

### 目录结构

```
src/
├── cmd/           # 命令行工具（已废弃）
├── entity/        # 数据实体定义（MergeRequestReviewEntity、PushReviewEntity）
├── event/         # 事件管理器（用于解耦事件发布和订阅）
├── gitlab/        # GitLab Webhook 处理器
├── github/        # GitHub Webhook 处理器
├── gitea/         # Gitea Webhook 处理器
├── llm/           # LLM 客户端工厂和具体实现
│   ├── factory.py # LLM 工厂类
│   └── client/    # 各 LLM 提供商客户端（OpenAI、DeepSeek、Qwen、Ollama）
├── queue/         # 异步队列 worker
├── service/       # 数据库服务层
└── utils/         # 工具类（代码审查、消息通知、日志等）
```

### LLM 提供商架构

**位置**: `src/llm/factory.py`

支持的 LLM 提供商通过 `LLM_PROVIDER` 环境变量配置：

- `openai`: OpenAI 客户端
- `deepseek`: DeepSeek 客户端
- `qwen`: 通义千问客户端
- `ollama`: 本地 Ollama 客户端

各客户端需配置对应的环境变量（API Key、Base URL、Model Name）。

### 审查提示词系统

**位置**: `config/prompt_templates.yml`

- **通用审查**: `code_review_prompt`
- **语言专用**: `python_review_prompt`、`javascript_review_prompt`、`vue3_review_prompt` 等
- **审查风格**: 通过 `REVIEW_STYLE` 控制（professional/sarcastic/gentle/humorous）

代码审查器会自动检测代码语言并选择对应的提示词模板。

### 数据库结构

**位置**: `src/service/review_service.py`

使用 SQLite 存储，数据库文件：`data/data.db`

表结构：

- `mr_review_log`: Merge Request 审查记录
- `push_review_log`: Push 事件审查记录

字段包括：project_name、author、branch/source_branch/target_branch、updated_at、commit_messages、score、url、review_result、additions、deletions。

### 前端架构

**位置**: `web/` 目录

- **技术栈**: 原生 HTML + TailwindCSS + JavaScript (ES6+)
- **服务端**: `ui_server.py` (Flask, 端口 5002)
- **废弃**: `ui.py` (Streamlit 实现) 已不再使用

API 端点：

- `GET /api/review/logs`: 获取审查日志
- `GET /api/review/stats`: 获取统计数据
- `GET /api/review/filter-options`: 获取筛选选项

### 消息通知

**位置**: `src/utils/messaging/`

支持多个 IM 平台：

- 钉钉 (`dingtalk.py`)
- 企业微信 (`wecom.py`)
- 飞书 (`feishu.py`)
- 自定义 Webhook (`webhook.py`)

通过 `notifier.send_notification()` 统一发送。

### Gitea 特殊处理

Gitea 支持两种审查结果存储模式：

1. **Issue 模式**（默认）：创建或使用现有 Issue 存储审查结果，由 `GITEA_USE_ISSUE_MODE=1` 控制
2. **PR/Comment 模式**：直接在 Pull Request 或 Commit 上添加评论

Issue 模式更稳定可靠，提供可审计、可追踪、可工单化管理的优势。

### 功能开关

环境变量控制：

- `PUSH_REVIEW_ENABLED`: 是否启用 Push 事件审查
- `MERGE_REVIEW_ONLY_PROTECTED_BRANCHES_ENABLED`: 是否仅审查受保护分支
- `REVIEW_MAX_TOKENS`: 发送给 LLM 的最大 Token 数
- `SUPPORTED_EXTENSIONS`: 支持审查的文件扩展名

### 定时任务

**位置**: `api.py` 中的 `setup_scheduler()`

使用 APScheduler 按照配置的 crontab 表达式（`REPORT_CRONTAB_EXPRESSION`）发送每日代码日报。

## 关键注意事项

1. **Webhook Header 识别**: Gitea 会同时发送 `X-GitHub-Event` 和 `X-Gitea-Event`，需要优先检查 `X-Gitea-Event`
2. **异步队列**: 使用 `QUEUE_DRIVER=async` 或 Redis（`rq`）进行异步处理
3. **代码过滤**: 只有 `SUPPORTED_EXTENSIONS` 中的文件类型会被审查
4. **URL Slug**: 用于队列隔离和日志标识，通过 `slugify_url()` 函数生成
5. **前端与后端**: API 服务和 UI 服务是两个独立的 Flask 应用，分别运行在 5001 和 5002 端口
6. **git操作**: 每次操作前先提交
