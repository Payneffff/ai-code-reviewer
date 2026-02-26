## 项目简介

AI Code Reviewer 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab/GitHub/Gitea 事件，调用 LLM 进行智能代码审查，并将结果发布回平台和 IM 工具。

## 核心功能

### 🚀 智能代码审查

- **多模型支持**: DeepSeek、OpenAI、通义千问、Ollama 自由切换
- **审查类型**: MR/PR 审查、Push 事件审查、文件审查、对话审查
- **多种风格**: 专业型、毒舌型、绅士型、幽默型四款审查风格
- **语言识别**: 自动检测代码语言并选择对应的审查提示词

### 🎯 审查队列系统

- **智能队列管理**: 支持多用户并发审查，自动排队处理
- **任务取消**: 可随时取消排队中的审查任务
- **进度统计**: 实时显示队列位置、预计等待时间
- **会话恢复**: 对话审查支持会话恢复和历史查询
- **SSE 流式输出**: 支持自动重连，稳定可靠的流式响应

### 📊 可视化 Dashboard

- **Vue 3 + Naive UI**: 现代化的前端界面
- **数据统计**: 项目概览、成员贡献分析、趋势图表
- **分页查询**: 高效的大数据量查询体验
- **JWT 认证**: 安全的用户认证机制

### 🎯 智能问题分类（问题分类系统）

- **三层分类策略**: JSON 解析 → 关键词匹配 → LLM 分类
- **五级严重程度**: Critical、High、Medium、Low、Info
- **五种问题类型**: 安全、Bug、性能、代码异味、最佳实践
- **置信度评分**: 0-1 分评估问题可靠性
- **误报学习**: 支持标记和过滤误报

### ⚡ 智能审查策略与自定义规则（智能策略系统）

- **自定义审查规则**:
  - 文件模式匹配 (*.py, *.js, *.go 等)
  - 关键词触发检测 (password, token, secret 等)
  - 项目级规则 + 全局规则
  - 优先级自动排序
  - Jinja2 模板渲染自定义提示词

- **智能审查策略引擎**:
  - 自动检测 MR 类型: hotfix/feature/refactor/test/docs
  - 根据分支名称和提交信息智能匹配
  - 审查深度: quick/standard/thorough
  - 严格程度: 1-10 可配置
  - 重点关注领域自动调整 (安全/性能/可维护性等)

- **审查反馈闭环**:
  - 反馈提交接口 (accepted/rejected/false_positive)
  - 准确率统计与追踪
  - 误报分析与过滤
  - 持续优化建议

- **Webhook 智能集成**:
  - 自动应用匹配的审查策略
  - 规则自动匹配与渲染
  - 完整的端到端工作流

### 📈 数据洞察与质量分析（质量分析系统）

- **质量评分**: 0-100 分算法，基于严重程度加权
- **趋势预测**: 线性回归预测未来 7 天趋势
- **团队效能排行**: 多维度对比（提交次数、平均分、代码量、修复率）
- **质量预警**: 自动检测质量下降、覆盖率不足、误报率过高

### 🔔 多平台集成

- **代码托管平台**: GitLab、GitHub、Gitea 全支持
- **消息推送**: 钉钉、企业微信、飞书、自定义 Webhook
- **日报功能**: 自动生成每日代码开发日报

### 💾 双数据库支持

- **SQLite**: 开发环境默认，开箱即用
- **MySQL**: 生产环境推荐，性能更强
- **抽象层设计**: 统一的数据库接口，无缝切换

## 原理

在开发者向 **GitLab / GitHub / Gitea** 提交代码（包括 Merge Request/Pull Request 创建或 Push 操作）时，代码托管平台会根据预设的 Webhook 配置触发回调请求，调用本系统提供的接口。系统接收到事件后，将解析提交内容，并通过集成的第三方大语言模型对代码变更进行静态审查。

