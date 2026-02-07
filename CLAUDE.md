# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Easy-AI-CodeReview 是一个基于大模型的自动化代码审查工具，通过 Webhook 接收 GitLab/GitHub/Gitea 事件，调用 LLM 进行代码审查，并将结果发布回平台和 IM 工具。

**核心特性**:

- 🚀 多模型支持（DeepSeek、OpenAI、通义千问、Ollama）
- 📊 完整的数据可视化 Dashboard（Vue 3 + Element Plus）
- 💾 SQLite/MySQL 双数据库支持
- 🔍 智能代码审查（MR、Push、文件审查、对话审查）
- 🎯 审查队列系统（并发控制、任务取消、进度统计）
- 📈 趋势分析和统计功能
- 🔔 多平台消息推送（钉钉、企业微信、飞书）
- 🔄 SSE 自动重连机制

## 开发命令

### 本地开发启动

```bash
# 启动统一服务（端口 5001，提供 Dashboard、API 和 Webhook）
python main.py

# 前端开发（Vue 3）
cd web
npm install          # 安装依赖（仅首次）
npm run dev         # 启动开发服务器（端口 5173）
npm run build       # 构建生产版本

# Docker 部署
docker-compose up -d
```

### 依赖安装

```bash
# 后端依赖
pip install -r requirements.txt

# 前端依赖
cd web
npm install
```

### 配置文件

复制 `config/.env.dist` 到 `config/.env` 并配置相关参数。

## 项目架构

### 核心流程

1. **Webhook 接收** → `routes/webhook.py` 的 `/review/webhook` 路由
2. **平台识别** → 根据 HTTP Header 判断 GitLab/GitHub/Gitea
3. **队列管理** → `src/service/review_queue.py` 审查队列处理（文件审查、对话审查）
4. **事件处理** → `src/queue/worker.py` 中的各个 `handle_*_event` 函数（MR/Push）
5. **代码审查** → `src/utils/code_reviewer.py` 调用 LLM
6. **结果发布** → 发布评论到平台 + 发送 IM 通知
7. **数据持久化** → 写入数据库（SQLite/MySQL）

### 队列系统

**位置**: `src/service/review_queue.py`

**核心功能**:

- **并发控制**: 最多同时处理 N 个审查任务（默认 3）
- **任务排队**: 超出并发限制时自动排队
- **任务取消**: 支持取消排队中的任务
- **进度查询**: 实时查询队列位置和预计等待时间
- **统计信息**: 已完成、总数、活跃任务等统计

**使用示例**:

```python
from src.service.review_queue import ReviewQueue, ReviewTask

# 获取队列实例（单例）
queue = ReviewQueue()

# 创建任务
task = ReviewTask(
    task_id="unique-id",
    project_id=1,
    branch="main",
    file_paths=["src/main.py"],
    user_id="user123",
    created_at=time.time()
)

# 加入队列
position = queue.enqueue(task)

# 查询状态
status = queue.get_queue_status()
```

### 目录结构

```text
src/
├── cmd/            # 命令行工具（已废弃）
├── database/       # 数据库抽象层和实现
│   ├── base.py           # 数据库抽象基类
│   ├── factory.py        # 数据库工厂类
│   ├── sqlite_impl.py    # SQLite 实现
│   └── mysql_impl.py     # MySQL 实现
├── entity/         # 数据实体定义
├── event/          # 事件管理器（解耦事件发布和订阅）
├── gitlab/         # GitLab Webhook 处理器
├── github/         # GitHub Webhook 处理器
├── gitea/          # Gitea Webhook 处理器
├── llm/            # LLM 客户端工厂和实现
│   ├── factory.py        # LLM 工厂类
│   └── client/           # 各 LLM 提供商客户端
├── queue/          # 异步队列 worker
├── service/        # 业务服务层
│   ├── review_queue.py       # 审查队列管理器 ⭐
│   ├── review_service.py     # 审查服务
│   ├── chat_review_service.py # 对话审查服务
│   ├── trend_service.py      # 趋势分析服务
│   ├── project_service.py    # 项目服务
│   └── git_service.py        # Git 操作服务
├── utils/          # 工具类
│   ├── code_reviewer.py     # 代码审查核心
│   ├── messaging/           # 消息通知
│   ├── queue.py             # 通用队列工具
│   └── log.py               # 日志工具

routes/             # FastAPI 路由模块
├── webhook.py       # Webhook 接收
├── file_review.py   # 文件审查 API
├── chat_review.py   # 对话审查 API（SSE）
├── review.py        # 审查记录 API
├── projects.py      # 项目管理 API
├── auth.py          # JWT 认证
├── daily_report.py  # 日报和定时任务
└── frontend.py      # 前端页面路由

web/                # Vue 3 前端
├── src/
│   ├── api/              # API 接口封装
│   ├── components/       # Vue 组件
│   ├── views/            # 页面视图
│   ├── stores/           # Pinia 状态管理
│   └── router/           # Vue Router 路由
├── dist/                # 构建产物
└── package.json         # 前端依赖
```

