# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AI Code Reviewer 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab/GitHub/Gitea 事件，调用 LLM 进行智能代码审查。

**技术栈：**

- **后端**：Python 3.11+ + FastAPI
- **前端**：Vue 3 + Vite 7.x + Naive UI
- **数据库**：SQLite（开发）/ MySQL（生产）
- **LLM**：支持 DeepSeek、OpenAI、通义千问、Ollama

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

# 测试
npm run test          # Vitest 单元测试
npm run test:ui       # Vitest UI 模式
npm run test:coverage # 测试覆盖率
npm run test:e2e      # Playwright E2E 测试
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

# 查看详细输出
uv run pytest -v
```

## 核心架构

### 统一服务架构

项目采用单一服务架构，所有功能通过 **FastAPI** 在端口 5001 提供：

- **主入口**：[main.py](main.py) - 启动 uvicorn 服务器
- **应用配置**：[app.py](app.py) - FastAPI 应用创建、路由注册、中间件
- **路由模块**：[routes/](routes/) - 所有 API 端点

### 关键设计模式

1. **工厂模式**：
   - [DatabaseFactory](src/database/factory.py) - 根据 `DATABASE_TYPE` 创建数据库实例
   - [LLM Factory](src/llm/factory.py) - 根据 `LLM_PROVIDER` 创建 LLM 客户端

2. **单例模式**（重要！最近重构）：
   - **数据库连接**：`DatabaseFactory` 使用单例模式，确保连接复用
   - **重要方法**：
     - `DatabaseFactory.get_instance()` - 获取数据库实例
     - `DatabaseFactory.connect()` - 启动时初始化连接
     - `DatabaseFactory.disconnect()` - 关闭时释放连接

3. **抽象层**：
   - [BaseDatabase](src/database/base.py) - 定义统一的数据库接口
   - [BaseClient](src/llm/client/base.py) - 定义统一的 LLM 接口

4. **统一异步数据库实现**：
   - [unified_impl.py](src/database/unified_impl.py) - 使用 `databases` 库的统一实现
   - 支持 MySQL (`mysql+aiomysql://`) 和 SQLite (`sqlite+aiosqlite://`)
   - **关键注意事项**：
     - `LIMIT`/`OFFSET` 参数需直接嵌入 SQL（`databases` 库限制）
     - MySQL 不支持 `CREATE INDEX IF NOT EXISTS`，需手动检测

### 目录结构说明

```
src/
├── database/       # 数据库抽象层（工厂模式 + 单例模式）
│   ├── base.py              # BaseDatabase 抽象基类
│   ├── factory.py           # DatabaseFactory 工厂类（单例）
│   └── unified_impl.py      # 统一数据库实现（databases 库）
│
├── entity/         # 数据实体定义（用于类型提示和验证）
│   ├── review_entity.py     # MR/Push/File 审查实体
│   ├── project_entity.py    # 项目实体
│   ├── user_entity.py       # 用户实体
│   └── issue_entity.py      # 问题实体（问题分类系统）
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
│   ├── review_queue.py      # 审查队列管理（智能策略系统）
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
├── issues.py               # 问题管理 API（问题分类系统）
├── batch.py                # 批量操作 API（问题分类系统）
├── feedback.py             # 审查反馈 API（智能策略系统）
├── queue.py                # 队列管理 API（智能策略系统）
├── quality.py              # 质量分析 API（质量分析系统）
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
db = DatabaseFactory.get_instance()  # 返回 BaseDatabase 实例
```

**重要**：切换数据库后需要运行相应的迁移脚本：

- SQLite：自动创建表（首次启动时）
- MySQL：运行 `scripts/setup/create_mysql_database.py` 创建数据库

### 数据库注意事项

1. **分页参数处理**：由于 `databases` 库的限制，`LIMIT` 和 `OFFSET` 参数需要直接嵌入 SQL 而非使用命名参数绑定
   ```python
   # ✅ 正确：直接嵌入 SQL
   sql = f"SELECT * FROM reviews LIMIT {limit} OFFSET {offset}"

   # ❌ 错误：使用命名参数（不工作）
   sql = "SELECT * FROM reviews LIMIT :limit OFFSET :offset"
   ```