审查内容包括但不限于：代码规范检查、潜在错误识别、安全风险分析及可维护性建议。完成审查后，系统会将结果以评论的形式自动回写至对应的 Merge Request/Pull Request 或 Commit 页面（Gitea 还支持创建 Issue 来存储审查结果），确保审查反馈能够实时集成至开发工作流中，从而提升代码质量与团队协作效率。

**流程图**

```mermaid
flowchart TD
    A["🎯 GitLab/GitHub/Gitea"] --> B["🌐 Webhook API Call"]
    B --> C{"📂 平台识别<br/>Platform = ?"}
    C --> C1{"📂 事件类型<br/>Event = ?"}

    %% Merge Request 流程
    C -- "merge request" --> D["📌 处理合并请求<br/>handle_merge_request"]
    D --> E{"⚙️ 操作类型？<br/>action = open / update?"}
    E -- "是" --> F["🧾 获取代码变更<br/>obtain code changes"]
    F --> G["🤖 大模型 Review<br/>LLM review"]
    G --> H1["📤 发送代码审核 IM<br/>Send CR IM message"]

    %% Push 流程
    C -- "push" --> I["📌 处理 Push 请求<br/>handle_push_request"]
    I --> J["📝 记录日志<br/>log push"]
    J --> K{"🛠️ 启用 Push Review？<br/>push review enabled?"}
    K -- "否" --> L["📤 发送 IM 通知<br/>Send IM notice"]
    K -- "是" --> M["🤖 大模型 Review<br/>LLM review"]
    M --> H2["📤 发送代码审核 IM<br/>Send CR IM message"]

    %% 定时任务流程
    Z["⏰ 定时任务触发<br/>Scheduled Timer"] --> P["📂 读取日志<br/>Read logs"]
    P --> Q["🧠 大模型总结<br/>LLM summary"]
    Q --> H3["📤 发送 IM 日报<br/>Send IM report"]

    %% 虚线提示：日志来源
    J -.-> P

    %% 样式统一应用，避免遗漏
    style A fill:#2E86C1,stroke:#1B4F72,stroke-width:3px,color:#FFFFFF,font-weight:bold,font-size:18px
    style B fill:#117A65,stroke:#0B5345,stroke-width:3px,color:#FFFFFF,font-weight:bold,font-size:16px
    style C fill:#D68910,stroke:#9A6400,stroke-width:3px,color:#FFFFFF,font-weight:bold,font-size:16px

    style D fill:#85C1E9,stroke:#2874A6,stroke-width:2px,color:#1B2631,font-weight:bold,font-size:14px
    style E fill:#85C1E9,stroke:#2874A6,stroke-width:2px,color:#1B2631,font-weight:bold,font-size:14px
    style F fill:#85C1E9,stroke:#2874A6,stroke-width:2px,color:#1B2631,font-weight:bold,font-size:14px
    style G fill:#85C1E9,stroke:#2874A6,stroke-width:2px,color:#1B2631,font-weight:bold,font-size:14px

    style I fill:#F7DC6F,stroke:#B7950B,stroke-width:2px,color:#5D4037,font-weight:bold,font-size:14px
    style J fill:#F7DC6F,stroke:#B7950B,stroke-width:2px,color:#5D4037,font-weight:bold,font-size:14px
    style K fill:#F7DC6F,stroke:#B7950B,stroke-width:2px,color:#5D4037,font-weight:bold,font-size:14px
    style M fill:#F7DC6F,stroke:#B7950B,stroke-width:2px,color:#5D4037,font-weight:bold,font-size:14px

    style P fill:#AED6F1,stroke:#2980B9,stroke-width:2px,color:#1B2631,font-weight:bold,font-size:14px
    style Q fill:#AED6F1,stroke:#2980B9,stroke-width:2px,color:#1B2631,font-weight:bold,font-size:14px

    style H1 fill:#27AE60,stroke:#145A32,stroke-width:3px,color:#ECF0F1,font-weight:bold,font-size:15px
    style H2 fill:#27AE60,stroke:#145A32,stroke-width:3px,color:#ECF0F1,font-weight:bold,font-size:15px
    style H3 fill:#27AE60,stroke:#145A32,stroke-width:3px,color:#ECF0F1,font-weight:bold,font-size:15px

    style L fill:#E74C3C,stroke:#922B21,stroke-width:3px,color:#FFFFFF,font-weight:bold,font-size:14px

    style Z fill:#BB8FCE,stroke:#6C3483,stroke-width:3px,color:#FFFFFF,font-weight:bold,font-size:16px

```

