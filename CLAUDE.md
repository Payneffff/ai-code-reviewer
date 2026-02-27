# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AI Code Reviewer - 基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab 事件，调用 Ollama 进行智能代码审查。

**技术栈**：Python 3.11+ + FastAPI | Vue 3 + Vite 7.x + Naive UI | MySQL | Ollama

## 常用命令

```bash
# 后端
uv sync                                    # 安装依赖
cp config/.env.dist config/.env            # 配置环境变量
uv run python main.py                      # 启动服务（端口 5001）
uv run ruff format src/ routes/            # 代码格式化
uv run pytest                              # 运行测试

# 前端
cd web && npm install                       # 安装依赖
npm run dev                                # 开发服务器（端口 5173）
npm run build                              # 构建生产版本

# Docker
docker-compose up -d                        # 启动所有服务
docker-compose logs -f                      # 查看日志

# 密钥生成
uv run python scripts/setup/generate_secrets.py
```

## 核心架构

**统一服务架构**：所有功能通过 FastAPI 在端口 5001 提供
- [main.py](main.py) - uvicorn 服务器入口
- [app.py](app.py) - FastAPI 应用配置、路由注册
- [routes/](routes/) - API 端点模块

**关键设计模式**：

1. **数据库单例**：[DatabaseFactory.get_instance()](src/database/factory.py)
2. **Pydantic 模型**：在 [unified_impl.py](src/database/unified_impl.py) 定义数据模型
3. **LLM 客户端**：使用 `get_llm_client()` 获取 Ollama 客户端（无需工厂模式）

**重要**：
- `LIMIT`/`OFFSET` 参数需直接嵌入 SQL（databases 库限制）
- 始终使用 `DatabaseFactory.get_instance()` 获取数据库实例

## 目录结构

```
src/
├── database/          # 数据库层（factory.py, unified_impl.py）
├── llm/client/        # LLM 客户端（ollama.py）
├── service/           # 业务服务层
│   ├── false_positive_service.py  # 误报规则管理
│   ├── review_service.py          # 审查记录 CRUD
│   └── ...
├── utils/             # 工具类（code_reviewer.py, issue_classifier.py）
├── gitlab/            # Webhook 处理
├── queue/             # 异步队列
└── middleware/        # FastAPI 中间件

routes/                # API 路由
├── webhook.py         # Webhook 接收
├── review.py          # 审查记录 + 误报管理
├── projects.py        # 项目管理
└── ...

web/src/               # Vue 3 前端源码
config/                # 配置文件（.env, prompt_templates.yml）
```

## 配置管理

### 必要配置

```bash
# LLM
LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_API_MODEL=qwen3-coder:latest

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
```

## 审查流程

```
GitLab Webhook
    ↓
routes/webhook.py → gitlab/webhook_handler.py
    ↓
├── MR → code_reviewer.py → LLM 审查 → 发布评论 + 钉钉推送
├── Push → 记录日志 → 可选 LLM 审查
└── 其他 → 忽略
```

## 功能系统

- **问题分类系统**：三层分类、五级严重程度、五种问题类型
- **智能策略系统**：自定义规则、策略引擎、反馈闭环
- **误报规则管理**：自动生成规则、未来审查自动过滤
- **提示词工程优化**：项目上下文注入、策略注入、误报反馈总结
- **质量分析系统**：质量评分、趋势预测、团队效能排行

## 智能审查增强

### 误报规则管理

**服务**：[FalsePositiveService](src/service/false_positive_service.py)

- **规则**：文件模式 (`*.py`) + 行模式 (`空指针`)
- **流程**：用户标记 → 自动提取 → 保存规则 → 未来过滤
- **API**：`POST /api/issues/{id}/false-positive`

### 提示词上下文注入

**方法**：[CodeReviewer._build_prompt_context()](src/utils/code_reviewer.py)

- **变量**：`{language}`, `{architecture}`, `{strategy}`, `{custom_rules}`, `{false_positive_summary}`
- **模板**：[config/prompt_templates.yml](config/prompt_templates.yml)
- **自动注入**：`review_code()` 调用时自动构建

详细文档：[智能策略系统指南](docs/guides/strategy-system.md)

## 开发注意事项

### YAGNI 原则（重要！）

- ❌ 不要过度抽象（1-2 个实现时不需要基类）
- ❌ 不要为了"灵活性"增加复杂度
- ✅ 只实现当前需要的功能
- ✅ 保持简单

### 数据库操作

- 使用 `DatabaseFactory.get_instance()` 获取实例
- 不要直接实例化数据库类

### 异常处理

- 使用自定义异常类（`src/utils/exceptions.py`）
- 统一通过 `handle_exception` 处理
- 不得使用裸 `except`

## 调试技巧

```bash
tail -f logs/code_review.log              # 查看日志
python -m src.utils.config_checker        # 验证配置
curl -X POST http://localhost:5001/webhook/test  # 测试 Webhook
```

**API 文档**：http://localhost:5001/docs

## 安全注意事项

- 密钥配置在 `config/.env`（已加入 `.gitignore`）
- 使用 `chmod 600 config/.env` 限制权限
- 数据库查询使用参数化绑定防止 SQL 注入
- 日志中禁止记录敏感信息
