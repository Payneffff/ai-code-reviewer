# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Easy-AI-CodeReview 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab/GitHub/Gitea 事件，调用 LLM 进行智能代码审查。

**技术栈：**

- **后端**：Python 3.10+ + FastAPI
- **前端**：Vue 3 + Vite + Naive UI
- **数据库**：SQLite（开发）/ MySQL（生产）
- **LLM**：支持 DeepSeek、OpenAI、通义千问、Ollama

## 常用命令

### 后端开发

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env 设置必要配置

# 启动服务
python main.py          # 启动统一服务（端口 5001）

# 验证配置
python -m src.utils.config_checker

# 生成密钥
python scripts/generate_secrets.py
python scripts/generate_webhook_secret.py
```

### 前端开发

```bash
cd web

# 安装依赖
npm install

# 开发服务器（端口 5173，支持热重载）
npm run dev

# 构建生产版本（输出到 web/dist/）
npm run build

# 预览构建结果
npm run preview
```

### Docker 部署

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 核心架构

### 统一服务架构

项目采用单一服务架构，所有功能通过 **FastAPI** 在端口 5001 提供：

- **主入口**：[main.py](main.py) - 启动 uvicorn 服务器
- **应用配置**：[app.py](app.py) - FastAPI 应用创建、路由注册、中间件
- **路由模块**：[routes/](routes/) - 所有 API 端点

### 目录结构说明

```
src/
├── database/       # 数据库抽象层（工厂模式 + 接口）
│   ├── base.py              # BaseDatabase 抽象基类
│   ├── factory.py           # DatabaseFactory 工厂类
│   ├── sqlite_impl.py       # SQLite 实现
│   └── mysql_impl.py        # MySQL 实现
│
├── entity/         # 数据实体定义（用于类型提示和验证）
│   ├── review_entity.py     # MR/Push/File 审查实体
│   ├── project_entity.py    # 项目实体
│   ├── user_entity.py       # 用户实体
│   └── issue_entity.py      # 问题实体（Phase 1）
│
├── llm/            # LLM 客户端（工厂模式）
│   ├── factory.py           # LLM 工厂
│   └── client/              # 各 LLM 提供商实现
│       ├── base.py          # BaseClient 抽象基类
│       ├── deepseek.py
│       ├── openai.py
│       ├── qwen.py
│       └── ollama.py
│
├── service/        # 业务服务层
│   ├── review_service.py    # 审查记录 CRUD
│   ├── review_queue.py      # 审查队列管理（Phase 2）
│   ├── chat_review_service.py # 对话审查
│   ├── trend_service.py     # 趋势分析
│   └── quality_analytics_service.py # 质量分析
│
├── utils/          # 工具类
│   ├── code_reviewer.py     # 核心审查逻辑
│   ├── incremental_reviewer.py # 增量审查引擎
│   ├── issue_classifier.py  # 问题分类器
│   ├── review_cache.py      # 缓存系统
│   ├── token_util.py        # Token 估算
│   └── messaging/           # IM 推送
│       ├── notifier.py      # 推送工厂
│       ├── dingtalk.py
│       ├── wecom.py
│       ├── feishu.py
│       └── webhook.py
│
├── gitlab/         # GitLab Webhook 处理
├── github/         # GitHub Webhook 处理
├── gitea/          # Gitea Webhook 处理
├── queue/          # 异步队列 worker
└── middleware/     # FastAPI 中间件

routes/              # FastAPI 路由（API 端点）
├── webhook.py              # Webhook 接收（GitLab/GitHub/Gitea）
├── review.py               # 审查记录查询 API
├── file_review.py          # 文件审查 API
├── chat_review.py          # 对话审查 API（SSE 流式）
├── projects.py             # 项目管理 API
├── users.py                # 用户认证和管理 API
├── issues.py               # 问题管理 API（Phase 1）
├── queue.py                # 队列管理 API（Phase 2）
├── quality.py              # 质量分析 API（Phase 3）
├── daily_report.py         # 定时任务和日报
├── settings.py             # 系统设置
└── frontend.py             # 前端页面路由

web/                 # Vue 3 前端（Naive UI）
├── src/            # 源代码
├── dist/           # 构建产物（挂载到 FastAPI 静态服务）
└── package.json

config/              # 配置文件
├── .env.dist       # 环境变量模板
├── .env            # 实际配置（不提交到 git）
└── prompt_templates.yml # 审查提示词模板
```

### 关键设计模式

1. **工厂模式**：
   - [DatabaseFactory](src/database/factory.py) - 根据 `DATABASE_TYPE` 创建数据库实例
   - [LLM Factory](src/llm/factory.py) - 根据 `LLM_PROVIDER` 创建 LLM 客户端

2. **抽象层**：
   - [BaseDatabase](src/database/base.py) - 定义统一的数据库接口
   - [BaseClient](src/llm/client/base.py) - 定义统一的 LLM 接口

3. **异步队列**：
   - [review_queue](src/service/review_queue.py) - 并发控制、优先级排序
   - [worker](src/queue/worker.py) - 后台异步处理

## 审查流程

### Webhook 触发流程

```
Git 平台 (GitLab/GitHub/Gitea)
    ↓ Webhook