## 快速开始

### Docker 部署（推荐）

```bash
# 克隆项目
git clone https://github.com/Payneffff/ai-code-reviewer.git
cd ai-code-reviewer

# 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env，配置 LLM API 等必要参数

# 启动服务
docker-compose up -d

# 访问 Dashboard
open http://localhost:5001
```

### 环境要求

**必需：**

- **Python**: >=3.10 (推荐 3.11 或 3.13)
- **Node.js**: >=18.0.0 (推荐 20.18.0)
- **Git**: >=2.0

**数据库：**

- **SQLite**: 开发环境默认，无需安装
- **MySQL**: >=5.7 (生产环境推荐)

### 本地部署

```bash
# 克隆项目
git clone https://github.com/Payneffff/ai-code-reviewer.git
cd ai-code-reviewer

# 安装 uv 包管理器（如果还没有）
# Windows: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# Linux/macOS: curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步依赖（推荐使用 uv）
uv sync

# 配置环境变量
cp config/.env.dist config/.env

# 启动服务
uv run python main.py

# 访问 http://localhost:5001
```

### 前端开发

```bash
cd web
npm install
npm run dev     # 开发服务器（端口 5173）
npm run build   # 构建生产版本
```

## 配置 Webhook

### GitLab 配置

**URL**: `http://your-server-ip:5001/review/webhook`

**Trigger Events**:

- Push Events
- Merge Request Events

**Secret Token**: 可选，用于签名验证

### GitHub 配置

**URL**: `http://your-server-ip:5001/review/webhook`

**Content type**: `application/json`

**Events**:

- Pushes
- Pull requests

### Gitea 配置

**URL**: `http://your-server-ip:5001/review/webhook`

**Content Type**: `application/json`

**Events**:

- Push
- Pull Request

## 项目架构

### 目录结构

```
src/
├── database/        # 数据库抽象层（SQLite/MySQL）
│   ├── base.py              # BaseDatabase 抽象基类
│   ├── factory.py           # DatabaseFactory 工厂类
│   └── unified_impl.py      # 统一数据库实现（使用 databases 库）
│
├── entity/          # 数据实体定义
│   ├── project_entity.py    # 项目实体
│   ├── review_entity.py     # 审查记录实体
│   ├── user_entity.py       # 用户实体
│   └── issue_entity.py      # 问题实体（问题分类系统）
│
├── service/         # 业务服务层
│   ├── review_service.py    # 审查记录 CRUD
│   ├── rule_service.py      # 自定义规则服务（智能策略系统）
│   ├── strategy_engine.py   # 智能策略引擎（智能策略系统）
│   ├── chat_review_service.py # 对话审查
│   ├── trend_service.py     # 趋势分析
│   └── quality_analytics_service.py # 质量分析
│
├── llm/             # LLM 客户端工厂
│   ├── factory.py           # LLM 工厂
│   └── client/              # 各 LLM 提供商实现
│
├── utils/           # 工具类
│   ├── code_reviewer.py     # 核心审查逻辑
│   ├── incremental_reviewer.py # 增量审查引擎
│   ├── issue_classifier.py  # 问题分类器
│   └── messaging/           # IM 推送
│
├── gitlab/          # GitLab Webhook 处理
├── github/          # GitHub Webhook 处理
├── gitea/           # Gitea Webhook 处理
└── queue/           # 异步队列 worker

routes/              # FastAPI 路由模块
├── auth.py          # JWT 认证
├── review.py        # 审查记录 API
├── projects.py      # 项目管理 API
├── file_review.py   # 文件审查 API
├── chat_review.py   # 对话审查 API
├── webhook.py       # Webhook 接收
├── feedback.py      # 审查反馈 API（智能策略系统）
├── batch.py         # 批量操作 API（问题分类系统）
├── daily_report.py  # 日报和定时任务
└── frontend.py      # 前端页面路由

web/                 # Vue 3 前端
├── src/             # 源代码
│   ├── views/       # 页面组件
│   │   ├── ReviewLogs.vue          # 审查日志（问题分类系统增强）
│   │   └── ReviewQualityStats.vue  # 质量统计（问题分类系统）
│   └── ...
├── dist/            # 构建产物
└── package.json     # 前端依赖
```

