# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AI Code Reviewer 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab 事件，调用 Ollama 进行智能代码审查。

**技术栈：**

- **后端**：Python 3.11+ + FastAPI
- **前端**：Vue 3 + Vite 7.x + Naive UI
- **数据库**：MySQL
- **LLM**：Ollama

## 常用命令

### 后端开发

```bash
# 安装依赖（使用 uv）
uv sync

# 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env 设置必要配置

# 启动服务
uv run python main.py          # 启动统一服务（端口 5001）

# 验证配置
uv run python scripts/setup/check_env.py

# 代码格式化和检查
uv run ruff format src/ routes/
uv run ruff check src/ routes/

# 生成密钥
uv run python scripts/setup/generate_secrets.py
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

# 代码检查和格式化
npm run lint          # ESLint 检查
npm run lint:fix      # ESLint 自动修复
npm run format        # Prettier 格式化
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

### 测试

```bash
# 运行所有测试
uv run pytest

# 运行特定测试文件
uv run pytest tests/test_error_handler.py

# 生成覆盖率报告
uv run pytest --cov=src --cov-report=html
```

## 核心架构

### 统一服务架构

项目采用单一服务架构，所有功能通过 **FastAPI** 在端口 5001 提供：

- **主入口**：[main.py](main.py) - 启动 uvicorn 服务器
- **应用配置**：[app.py](app.py) - FastAPI 应用创建、路由注册、中间件
- **路由模块**：[routes/](routes/) - 所有 API 端点

### 关键设计模式

1. **单例模式**（数据库连接）：
   - [DatabaseFactory](src/database/factory.py) - 创建 MySQL 数据库实例（单例）
   - **重要方法**：
     - `DatabaseFactory.get_instance()` - 获取数据库实例
     - `DatabaseFactory.connect()` - 启动时初始化连接
     - `DatabaseFactory.disconnect()` - 关闭时释放连接

2. **Pydantic 数据模型**：
   - 在 [unified_impl.py](src/database/unified_impl.py) 中定义
   - 用于类型提示和数据验证
   - 包括：`ProjectData`, `UserData`, `MergeRequestReviewData`, `PushReviewData` 等
   - 以及：`IssueEntity`, `ProjectEntity`, `ReportConfig` 等

3. **统一异步数据库实现**：
   - [unified_impl.py](src/database/unified_impl.py) - 使用 `databases` 库
   - 支持 MySQL (`mysql+aiomysql://`)
   - **关键注意事项**：
     - `LIMIT`/`OFFSET` 参数需直接嵌入 SQL（`databases` 库限制）
     - MySQL 不支持 `CREATE INDEX IF NOT EXISTS`，需手动检测

### LLM 客户端

- [OllamaClient](src/llm/client/ollama.py) - Ollama 客户端实现
- 使用 `get_llm_client()` 函数获取客户端实例
- 无需工厂模式或抽象层（遵循 YAGNI 原则）

### 目录结构说明

```
src/
├── database/           # 数据库层
│   ├── factory.py              # DatabaseFactory 工厂类（单例）
│   └── unified_impl.py         # 统一数据库实现 + Pydantic 数据模型
│
├── llm/                # LLM 客户端
│   └── client/
│       └── ollama.py           # Ollama 实现
│
├── service/            # 业务服务层
│   ├── review_service.py       # 审查记录 CRUD
│   ├── project_service.py      # 项目管理
│   ├── user_service.py         # 用户管理
│   ├── chat_review_service.py  # 对话审查
│   ├── trend_service.py        # 趋势分析
│   └── quality_analytics_service.py  # 质量分析
│
├── utils/              # 工具类
│   ├── code_reviewer.py        # 核心审查逻辑
│   ├── issue_classifier.py     # 问题分类器
│   ├── token_util.py           # Token 估算
│   └── messaging/              # IM 推送
│       ├── notifier.py         # 推送通知
│       └── dingtalk.py         # 钉钉实现
│
├── gitlab/             # GitLab Webhook 处理
├── queue/              # 异步队列 worker
└── middleware/         # FastAPI 中间件

routes/                 # FastAPI 路由
├── webhook.py          # Webhook 接收
├── review.py           # 审查记录 API
├── projects.py         # 项目管理 API
├── users.py            # 用户认证 API
├── chat_review.py      # 对话审查 API
├── quality.py          # 质量分析 API
└── settings.py         # 系统设置

web/                    # Vue 3 前端
├── src/
├── dist/
└── package.json

config/                 # 配置文件
├── .env.dist
├── .env
└── prompt_templates.yml
```