### 数据库架构

**抽象层设计**: `src/database/base.py`

支持双数据库（通过 `DB_TYPE` 环境变量选择）：

- **SQLite** (`sqlite`): 本地开发默认
- **MySQL** (`mysql`): 生产环境推荐

**表结构**:

| 表名                   | 说明          | 关键字段                               |
| ---------------------- | ------------- | -------------------------------------- |
| `mr_review_log`        | MR 审查记录   | project_name, author, score, url       |
| `push_review_log`      | Push 审查记录 | project_name, author, score, url       |
| `file_review_log`      | 文件审查记录  | project_id, user_id, file_paths, score |
| `chat_review_sessions` | 对话会话      | session_id, project_id, message_count  |
| `chat_review_messages` | 对话消息      | session_id, role, content              |
| `projects`             | 项目信息      | name, url, namespace, stats            |

**索引优化**:

- `idx_mr_updated` (updated_at DESC)
- `idx_push_updated` (updated_at DESC)
- `idx_file_project_created` (project_id, created_at DESC, user_id)

**分页支持**: 所有查询方法支持 `limit` 和 `offset` 参数，返回 `Tuple[pd.DataFrame, int]`

### 前端架构

**位置**: `web/` 目录（Vue 3 + Element Plus）

- **技术栈**: Vue 3 + Vite + Element Plus + Pinia + Vue Router
- **构建工具**: Vite 7.x
- **服务端**: `app.py` (FastAPI, 端口 5001)
- **开发服务器**: `npm run dev` (端口 5173)

**主要页面**:

| 页面           | 路由           | 功能                 |
| -------------- | -------------- | -------------------- |
| Dashboard      | `/dashboard`   | 项目概览和统计       |
| File Review    | `/file-review` | 文件审查功能         |
| Chat Review    | `/chat-review` | 对话审查功能         |
| Review Logs    | `/review-logs` | 审查日志（支持分页） |
| Statistics     | `/statistics`  | 统计分析和图表       |
| Project Detail | `/project/:id` | 项目详情             |

**核心功能**:

- ✅ 分页查询（el-pagination 组件）
- ✅ 详情预览（Markdown 渲染 + 代码高亮）
- ✅ 趋势图表（ECharts 可视化）
- ✅ 多维度筛选
- ✅ JWT 认证

### LLM 提供商架构

**位置**: `src/llm/factory.py`

支持的 LLM 提供商（通过 `LLM_PROVIDER` 环境变量配置）：

| 提供商     | 环境变量         | 说明            |
| ---------- | ---------------- | --------------- |
| `openai`   | `OPENAI_API_*`   | OpenAI 官方 API |
| `deepseek` | `DEEPSEEK_API_*` | DeepSeek API    |
| `qwen`     | `QWEN_API_*`     | 通义千问 API    |
| `ollama`   | `OLLAMA_API_*`   | 本地部署 Ollama |

### 审查提示词系统

**位置**: `config/prompt_templates.yml`

- **通用审查**: `code_review_prompt`
- **语言专用**: `python_review_prompt`、`javascript_review_prompt`、`vue3_review_prompt` 等
- **审查风格**: 通过 `REVIEW_STYLE` 控制（professional/sarcastic/gentle/humorous）