routes/webhook.py
    ↓ 平台识别
{gitlab,github,gitea}/webhook_handler.py
    ↓ 事件类型判断
├── MR/PR → utils/code_reviewer.py → LLM 审查 → 发布评论 + IM 推送
├── Push   → 记录日志 → 可选 LLM 审查
└── 其他   → 忽略
```

### 核心审查逻辑

[utils/code_reviewer.py](src/utils/code_reviewer.py) 包含主要审查逻辑：

- 获取代码变更
- 提取 diff 内容
- 调用 LLM API
- 解析审查结果
- 发布到 Git 平台
- IM 通知

## 数据库切换

项目支持 SQLite 和 MySQL 无缝切换：

```python
# 通过环境变量控制
DATABASE_TYPE=sqlite  # 或 mysql

# 自动使用对应实现
db = DatabaseFactory.create_database()  # 返回 BaseDatabase 实例
```

**重要**：切换数据库后需要运行相应的迁移脚本：

- SQLite：自动创建表（首次启动时）
- MySQL：运行 `scripts/create_mysql_database.py` 创建数据库

## LLM 切换

通过环境变量切换 LLM 提供商：

```bash
# 支持：deepseek, openai, qwen, ollama
LLM_PROVIDER=deepseek
```

各 LLM 客户端实现统一的 `BaseClient` 接口：

- `chat(messages)` - 对话接口
- 支持流式输出

## 后端开发注意事项

1. **功能优先级**：
   - 优先开发 **MySQL 数据库**和 **GitLab 配置**相关的功能
   - 这两项是生产环境的标配，其他 Git 平台和 SQLite 可作为次要开发目标

## 前端开发注意事项

1. **构建流程**：
   - 开发时使用 `npm run dev`（端口 5173）
   - 部署前必须运行 `npm run build` 生成 `dist/` 目录
   - FastAPI 静态服务挂载 `web/dist/`

2. **API 调用**：
   - 使用原生 `fetch` API（已移除 axios）
   - 基础路径：`/api/`
   - JWT Token 存储在 localStorage

3. **技术栈**：
   - Vue 3 + `<script setup>` 语法
   - Naive UI 组件库
   - Pinia 状态管理
   - Vue Router 路由

## 配置管理

### 必要配置

```bash
# LLM 配置（四选一）
LLM_PROVIDER=ollama

# Git 平台 Token（用于发布评论）
GITLAB_ACCESS_TOKEN=your_token

# 数据库
DATABASE_TYPE=mysql  # 或 sqlite
```

### 可选配置

```bash
# 审查风格
REVIEW_STYLE=professional  # professional|sarcastic|gentle|humorous

# 功能开关
PUSH_REVIEW_ENABLED=1
ENABLE_DAILY_REPORT=0

# 安全配置
JWT_SECRET_KEY=your_secret_key
GITHUB_WEBHOOK_SECRET=your_secret
```

完整配置说明参考 [config/.env.dist](config/.env.dist)。

## 常见任务

### 添加新的 LLM 提供商

1. 在 [src/llm/client/](src/llm/client/) 创建新文件（如 `new_provider.py`）
2. 继承 `BaseClient` 并实现 `chat()` 方法
3. 在 [src/llm/factory.py](src/llm/factory.py) 注册新提供商

### 添加新的消息推送渠道

1. 在 [src/utils/messaging/](src/utils/messaging/) 创建新文件
2. 实现推送逻辑
3. 在 [notifier.py](src/utils/messaging/notifier.py) 中注册

### 添加新的 API 路由

1. 在 [routes/](routes/) 创建新文件
2. 定义 FastAPI 路由
3. 在 [app.py](app.py#L180) 中注册路由

## 调试技巧

### 查看日志

```bash
# 日志文件位置
tail -f logs/code_review.log

# 调整日志级别（config/.env）
LOG_LEVEL=DEBUG
```

### 验证配置

```bash
python -m src.utils.config_checker
```

### 测试 Webhook

```bash
# 使用测试端点
curl -X POST http://localhost:5001/webhook/test
```

### API 文档

启动服务后访问：

- Swagger UI: http://localhost:5001/docs
- ReDoc: http://localhost:5001/redoc

## 安全注意事项

1. **敏感信息**：所有密钥和 Token 配置在 `config/.env`，已加入 `.gitignore`
2. **JWT 密钥**：生产环境必须配置强随机密钥
3. **Webhook 验证**：建议配置 Webhook Secret 防止伪造请求
4. **IP 白名单**：可通过 `WEBHOOK_IP_WHITELIST` 限制访问