## 审查流程

### Webhook 触发流程

```
GitLab
    ↓ Webhook
routes/webhook.py
    ↓
gitlab/webhook_handler.py
    ↓
├── MR → utils/code_reviewer.py → LLM 审查 → 发布评论 + 钉钉推送
├── Push → 记录日志 → 可选 LLM 审查
└── 其他 → 忽略
```

## 数据库配置

项目使用 MySQL 数据库：

```bash
# 环境变量配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=your_username
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=ai_code_review
```

**重要**：首次运行需要确保 MySQL 数据库已创建，运行 `scripts/setup/create_mysql_database.py` 创建数据库。

### 数据库注意事项

1. **分页参数处理**：`LIMIT` 和 `OFFSET` 参数需要直接嵌入 SQL
   ```python
   sql = f"SELECT * FROM reviews LIMIT {limit} OFFSET {offset}"
   ```

2. **单例模式使用**：
   ```python
   # 启动时
   await DatabaseFactory.connect()
   db = DatabaseFactory.get_instance()
   await db.init_db()

   # 关闭时
   await DatabaseFactory.disconnect()
   ```

## LLM 配置

```bash
LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_API_MODEL=glm-4.7-flash:latest
```

**使用方式**：

```python
from src.llm.client import get_llm_client

# 获取 LLM 客户端
client = get_llm_client()

# 调用 LLM
response = client.completions(messages=[...])
```

## 功能系统

- **问题分类系统**：三层分类策略，五级严重程度，五种问题类型
- **智能策略系统**：自定义审查规则，智能策略引擎，审查反馈闭环
- **质量分析系统**：质量评分，趋势预测，团队效能排行

## 开发注意事项

### YAGNI 原则（重要！）

- ❌ 不要过度抽象（当只有1-2个实现时，不需要抽象基类）
- ❌ 不要为了"灵活性"而增加复杂度
- ✅ 只实现当前需要的功能
- ✅ 保持简单

### 数据库操作

- 始终使用 `DatabaseFactory.get_instance()` 获取数据库实例
- 不要直接实例化数据库类

### 异常处理

- 使用自定义异常类（`src/utils/exceptions.py`）
- 统一通过 `handle_exception` 处理异常
- 不得使用裸 `except`

## 配置管理

### 必要配置

```bash
# LLM
LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_API_MODEL=glm-4.7-flash:latest

# GitLab
GITLAB_ACCESS_TOKEN=your_token

# MySQL
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=your_username
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=ai_code_review
```

### 可选配置

```bash
REVIEW_STYLE=professional
PUSH_REVIEW_ENABLED=1
JWT_SECRET_KEY=your_secret_key
GITLAB_WEBHOOK_SECRET=your_secret
```

## 调试技巧

```bash
# 查看日志
tail -f logs/code_review.log

# 验证配置
python -m src.utils.config_checker

# 测试 Webhook
curl -X POST http://localhost:5001/webhook/test

# API 文档
# Swagger UI: http://localhost:5001/docs
# ReDoc: http://localhost:5001/redoc
```

## 安全注意事项

- 密钥配置在 `config/.env`（已加入 `.gitignore`）
- 使用 `chmod 600 config/.env` 限制文件权限
- 数据库查询使用参数化绑定防止 SQL 注入
- 日志中禁止记录敏感信息

**密钥生成**：`uv run python scripts/setup/generate_secrets.py`