代码审查器会自动检测代码语言并选择对应的提示词模板。

### API 端点

**审查相关**:

- `GET /api/review/logs` - 获取审查日志（支持分页）
- `GET /api/review/logs/<id>` - 获取审查记录详情
- `GET /api/review/stats` - 获取统计数据
- `GET /api/review/trends` - 获取趋势数据
- `POST /api/projects/<id>/review/file` - 文件审查

**项目管理**:

- `GET /api/projects` - 获取项目列表
- `GET /api/projects/<id>` - 获取项目详情

**对话审查**:

- `GET /api/projects/<id>/chat/sessions` - 获取对话会话列表
- `POST /api/projects/<id>/chat/review` - 创建对话审查

**认证**:

- `POST /api/auth/login` - 用户登录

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

**位置**: `routes/daily_report.py` 中的 `setup_scheduler()`

使用 APScheduler 按照配置的 crontab 表达式（`REPORT_CRONTAB_EXPRESSION`）发送每日代码日报。
调度器在 `app.py` 的 `create_app()` 中自动启动。

## 最新功能

### 1. 审查队列系统（2025-02-07）

**位置**: `src/service/review_queue.py`

- ✅ 智能并发控制（默认最多 3 个并发任务）
- ✅ 任务排队管理
- ✅ 任务取消功能
- ✅ 实时队列状态查询（位置、预计等待时间）
- ✅ 统计信息（已完成、总数、活跃任务）

**使用场景**: 文件审查、对话审查

### 2. SSE 自动重连机制（2025-02-07）

**位置**: `routes/chat_review.py`

- ✅ SSE 流式输出自动重连
- ✅ 断线恢复机制
- ✅ 稳定的长连接支持

### 3. 会话恢复和历史记录（2025-02-07）

- ✅ 对话审查会话恢复
- ✅ 历史记录查询
- ✅ 会话管理优化

### 4. 速度统计和性能优化（2025-02-07）

- ✅ 平均审查时间统计
- ✅ 预计等待时间计算
- ✅ 审查速度优化

### 5. FastAPI 框架迁移（2025-02-06）

- ✅ 从 Flask 迁移到 FastAPI
- ✅ 异步路由支持，提升并发性能
- ✅ JWT 认证（`python-jose`）
- ✅ OpenAPI 文档自动生成（`/docs`）

### 6. 前端重构（2025-02-06）

- ✅ Vue 3 + Element Plus
- ✅ 分页组件集成
- ✅ Markdown 渲染和代码高亮
- ✅ ECharts 趋势图表

### 7. 双数据库支持（2025-02-06）

- ✅ SQLite（开发环境）
- ✅ MySQL（生产环境）
- ✅ 抽象层设计，统一接口
- ✅ 分页查询支持

## 文档结构

详细的文档请查看 [docs/](docs/) 目录：

- [docs/README.md](docs/README.md) - 文档索引
- [docs/FUNCTIONALITY_TEST_REPORT.md](docs/FUNCTIONALITY_TEST_REPORT.md) - 功能测试报告
- [docs/OPTIMIZATION_SUMMARY.md](docs/OPTIMIZATION_SUMMARY.md) - 优化功能总结
- [docs/MYSQL_CHAT_IMPLEMENTATION_SUMMARY.md](docs/MYSQL_CHAT_IMPLEMENTATION_SUMMARY.md) - MySQL 实现总结

## 关键注意事项

1. **Webhook Header 识别**: Gitea 会同时发送 `X-GitHub-Event` 和 `X-Gitea-Event`，需要优先检查 `X-Gitea-Event`
2. **队列系统**: 文件审查和对话审查使用 `ReviewQueue` 进行并发控制
3. **异步处理**: MR/Push 事件使用 `src/queue/worker.py` 进行异步处理
4. **代码过滤**: 只有 `SUPPORTED_EXTENSIONS` 中的文件类型会被审查
5. **双数据库**: 支持 SQLite 和 MySQL，通过 `DB_TYPE` 环境变量切换
6. **分页查询**: 所有数据库查询方法返回 `Tuple[pd.DataFrame, int]` 格式
7. **前端开发**: 前端代码位于 `web/` 目录，使用 Vue 3 + Vite
8. **git 操作**: 每次操作前先提交代码
9. **测试要点**: 确保配置 `ollama`、`mysql`、`gitlab` 这三类配置的功能完全正常

