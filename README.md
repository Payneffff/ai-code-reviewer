![Push图片](./docs/img/ai-code.jpg)

## 项目简介

本项目是一个基于大模型的自动化代码审查工具，帮助开发团队在代码合并或提交时，快速进行智能化的审查(Code Review)，提升代码质量和开发效率。

## 功能

- 🚀 多模型灵活切换
  - 全面兼容 **DeepSeek、OpenAI、通义千问、Ollama** 想用哪个，用哪个！轻松上手，自由切换。
- 📢 消息实时送达
  - 审查结果 **一键推送** 到 **钉钉、企业微信、飞书** 及时响应，代码问题无所遁形！
- 📅 自动生成开发日报
  - 基于 **GitHub / GitLab / Gitea Commit** 记录，自动梳理每日开发动态：
    谁在认真敲代码，谁在划水，一清二楚 😼。
- 🔗 多平台支持
  - 全面支持 **GitLab、GitHub、Gitea** 三大主流代码托管平台，一套系统，多平台通用！
- 📊 数据可视化 Dashboard
  - 集中展示所有 **Code Review 记录**，提供清晰的：
    - 项目整体统计
    - 成员贡献分析
  - 数据说话，甩锅无门！

- | 🎭 多种审查风格，任你挑！ | 风格               | 描述                                   | 示例 |
  | ------------------------- | ------------------ | -------------------------------------- | ---- |
  | 🤵**专业型**              | 严谨细致、正式专业 | _建议优化此函数的命名，以提升可读性。_ |      |
  | 😈**毒舌型**              | 毒舌吐槽、直击要害 | _你确定这是人能读的代码？_             |      |
  | 🌸**绅士型**              | 温柔委婉、如沐春风 | _或许这里可以再优化一下呢~_            |      |
  | 🤪**幽默型**              | 搞笑风趣、快乐改码 | _这段 if-else 比我相亲经历还复杂！_    |      |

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

### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone https://github.com/spherical-up/Easy-AI-CodeReview
cd Easy-AI-CodeReview

# 2. 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env 文件，配置必要参数

# 3. 启动服务
docker-compose up -d

# 4. 访问 Dashboard
# 浏览器打开 http://localhost:5001
```

### 方式二：本地 Python 部署

```bash
# 1. 克隆项目
git clone https://github.com/spherical-up/Easy-AI-CodeReview
cd Easy-AI-CodeReview

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env 文件，配置必要参数

# 4. 启动统一服务（推荐）
python main.py
# 或者直接访问浏览器
```

**服务端口**: 默认 5001（可通过 `SERVER_PORT` 环境变量配置）

**访问地址**: http://localhost:5001

**注意**: 前端使用 Vue 3 构建，位于 `web/dist/` 目录。旧的 `ui.py` (Streamlit) 和 `server.py` 已废弃，统一使用 `main.py` 启动。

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

### 统一服务架构

项目采用统一服务架构，所有功能（Dashboard、API、Webhook）通过单一端口提供：

- **主启动脚本**: `main.py`
- **应用工厂**: `app.py`
- **路由蓝图**: `routes/` 目录
- **默认端口**: 5001

### 目录结构

```
src/
├── database/        # 数据库抽象层（SQLite/MySQL）
├── entity/          # 数据实体定义
├── event/           # 事件管理器
├── gitlab/          # GitLab Webhook 处理
├── github/          # GitHub Webhook 处理
├── gitea/           # Gitea Webhook 处理
├── llm/             # LLM 客户端工厂
├── queue/           # 异步队列 worker
├── service/         # 业务服务层
├── utils/           # 工具类
└── cmd/             # 命令行工具（已废弃）

routes/              # Flask 蓝图（路由模块）
├── auth.py          # JWT 认证
├── review.py        # 审查记录 API
├── projects.py      # 项目管理 API
├── file_review.py   # 文件审查 API
├── chat_review.py   # 对话审查 API
├── webhook.py       # Webhook 接收
├── daily_report.py  # 日报和定时任务
└── frontend.py      # 前端页面路由

web/                 # Vue 3 前端
├── src/             # 源代码
├── dist/            # 构建产物
└── package.json     # 前端依赖
```

### 数据库支持

- **SQLite**: 开发环境默认
- **MySQL**: 生产环境推荐

通过 `DATABASE_TYPE` 环境变量选择。

### 队列驱动

- **async**: 多进程异步（Windows 推荐）
- **rq**: Redis Queue（Linux/Mac 推荐）

通过 `QUEUE_DRIVER` 环境变量选择。

## 前端 Dashboard

### 技术栈

- **框架**: Vue 3
- **构建工具**: Vite 7.x
- **UI 组件**: Element Plus
- **状态管理**: Pinia
- **路由**: Vue Router

### 主要功能

- 📊 审查日志展示（支持 MR/Push/File 三种类型）
- 📈 统计图表可视化
- 🔍 多维度筛选
- 📄 分页查询
- 🔐 JWT 认证保护

## 配置说明

### 核心环境变量

```bash
# 服务端口
SERVER_PORT=5001

# LLM 配置
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_api_key

# 数据库
DATABASE_TYPE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=root
MYSQL_PASSWORD=password
MYSQL_DATABASE=ai_code_review

# Git 平台
GITLAB_ACCESS_TOKEN=your_token
GITHUB_ACCESS_TOKEN=your_token
GITEA_ACCESS_TOKEN=your_token

# 审查配置
REVIEW_STYLE=professional
REVIEW_MAX_TOKENS=15000
SUPPORTED_EXTENSIONS=.java,.py,.js,.vue,.go

# 功能开关
PUSH_REVIEW_ENABLED=1
ENABLE_DAILY_REPORT=1
REPORT_CRONTAB_EXPRESSION=0 18 * * 1-5
```

详细配置说明请查看 [配置指南](docs/CONFIGURATION_GUIDE.md)。

## 📚 文档

详细的文档请查看 [docs/](docs/) 目录：

- [功能测试报告](docs/FUNCTIONALITY_TEST_REPORT.md)
- [优化功能总结](docs/OPTIMIZATION_SUMMARY.md)
- [配置指南](docs/CONFIGURATION_GUIDE.md)
- [文件审查指南](docs/FILE_REVIEW_GUIDE.md)
- [常见问题](docs/faq.md)
- 更多...

## License

MIT License
