# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AI Code Reviewer 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab/GitHub/Gitea 事件，调用 LLM 进行智能代码审查。

**技术栈：**

- **后端**：Python 3.10+ + FastAPI
- **前端**：Vue 3 + Vite + Naive UI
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
- MySQL：运行 `scripts/setup/create_mysql_database.py` 创建数据库

## LLM 切换

通过环境变量切换 LLM 提供商：

```bash
# 支持：deepseek, openai, qwen, ollama
LLM_PROVIDER=deepseek
```

各 LLM 客户端实现统一的 `BaseClient` 接口：

- `chat(messages)` - 对话接口
- 支持流式输出

## Phase 功能演进

项目采用分阶段开发策略，各 Phase 功能说明：

- **Phase 1 - 智能问题分类**：
  - 三层分类策略：JSON 解析 → 关键词匹配 → LLM 分类
  - 五级严重程度：Critical、High、Medium、Low、Info
  - 五种问题类型：安全、Bug、性能、代码异味、最佳实践
  - 批量操作 API：`/api/batch/*`
  - 问题管理 API：`/api/issues/*`

- **Phase 2 - 智能审查策略与自定义规则**：
  - 自定义审查规则：文件模式匹配、关键词触发、项目级规则
  - 智能策略引擎：自动检测 MR 类型、调整审查深度和严格程度
  - 审查反馈闭环：accepted/rejected/false_positive 反馈
  - 队列管理 API：`/api/queue/*`
  - 反馈管理 API：`/api/feedback/*`

- **Phase 3 - 数据洞察与质量分析**：
  - 质量评分：0-100 分算法，基于严重程度加权
  - 趋势预测：线性回归预测未来 7 天趋势
  - 团队效能排行：多维度对比
  - 质量预警：自动检测质量下降、覆盖率不足、误报率过高
  - 质量分析 API：`/api/quality/*`

**路由注册规范**：

- 路由按 Phase 分组注册（见 [app.py:232-275](app.py#L232-L275)）
- 核心路由在前，扩展路由在后
- 静态文件服务作为 fallback 挂载

## 后端开发注意事项

1. **功能优先级**：
   - 优先开发 **MySQL 数据库**和 **GitLab 配置**相关的功能
   - 这两项是生产环境的标配，其他 Git 平台和 SQLite 可作为次要开发目标

## 测试

### 后端测试

```bash
# 安装测试依赖（使用 uv）
uv sync --group test

# 运行所有测试
uv run pytest

# 运行特定测试文件
uv run pytest tests/test_error_handler.py

# 生成覆盖率报告
uv run pytest --cov=src --cov-report=html

# 查看详细输出
uv run pytest -v
```

### 前端测试

```bash
cd web
npm run test        # 运行单元测试
npm run lint        # ESLint 检查
npm run lint:fix    # ESLint 自动修复
```

### Swagger API 测试

启动服务后访问 <http://localhost:5001/docs> 进行交互式 API 测试。

## 代码规范概览

### 后端规范

- **代码风格**：遵循 PEP 8，使用 4 空格缩进，行长度限制 120 字符
- **类型注解**：所有函数必须添加类型注解
- **异常处理**：使用自定义异常类，统一通过 `handle_exception` 处理
- **格式化工具**：`uv run ruff format src/ routes/`

### 前端规范

- **语法**：Vue 3 Composition API + `<script setup>`
- **命名**：组件名 PascalCase，文件名 kebab-case
- **错误处理**：组件内使用 `try-catch`，全局错误在 `App.vue` 处理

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

### 密钥管理

1. **敏感信息保护**：
   - 所有密钥和 Token 配置在 `config/.env`，已加入 `.gitignore`
   - **绝不可**将 `config/.env` 提交到版本控制
   - 文件权限应设置为 `600`（仅所有者可读写）

   ```bash
   chmod 600 config/.env
   ```

2. **密钥生成**：

   ```bash
   # 使用项目提供的脚本生成强密钥
   python scripts/setup/generate_secrets.py
   ```

3. **定期轮换**：建议每 3-6 个月更换所有密钥（JWT、数据库密码、API Token）

### XSS 防护

1. **前端输入清理**：
   - Markdown 渲染使用 DOMPurify 清理 HTML（`web/src/components/common/MarkdownRenderer.vue`）
   - 所有用户输入内容都应经过清理
   - 使用 `v-html` 时必须配合 DOMPurify

2. **最佳实践**：

   ```javascript
   // ✅ 安全：使用 DOMPurify
   import DOMPurify from 'dompurify'
   const cleanHtml = DOMPurify.sanitize(rawHtml)

   // ❌ 危险：直接渲染未清理的 HTML
   div.innerHTML = userContent
   ```

### SQL 注入防护

1. **参数化查询**：所有数据库查询都使用参数化绑定

   ```python
   # ✅ 安全：参数化查询
   cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))

   # ❌ 危险：字符串拼接
   cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
   ```

2. **输入验证**：使用 Pydantic 模型进行类型和长度验证

### 认证与授权

1. **JWT 配置**：

   ```bash
   # 生产环境必须配置强密钥
   JWT_SECRET_KEY=your-strong-random-key-here
   JWT_ALGORITHM=HS256
   JWT_EXPIRATION_HOURS=24
   ```

2. **权限控制**：
   - `admin`：管理员，拥有所有权限
   - `user`：普通用户，只能查看项目

3. **HTTPS**：生产环境必须使用 HTTPS 传输 Token

### Webhook 验证

1. **签名验证**：配置 Webhook Secret 防止伪造请求

   ```bash
   GITHUB_WEBHOOK_SECRET=your-github-secret
   GITLAB_WEBHOOK_SECRET=your-gitlab-secret
   GITEA_WEBHOOK_SECRET=your-gitea-secret
   ```

2. **IP 白名单**：可通过 `WEBHOOK_IP_WHITELIST` 限制访问

### 日志安全

1. **敏感信息过滤**：
   - 禁止在日志中记录：密码、Token、API 密钥
   - 用户数据应脱敏处理

   ```python
   # ✅ 安全：脱敏处理
   logger.info(f"User login: user_id={user_id}, username={username[:3]}***")

   # ❌ 危险：记录敏感信息
   logger.info(f"User login: token={token}")
   ```

2. **日志级别**：
   - 开发环境：`DEBUG`
   - 生产环境：`INFO`

### 安全检查清单

部署前必须确认：

- [ ] 所有密钥已更换为强密钥
- [ ] `config/.env` 文件权限为 600
- [ ] XSS 防护已启用（DOMPurify）
- [ ] 所有 Webhook 签名验证已配置
- [ ] 日志级别设置为 INFO
- [ ] HTTPS 已启用（生产环境）
- [ ] 默认密码已更改

**详细安全指南**：参考 [docs/security-guide.md](docs/security-guide.md)