## 数据库抽象层使用

### 创建数据库实例

```python
from src.database.factory import DatabaseFactory

# 自动根据环境变量选择数据库实现
db = DatabaseFactory.create_database()
db.init_db()
```

### 分页查询示例

```python
from src.service.review_service import ReviewService

service = ReviewService()

# 分页查询 MR 审查记录
df, total = service.get_mr_review_logs(
    limit=20,
    offset=0,
    authors=['user1', 'user2']
)

print(f"当前页: {len(df)} 条, 总计: {total} 条")
```

## 队列系统使用指南

### 队列管理器使用

```python
from src.service.review_queue import ReviewQueue, ReviewTask
import time

# 获取队列实例（单例模式）
queue = ReviewQueue()

# 启动队列处理
queue.start()

# 创建审查任务
task = ReviewTask(
    task_id="unique-task-id",
    project_id=1,
    branch="main",
    file_paths=["src/main.py", "src/utils.py"],
    user_id="user123",
    created_at=time.time()
)

# 加入队列，返回队列位置
position = queue.enqueue(task)
print(f"队列位置: {position}")

# 查询队列状态
status = queue.get_queue_status()
print(f"队列大小: {status['queue_size']}")
print(f"活跃任务: {status['active_count']}")
print(f"预计等待: {status['estimated_wait_seconds']} 秒")

# 取消任务（只能在排队时取消）
success = queue.cancel_task("unique-task-id")

# 停止队列处理
queue.stop()
```

### 队列配置

```python
# 在 ReviewQueue.__init__ 中修改
self.max_concurrent = 3      # 最大并发数
self.avg_review_time = 30    # 平均每个文件审查时间（秒）
```

## 前端开发指南

### 启动开发服务器

```bash
cd web
npm run dev  # 启动开发服务器（端口 5173）
```

### 构建生产版本

```bash
cd web
npm run build  # 构建到 web/dist/
```

### API 调用示例

```javascript
import { reviewApi } from "@/api/review";

// 获取审查日志（支持分页）
const data = await reviewApi.getLogs({
  type: "mr",
  page: 1,
  page_size: 20,
});

console.log(data.total, data.data);
```

## 测试

### 单元测试

```bash
# 测试数据库层
python -m pytest tests/test_database.py

# 测试趋势分析服务
python -m pytest tests/test_trend_service.py

# 测试所有
python -m pytest tests/
```

### 手动测试清单

参见 [docs/FILE_REVIEW_TEST_CHECKLIST.md](docs/FILE_REVIEW_TEST_CHECKLIST.md)

## 性能优化建议

1. **使用索引**: 确保数据库查询使用索引
2. **分页查询**: 大数据量查询使用分页
3. **查询缓存**: 启用查询缓存减少数据库负载
4. **前端优化**:
   - 使用虚拟滚动（长列表）
   - 代码分割（动态导入）
   - 图片懒加载

## 故障排查

### 数据库连接问题

```bash
# 检查数据库文件是否存在
ls -la data/data.db

# 测试 SQLite 连接
python -c "from src.database.sqlite_impl import SQLiteDatabase; db = SQLiteDatabase('data/data.db'); print(db.test_connection())"
```

### 前端构建问题

```bash
# 清除缓存重新构建
cd web
rm -rf node_modules dist
npm install
npm run build
```

### 查看日志

```bash
# API 服务日志
tail -f log/api.log

# UI 服务日志
tail -f log/server.log
```

## 提交规范

提交代码前请先执行：

```bash
# 1. 查看修改内容
git status

# 2. 提交代码
git add .
git commit -m "feat: 描述你的更改"

# 3. 推送到远程
git push origin main
```

**提交消息格式**:

- `feat:` 新功能
- `fix:` 修复 bug
- `refactor:` 重构代码
- `docs:` 文档更新
- `test:` 测试相关

---

**最后更新**: 2025-02-07
**版本**: v2.1
**维护者**: Easy-AI-CodeReview Team