2. **索引创建**：MySQL 不支持 `CREATE INDEX IF NOT EXISTS` 语法，系统会自动检测索引是否存在后再创建

3. **单例模式使用**：
   ```python
   # 启动时（在 app.py lifespan 中）
   await DatabaseFactory.connect()
   db = DatabaseFactory.get_instance()
   await db.init_db()

   # 使用数据库
   async with db.get_connection() as conn:
       result = await conn.fetch_all(query)

   # 关闭时
   await DatabaseFactory.disconnect()
   ```

## LLM 切换

通过环境变量切换 LLM 提供商：

```bash
# 支持：deepseek, openai, qwen, ollama
LLM_PROVIDER=deepseek
```

各 LLM 客户端实现统一的 `BaseClient` 接口：

- `chat(messages)` - 对话接口
- 支持流式输出

## 功能系统概述

项目包含三大核心功能系统：

- **问题分类系统 - 智能问题分类**：
  - 三层分类策略：JSON 解析 → 关键词匹配 → LLM 分类
  - 五级严重程度：Critical、High、Medium、Low、Info
  - 五种问题类型：安全、Bug、性能、代码异味、最佳实践
  - 批量操作 API：`/api/batch/*`
  - 问题管理 API：`/api/issues/*`

- **智能策略系统 - 智能审查策略与自定义规则**：
  - 自定义审查规则：文件模式匹配、关键词触发、项目级规则
  - 智能策略引擎：自动检测 MR 类型、调整审查深度和严格程度
  - 审查反馈闭环：accepted/rejected/false_positive 反馈
  - 队列管理 API：`/api/queue/*`
  - 规则管理 API：`/api/rules/*`
  - 策略管理 API：`/api/strategies/*`
  - 反馈管理 API：`/api/feedback/*`

- **质量分析系统 - 数据洞察与质量分析**：
  - 质量评分：0-100 分算法，基于严重程度加权
  - 趋势预测：线性回归预测未来 7 天趋势
  - 团队效能排行：多维度对比
  - 质量预警：自动检测质量下降、覆盖率不足、误报率过高
  - 质量分析 API：`/api/quality/*`

**路由注册规范**：

- 路由按功能系统分组注册（见 [app.py:289-333](app.py#L289-L333)）
- 核心路由在前，扩展路由在后
- 静态文件服务作为 fallback 挂载

## 后端开发注意事项

1. **功能优先级**：
   - 优先开发 **MySQL 数据库**和 **GitLab 配置**相关的功能
   - 这两项是生产环境的标配，其他 Git 平台和 SQLite 可作为次要开发目标

2. **数据库操作**：
   - 始终使用 `DatabaseFactory.get_instance()` 获取数据库实例
   - 不要直接实例化数据库类
   - 使用异步上下文管理器处理连接

3. **异常处理**：
   - 使用自定义异常类（`src/utils/exceptions.py`）
   - 统一通过 `handle_exception` 处理异常
   - 不得使用裸 `except`

## 前端开发注意事项

1. **构建流程**：
   - 开发时使用 `npm run dev`（端口 5173）
   - 部署前必须运行 `npm run build` 生成 `dist/` 目录
   - FastAPI 静态服务挂载 `web/dist/`

2. **API 调用**：
   - 使用原生 `fetch` API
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

**核心安全原则**：

- 密钥配置在 `config/.env`（已加入 `.gitignore`），不可提交到版本控制
- 使用 `chmod 600 config/.env` 限制文件权限
- Markdown 渲染使用 DOMPurify 清理 HTML
- 数据库查询使用参数化绑定防止 SQL 注入
- 日志中禁止记录敏感信息（密码、Token、API 密钥）

**密钥生成**：`uv run python scripts/setup/generate_secrets.py`

**详细安全指南**：[docs/standards/security-guide.md](docs/standards/security-guide.md)