### 数据库支持

- **SQLite**: 开发环境默认
- **MySQL**: 生产环境推荐

通过 `DATABASE_TYPE` 环境变量选择。

## 前端 Dashboard

### 技术栈

- **框架**: Vue 3
- **构建工具**: Vite 7.x
- **UI 组件**: Naive UI
- **状态管理**: Pinia
- **路由**: Vue Router

### 主要功能

- 📊 审查日志展示（支持 MR/Push/File 三种类型）
- 📈 统计图表可视化
- 🔍 多维度筛选
- 📄 分页查询
- 🔐 JWT 认证保护

## 核心配置

### 必要配置

```bash
# LLM 提供商（四选一）
LLM_PROVIDER=deepseek|openai|qwen|ollama

# DeepSeek 配置（示例）
DEEPSEEK_API_KEY=your_api_key
DEEPSEEK_API_BASE=https://api.deepseek.com

# 数据库类型（默认 sqlite）
DATABASE_TYPE=sqlite|mysql
```

### 可选配置

```bash
# Git 平台 Token（用于发布评论）
GITLAB_ACCESS_TOKEN=your_token
GITHUB_ACCESS_TOKEN=your_token
GITEA_ACCESS_TOKEN=your_token

# 审查风格：professional|sarcastic|gentle|humorous
REVIEW_STYLE=professional

# 队列配置
QUEUE_MAX_CONCURRENT=3
QUEUE_AVG_REVIEW_TIME=30

# 功能开关
PUSH_REVIEW_ENABLED=1
ENABLE_DAILY_REPORT=1
```

详细配置请参考 [完整配置文档](config/.env.dist)

### 智能策略系统配置

```bash
# 自定义审查规则（数据库配置，通过 API 管理）
# 无需额外环境变量，通过 Web UI 或 API 配置

# 审查策略（数据库配置）
# 无需额外环境变量，通过 Web UI 或 API 配置
```

详细配置请参考 [完整配置文档](config/.env.dist)

## 📚 文档

### 配置文件

- **[config/.env.dist](config/.env.dist)** - 环境变量配置模板
- **[config/prompt_templates.yml](config/prompt_templates.yml)** - 审查提示词模板

### 核心文档

- **[文档中心](docs/README.md)** - 完整文档索引
- **[智能策略系统功能指南](docs/guides/strategy-system.md)** - 自定义规则与智能策略引擎
- **[测试指南](docs/TEST_GUIDE.md)** - 后端测试、前端测试、Swagger API 测试

### 问题排查

1. 查看配置文件 `config/.env` 是否正确
2. 检查日志文件 `logs/code_review.log`
3. 查看 [GitHub Issues](https://github.com/Payneffff/ai-code-reviewer/issues)

## 📄 许可证

MIT License

---

**项目地址**: [AI Code Reviewer](https://github.com/Payneffff/ai-code-reviewer)
