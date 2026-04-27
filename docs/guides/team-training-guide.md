# AI Code Reviewer 团队培训手册

> 内部培训文档 | 2026-03-06

---

## 📚 目录

1. [项目概述](#项目概述)
2. [系统架构](#系统架构)
3. [核心功能](#核心功能)
4. [使用指南](#使用指南)
5. [开发规范](#开发规范)
6. [故障排查](#故障排查)
7. [最佳实践](#最佳实践)

---

## 项目概述

### 什么是 AI Code Reviewer？

AI Code Reviewer 是一个**智能代码审查助手**，集成到 GitLab 工作流中，通过大模型自动审查代码质量。

**核心价值**：
- 🔍 **自动化**：提交代码后自动检查，无需人工干预
- 🤖 **智能化**：使用 OpenAI 兼容大模型服务，统一接入智谱 GLM 与 llama.cpp
- 📊 **可视化**：Web 界面查看审查记录和统计报表
- 🎯 **精准化**：支持误报标记，避免重复报告相同问题

**技术栈**：
- **后端**：Python 3.11+ + FastAPI
- **前端**：Vue 3 + Vite 7.x + Naive UI
- **数据库**：MySQL 5.7+
- **AI 模型**：智谱 GLM / llama.cpp（OpenAI 兼容 API）

### 适用场景

| 场景 | 说明 |
|------|------|
| 个人开发者 | 本地代码质量检查 |
| 小型团队 | 自动化 Code Review |
| 代码质量要求高的项目 | 持续质量监控 |

---

## 系统架构

### 整体架构图

```
┌─────────────┐
│   GitLab    │  Merge Request / Push Event
└──────┬──────┘
       │ Webhook
       ↓
┌─────────────────────────────────────────┐
│         AI Code Reviewer                │
│  ┌───────────────────────────────────┐  │
│  │   FastAPI (Port 5001)            │  │
│  │  ┌────────────┐  ┌─────────────┐ │  │
│  │  │  Webhook   │  │   API       │ │  │
│  │  │  Handler   │  │  Routes     │ │  │
│  │  └─────┬──────┘  └──────┬──────┘ │  │
│  │        │                │         │  │
│  │  ┌─────▼────────────────▼──────┐  │  │
│  │  │     Service Layer           │  │  │
│  │  │  - ReviewService            │  │  │
│  │  │  - FalsePositiveService     │  │  │
│  │  │  - ProjectService           │  │  │
│  │  └─────┬───────────────────────┘  │  │
│  │        │                           │  │
│  │  ┌─────▼──────┐  ┌──────────────┐  │  │
│  │  │  Database  │  │  LLM Client  │  │  │
│  │  │  (MySQL)   │  │ (OpenAI API) │  │  │
│  │  └────────────┘  └──────────────┘  │  │
│  └───────────────────────────────────┘  │
│                                         │
│  ┌───────────────────────────────────┐  │
│  │   Vue 3 Frontend (Naive UI)      │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
       │                    │
       ↓                    ↓
  GitLab Comments      Dashboard UI
  DingTalk Notify
```

### 核心组件说明

#### 1. Webhook 处理层
**位置**：`routes/webhook.py` + `src/gitlab/webhook_handler.py`

**职责**：
- 接收 GitLab Webhook 事件
- 验证请求签名
- 分发到不同处理器

**支持事件**：
- Merge Request events
- Push events
- Tag events（可选）

#### 2. 服务层
**位置**：`src/service/`

**核心服务**：

| 服务 | 文件 | 职责 |
|------|------|------|
| ReviewService | review_service.py | 审查记录 CRUD |
| FalsePositiveService | false_positive_service.py | 误报规则管理 |
| ProjectService | project_service.py | 项目配置管理 |
| IssueService | issue_service.py | 问题记录管理 |

#### 3. 数据库层
**位置**：`src/database/`

**关键类**：
- `DatabaseFactory` - 数据库工厂（单例模式）
- `UnifiedDatabase` - 统一数据库接口

**重要**：
- ✅ 始终使用 `DatabaseFactory.get_instance()` 获取实例
- ❌ 不要使用 `DatabaseFactory.create_database()`（已废弃）

#### 4. LLM 客户端层
**位置**：`src/llm/client/`

**支持的 LLM 提供商**：
- OpenAI 兼容接口
- 智谱 GLM
- llama.cpp

#### 5. 前端层
**位置**：`web/src/`

**技术栈**：
- Vue 3（Composition API）
- Vite 7.x
- Naive UI 组件库
- Pinia 状态管理

---

## 核心功能

### 1. 自动代码审查

#### MR 审查流程

```
开发者创建 MR
    ↓
GitLab 发送 Webhook
    ↓
AI Code Reviewer 接收
    ↓
获取 MR 差异代码
    ↓
调用 LLM 审查代码
    ↓
问题分类与严重程度评估
    ↓
发布 GitLab 评论
    ↓
钉钉推送通知（可选）
    ↓
保存审查记录到数据库
```

#### 审查维度

| 维度 | 说明 | 示例 |
|------|------|------|
| 代码规范 | 检查命名、格式、风格 | 变量命名不规范 |
| 潜在 Bug | 识别可能导致错误的代码 | 空指针、数组越界 |
| 安全风险 | 扫描安全问题 | 硬编码密钥、SQL 注入 |
| 性能问题 | 发现性能瓶颈 | N+1 查询、大循环 |
| 可维护性 | 提供重构建议 | 重复代码、复杂度过高 |

### 2. 问题分类系统

#### 三层分类

```
第一层：类别
├── Security（安全）
├── Bug（缺陷）
├── Performance（性能）
├── Code Smell（代码异味）
└── Best Practice（最佳实践）

第二层：子类别
├── SQL Injection
├── Null Pointer
├── Resource Leak
└── ...

第三层：具体规则
├── Check user input before SQL query
├── Validate object is not null
└── ...
```

#### 五级严重程度

| 级别 | 说明 | 响应时间 |
|------|------|----------|
| Critical | 严重安全漏洞或重大 Bug | 立即修复 |
| High | 重要问题，影响功能 | 24 小时内 |
| Medium | 一般问题，建议修复 | 3 天内 |
| Low | 轻微问题，可以延后 | 1 周内 |
| Info | 信息提示，无需修复 | - |

### 3. 智能策略系统

#### 误报规则管理

**功能**：
- 用户标记误报
- 自动提取规则
- 未来审查自动过滤

**规则格式**：
```yaml
规则ID: "fp_20260306_001"
文件模式: "*.py"
行模式: "空指针检查"
上下文: "已在外层验证"
```

**工作流程**：
```
用户标记误报
    ↓
系统自动提取特征
    ↓
生成规则文件
    ↓
下次审查时匹配
    ↓
跳过相同问题
```

#### 自定义审查规则

**支持规则类型**：
- 文件级规则（针对特定文件类型）
- 函数级规则（针对特定函数模式）
- 项目级规则（针对特定项目）

**配置方式**：
1. 通过 Dashboard UI 配置
2. 通过 API 配置
3. 通过配置文件（`config/custom_rules.yml`）

### 4. 质量分析系统

#### 质量评分

**评分维度**：
- 代码规范遵守度
- 问题严重程度分布
- 修复响应时间
- 代码复杂度

**评分范围**：0-100 分

**等级划分**：
- A：90-100 分（优秀）
- B：80-89 分（良好）
- C：70-79 分（一般）
- D：60-69 分（较差）
- F：<60 分（差）

#### 团队效能排行

**排行维度**：
- 审查通过率
- 平均修复时间
- 问题重复率
- 代码质量趋势

### 5. 多场景支持

#### MR 审查（默认）
- 触发：创建/更新 Merge Request
- 输出：GitLab 评论 + Dashboard 记录

#### Push 审查（可选）
- 触发：代码推送到分支
- 输出：Dashboard 记录 + 钉钉通知

#### 手动文件审查
- 触发：用户上传文件
- 输出：Dashboard 记录

#### 对话审查（高级）
- 触发：用户交互式输入
- 输出：实时反馈

---

## 使用指南

### 快速部署

#### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone https://github.com/Payneffff/ai-code-reviewer.git
cd ai-code-reviewer

# 2. 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env，填入必要配置

# 3. 启动服务
docker-compose up -d

# 4. 查看日志
docker-compose logs -f
```

#### 方式二：本地开发部署

**后端**：
```bash
# 安装依赖
uv sync

# 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env

# 启动服务
uv run python main.py
```

**前端**（可选）：
```bash
cd web
npm install
npm run dev
```

### 必要配置

#### 环境变量配置

**必填配置**（`config/.env`）：

```bash
# LLM 配置
LLM_PROVIDER=openai
LLM_BACKEND=zhipu
LLM_API_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4.7-flash
LLM_API_KEY=your_glm_api_key_here
LLM_ENABLE_THINKING=false

# GitLab 配置
GITLAB_ACCESS_TOKEN=your_gitlab_token

# MySQL 配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=ai_code_review
```

**可选配置**：

```bash
# Push 审查开关
PUSH_REVIEW_ENABLED=1

# JWT 密钥（首次启动自动生成）
JWT_SECRET_KEY=your_secret_key

# 钉钉通知
DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=SECxxx

# Webhook 签名验证
GITLAB_WEBHOOK_SECRET=your_webhook_secret
```

### GitLab Webhook 配置

#### 步骤

1. **进入项目设置**
   GitLab 项目 → Settings → Webhooks

2. **添加 Webhook**
   点击 "Add new webhook"

3. **填写信息**
   - **URL**: `http://your-server:5001/review/webhook`
   - **Secret Token**: 可选，用于验证请求
   - **Trigger events**:
     - ✅ Merge request events
     - ✅ Push events（可选）

4. **测试 Webhook**
   点击 "Test" → "Merge request events"
   看到 "200 OK" 表示成功！

### 常用操作

#### 查看审查记录

1. 登录 Dashboard（http://localhost:5001）
2. 进入"审查日志"页面
3. 筛选查看指定项目的审查记录
4. 点击记录查看详细问题

#### 标记误报

1. 在问题列表中找到误报问题
2. 点击"标记误报"按钮
3. 填写误报原因（可选）
4. 提交后系统自动学习

#### 配置自定义规则

1. 进入"规则管理"页面
2. 点击"添加规则"
3. 填写规则信息：
   - 规则名称
   - 文件模式（如 `*.py`）
   - 检查规则
   - 严重程度
4. 保存规则

#### 查看统计报表

1. 进入"数据统计"页面
2. 选择时间范围
3. 查看图表：
   - 审查趋势
   - 项目排行
   - 问题分布
   - 团队效能

---

## 开发规范

### 代码结构规范

#### Service 层规范

**职责**：业务逻辑封装

**示例**：
```python
# src/service/review_service.py

class ReviewService:
    def __init__(self):
        # ✅ 正确：使用 get_instance()
        self.db = DatabaseFactory.get_instance()

    async def get_review_logs(self, project_id: int, page: int = 1, page_size: int = 20):
        """获取审查日志列表"""
        # ✅ 正确：直接使用，无需检查连接
        df, total = await self.db.get_review_logs(
            project_id=project_id,
            limit=page_size,
            offset=(page - 1) * page_size
        )
        return df, total
```

#### 路由层规范

**职责**：请求处理、参数验证、调用 Service 层

**示例**：
```python
# routes/review.py

@router.get("/api/review/logs")
async def get_review_logs(
    project_id: int,
    page: int = 1,
    page_size: int = 20
):
    """获取审查日志"""
    # ✅ 正确：通过 Service 层访问数据
    service = ReviewService()
    df, total = await service.get_review_logs(project_id, page, page_size)

    # 转换为 JSON 响应
    logs = df.to_dict("records")
    return {
        "code": 200,
        "data": {
            "items": logs,
            "total": total
        }
    }
```

### 数据库操作规范

#### 统一入口

```python
# ✅ 正确
from src.database.factory import DatabaseFactory

db = DatabaseFactory.get_instance()
result = await db.get_projects()

# ❌ 错误
from src.database.unified_impl import UnifiedDatabase

db = UnifiedDatabase()  # 不要直接实例化
result = await db.get_projects()
```

#### 连接管理

```python
# ✅ 正确：连接自动管理
class MyService:
    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    async def do_something(self):
        # 直接使用，无需检查连接
        result = await self.db.get_projects()
        return result

# ❌ 错误：手动检查连接
class MyService:
    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    async def do_something(self):
        # 不要手动检查连接
        if not self.db.database.is_connected:
            await self.db.connect()
        result = await self.db.get_projects()
        return result
```

### 异常处理规范

#### 使用自定义异常

```python
# src/utils/exceptions.py

class ReviewException(Exception):
    """审查异常基类"""
    pass

class ProjectNotFoundException(ReviewException):
    """项目不存在异常"""
    pass

class ReviewFailedException(ReviewException):
    """审查失败异常"""
    pass
```

#### 统一异常处理

```python
# ✅ 正确：使用自定义异常
from src.utils.exceptions import ProjectNotFoundException

@router.get("/api/projects/{project_id}")
async def get_project(project_id: int):
    try:
        service = ProjectService()
        project = await service.get_project(project_id)
        return {"code": 200, "data": project}
    except ProjectNotFoundException as e:
        raise HTTPException(status_code=404, detail=str(e))

# ❌ 错误：使用裸 except
@router.get("/api/projects/{project_id}")
async def get_project(project_id: int):
    try:
        service = ProjectService()
        project = await service.get_project(project_id)
        return {"code": 200, "data": project}
    except:  # 不要使用裸 except
        raise HTTPException(status_code=500, detail="Internal error")
```

### 测试规范

#### 后端测试

```bash
# 运行所有测试
uv run pytest

# 运行指定测试文件
uv run pytest tests/test_review_service.py

# 查看测试覆盖率
uv run pytest --cov=src --cov-report=html
```

#### 前端测试

```bash
cd web

# 运行单元测试
npm run test

# 运行 E2E 测试
npm run test:e2e
```

### 代码风格

#### 后端（Python）

**格式化**：
```bash
uv run ruff format src/ routes/
```

**检查**：
```bash
uv run ruff check src/ routes/
```

#### 前端（Vue）

**格式化**：
```bash
cd web
npm run format
```

**检查**：
```bash
npm run lint
```

---

## 故障排查

### 常见问题

#### 1. MySQL 连接失败

**症状**：启动时提示 "MySQL connection failed"

**排查步骤**：

```bash
# 1. 检查 MySQL 是否运行
systemctl status mysql  # Linux
# 或打开任务管理器查看 MySQL 服务（Windows）

# 2. 检查数据库是否存在
mysql -u root -p
SHOW DATABASES;
# 应该看到 ai_code_review

# 3. 检查配置
cat config/.env | grep MYSQL

# 4. 测试连接
mysql -h localhost -P 3306 -u root -p
```

**解决方案**：
- 确认 MySQL 服务正在运行
- 确认数据库已创建
- 确认用户名密码正确
- 确认防火墙未阻止连接

#### 2. LLM 调用失败

**症状**：审查时提示 "LLM API error"

**排查步骤**：

```bash
# 1. 检查关键配置
cat config/.env | grep LLM

# 2. 如果使用智谱，检查接口地址
curl https://open.bigmodel.cn/api/paas/v4/models

# 3. 如果使用 llama.cpp，检查 /v1 接口
curl http://127.0.0.1:8080/v1/models

# 4. 检查配置
cat config/.env | grep LLM

# 5. 检查当前模型名
# glm-4.7-flash / Qwen3.5 / Gemma4
```

**解决方案**：
- 确认 `LLM_PROVIDER=openai`
- 确认 `LLM_BACKEND` 为 `zhipu` 或 `llama_cpp`
- 确认 `LLM_API_BASE_URL` / `LLM_BASE_URL` 配置正确
- 智谱检查真实 API Key，llama.cpp 检查本地 `/v1` 服务

#### 3. Webhook 测试失败

**症状**：GitLab Webhook 测试返回 500 错误

**排查步骤**：

```bash
# 1. 查看后端日志
docker-compose logs -f  # Docker 部署
tail -f logs/code_review.log  # 本地部署

# 2. 测试 Webhook 端点
curl -X POST http://localhost:5001/review/webhook \
  -H "Content-Type: application/json" \
  -d '{"object_kind": "merge_request"}'

# 3. 检查配置
cat config/.env | grep WEBHOOK

# 4. 检查 GitLab Token
curl -H "PRIVATE-TOKEN: your_token" \
  https://your-gitlab-url/api/v4/user
```

**解决方案**：
- 确认服务正在运行
- 确认 GitLAB_ACCESS_TOKEN 有效
- 确认 Webhook URL 可访问
- 检查签名验证配置

#### 4. 问题列表为空

**症状**：审查成功但问题列表为空

**可能原因**：
- LLM 返回格式不符合预期
- 问题解析失败
- 数据库写入失败

**排查步骤**：

```bash
# 1. 查看审查日志
# 进入 Dashboard → 审查日志 → 查看详细内容

# 2. 检查 LLM 响应
# 查看日志中的 LLM 原始响应

# 3. 检查问题分类器
uv run python scripts/debug/check_issues.py

# 4. 查看数据库
mysql -u root -p ai_code_review
SELECT * FROM review_issues ORDER BY created_at DESC LIMIT 10;
```

**解决方案**：
- 调整提示词模板
- 检查问题分类器配置
- 查看数据库表结构

#### 5. 前端无法访问后端 API

**症状**：前端显示 "Network Error"

**排查步骤**：

```bash
# 1. 检查后端是否运行
curl http://localhost:5001/docs

# 2. 检查前端代理配置
# web/vite.config.ts → proxy

# 3. 检查 CORS 配置
# app.py → CORS middleware
```

**解决方案**：
- 确认后端服务正在运行
- 确认前端代理配置正确
- 确认 CORS 配置允许前端域名

### 日志调试

#### 后端日志

```bash
# 实时查看日志
tail -f logs/code_review.log

# 查看最近 100 行
tail -n 100 logs/code_review.log

# 搜索错误
grep ERROR logs/code_review.log

# 搜索特定关键词
grep "project_id=123" logs/code_review.log
```

#### Docker 日志

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs web
docker-compose logs backend

# 实时查看日志
docker-compose logs -f
```

---

## 最佳实践

### 1. 项目配置

#### 为每个项目配置专属规则

```python
# 通过 API 配置
POST /api/projects/{project_id}/rules
{
  "rules": [
    {
      "name": "Python PEP8 检查",
      "file_pattern": "*.py",
      "description": "检查 Python 代码是否符合 PEP8 规范",
      "severity": "Medium"
    },
    {
      "name": "SQL 注入检查",
      "file_pattern": "*.py",
      "description": "检查可能的 SQL 注入风险",
      "severity": "Critical"
    }
  ]
}
```

### 2. 提示词优化

#### 为特定项目定制提示词

编辑 `config/prompt_templates.yml`：

```yaml
project_specific:
  my_python_project:
    system_role: |
      你是一个专注于 Python 代码的审查专家。
      重点关注：
      1. PEP8 规范
      2. 类型注解
      3. 文档字符串
      4. 异常处理

    custom_rules: |
      - 所有函数必须有类型注解
      - 所有公开方法必须有文档字符串
      - 禁止使用裸 except
```

### 3. 误报管理

#### 定期清理无效规则

```bash
# 查看所有误报规则
curl http://localhost:5001/api/false-positive/rules

# 删除无效规则
DELETE /api/false-positive/rules/{rule_id}
```

#### 规则命中率分析

```sql
-- 查看规则使用情况
SELECT
    rule_id,
    COUNT(*) as hit_count,
    MAX(created_at) as last_used
FROM false_positive_rules
GROUP BY rule_id
ORDER BY hit_count DESC;
```

### 4. 性能优化

#### LLM 调用优化

**批量审查**：
```python
# 一次性审查多个文件
files = [file1, file2, file3]
result = await review_code_with_log(
    log_id=log_id,
    files=files,  # 批量传递
    project_id=project_id
)
```

**并行审查**：
```python
# 使用异步任务队列
from src.queue.worker import submit_review_task

task_id = submit_review_task(
    project_id=project_id,
    mr_id=mr_id
)
```

#### 数据库查询优化

**使用索引**：
```sql
-- 为常用查询添加索引
CREATE INDEX idx_review_issues_project_id ON review_issues(project_id);
CREATE INDEX idx_review_issues_severity ON review_issues(severity);
CREATE INDEX idx_review_issues_created_at ON review_issues(created_at);
```

**分页查询**：
```python
# 使用 LIMIT/OFFSET 分页
df, total = await db.get_review_issues(
    project_id=project_id,
    limit=20,    # 每页 20 条
    offset=0     # 第一页
)
```

### 5. 安全最佳实践

#### 密钥管理

```bash
# 1. 生成密钥
uv run python scripts/setup/generate_secrets.py

# 2. 设置文件权限
chmod 600 config/.env

# 3. 定期轮换密钥
# 每 90 天更换一次 JWT_SECRET_KEY
```

#### Webhook 验证

```python
# 启用 Webhook 签名验证
GITLAB_WEBHOOK_SECRET=your_secret_here

# 在 Webhook 处理中验证
if not verify_webhook_signature(payload, signature):
    raise HTTPException(status_code=403, detail="Invalid signature")
```

#### 日志脱敏

```python
# 不要记录敏感信息
import logging

logger.info(f"Processing MR {mr_id}")  # ✅ 正确
logger.info(f"Token: {token}")  # ❌ 错误，暴露密钥
```

### 6. 团队协作

#### Code Review 流程

```
开发者提交代码
    ↓
AI 自动审查
    ↓
发现问题时：
    - 查看 AI 评论
    - 评估是否为误报
    - 误报则标记
    - 真实问题则修复
    ↓
修复后更新 MR
    ↓
AI 重新审查
    ↓
通过后合并
```

#### 定期质量回顾

```
每周/每月
    ↓
查看质量报告
    ↓
分析问题趋势
    ↓
优化审查规则
    ↓
更新提示词
```

---

## 附录

### A. API 文档

完整的 API 文档访问：http://localhost:5001/docs

**核心 API 端点**：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/review/logs` | GET | 获取审查日志 |
| `/api/review/logs/{id}` | GET | 获取单个审查记录 |
| `/api/issues` | GET | 获取问题列表 |
| `/api/issues/{id}/false-positive` | POST | 标记误报 |
| `/api/projects` | GET | 获取项目列表 |
| `/api/projects/{id}/rules` | POST | 配置项目规则 |

### B. 数据库表结构

**核心表**：

| 表名 | 说明 |
|------|------|
| `mr_review_log` | MR 审查日志 |
| `push_review_log` | Push 审查日志 |
| `file_review_log` | 文件审查日志 |
| `review_issues` | 问题记录 |
| `false_positive_rules` | 误报规则 |
| `projects` | 项目配置 |
| `users` | 用户管理 |

### C. 常用命令速查

```bash
# 后端
uv sync                          # 安装依赖
uv run python main.py            # 启动服务
uv run pytest                    # 运行测试
uv run ruff format src/          # 格式化代码

# 前端
cd web && npm install            # 安装依赖
npm run dev                      # 开发服务器
npm run build                    # 构建生产版本

# Docker
docker-compose up -d             # 启动服务
docker-compose down              # 停止服务
docker-compose logs -f           # 查看日志

# 数据库
mysql -u root -p ai_code_review  # 登录数据库
mysqldump -u root -p ai_code_review > backup.sql  # 备份

# LLM
curl https://open.bigmodel.cn/api/paas/v4/models   # 智谱接口探活
curl http://127.0.0.1:8080/v1/models               # llama.cpp 接口探活
```

### D. 相关资源

- **项目仓库**：https://github.com/Payneffff/ai-code-reviewer
- **完整文档**：[docs/README.md](../README.md)
- **智能策略系统**：[guides/strategy-system.md](strategy-system.md)
- **故障排除指南**：[troubleshooting.md](../troubleshooting.md)
- **测试指南**：[TEST_GUIDE.md](../TEST_GUIDE.md)

---

## 更新日志

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| v1.0 | 2026-03-06 | 初始版本，完整培训手册 |

---

**维护者**：AI Code Reviewer Team

**联系方式**：
- Issues: https://github.com/Payneffff/ai-code-reviewer/issues
- Discussions: https://github.com/Payneffff/ai-code-reviewer/discussions
