# 🤖 AI Code Reviewer

> 基于大模型的自动化代码审查工具，让 AI 帮你 Review 代码！

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Vue](https://img.shields.io/badge/Vue-3.x-brightgreen.svg)](https://vuejs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## ✨ 这是什么？

AI Code Reviewer 是一个**智能代码审查助手**，集成到 GitLab 工作流中：

- 🔍 **自动审查**：提交代码后自动检查潜在问题
- 🤖 **AI 驱动**：使用 OpenAI 兼容大模型服务，统一接入智谱 GLM 与 llama.cpp
- 📊 **可视化面板**：Web 界面查看审查记录、统计数据
- 🎯 **智能过滤**：支持误报标记，避免重复报告
- ⚡ **多场景支持**：MR 审查、Push 审查、文件审查、对话审查

**适用场景**：个人开发者、小型团队、代码质量要求较高的项目

---

## 🎯 核心功能

### 基础审查能力

| 功能             | 说明                                 |
| ---------------- | ------------------------------------ |
| **代码规范检查** | 自动检测不符合规范的代码写法         |
| **潜在问题识别** | 发现空指针、SQL 注入、内存泄漏等隐患 |
| **安全风险分析** | 扫描硬编码密钥、不安全配置等安全问题 |
| **可维护性建议** | 提供代码重构、性能优化建议           |

### 智能特性

- ✅ **自动学习**：标记误报后，下次不再重复报告相同问题
- ✅ **项目适配**：自动识别项目语言和框架，生成针对性建议
- ✅ **问题分类**：自动分类为安全、Bug、性能、代码异味、最佳实践
- ✅ **严重程度**：Critical、High、Medium、Low、Info 五级评分

---

## 🚀 快速开始（新手必读）

### 前置要求检查清单

在开始之前，请确保你的环境满足以下要求：

- [ ] **Python 3.11+** 已安装
- [ ] **Node.js 18+** 已安装
- [ ] **MySQL 5.7+** 已安装并运行
- [ ] **已准备 OpenAI 兼容 LLM 服务**（智谱 GLM 或 llama.cpp）
- [ ] **GitLab** 服务器访问权限

> ❓ 不知道如何检查？请查看下面的[详细部署步骤](#详细部署步骤)

---

## 📋 详细部署步骤

### 方式一：Docker 部署（推荐，5 分钟上手）

#### 第一步：准备 OpenAI 兼容 LLM 服务

当前项目只支持 `OpenAI` 兼容接口语义，运行模型仅限以下三类：

- `glm-4.7-flash`（智谱 OpenAI 兼容服务）
- `Qwen3.5`（通过 `llama.cpp` 暴露 `/v1` 接口）
- `Gemma4`（通过 `llama.cpp` 暴露 `/v1` 接口）

**推荐默认配置（智谱）**：

```bash
LLM_PROVIDER=openai
LLM_BACKEND=zhipu
LLM_API_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4.7-flash
LLM_API_KEY=your_glm_api_key_here
LLM_ENABLE_THINKING=false
```

**如果你使用 llama.cpp**：

```bash
LLM_PROVIDER=openai
LLM_BACKEND=llama_cpp
LLM_API_BASE_URL=http://127.0.0.1:8080/v1
LLM_BASE_URL=http://127.0.0.1:8080/v1
LLM_MODEL=Qwen3.5
LLM_API_KEY=not-needed
LLM_ENABLE_THINKING=false
```

#### 第二步：准备 MySQL 数据库

```bash
# 登录 MySQL
mysql -u root -p

# 创建数据库
CREATE DATABASE ai_code_review CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 创建用户并授权（可选）
CREATE USER 'code_review'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON ai_code_review.* TO 'code_review'@'localhost';
FLUSH PRIVILEGES;

# 退出
EXIT;
```

#### 第三步：克隆项目并配置

```bash
# 克隆项目
git clone https://github.com/Payneffff/ai-code-reviewer.git
cd ai-code-reviewer

# 复制配置文件模板
cp config/.env.dist config/.env

# 编辑配置文件
# Windows: notepad config/.env
# Linux/macOS: nano config/.env 或 vim config/.env
```

**必填配置**（`config/.env` 文件）：

```bash
# ========== 必填项 ==========
# AI 模型配置（当前项目仅支持 3 类模型）
# 1. Qwen3.5（llama.cpp）
# 2. Gemma4（llama.cpp）
# 3. glm-4.7-flash（智谱 OpenAI 兼容接口）
LLM_PROVIDER=openai
LLM_BACKEND=zhipu
LLM_API_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4.7-flash
LLM_API_KEY=your_glm_api_key_here
LLM_ENABLE_THINKING=false

# GitLab 配置（获取 Token：GitLab → Settings → Access Tokens）
GITLAB_ACCESS_TOKEN=your_gitlab_token_here

# MySQL 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=ai_code_review

# ========== 可选项 ==========
# JWT 密钥（首次启动会自动生成，或手动设置）
JWT_SECRET_KEY=your_random_secret_key_here
```

**当前支持的运行方式**：
- **Qwen3.5 / Gemma4（llama.cpp）**:
  `LLM_BACKEND=llama_cpp`
  `LLM_API_BASE_URL=http://host:port/v1`
  `LLM_BASE_URL=http://host:port/v1`
  `LLM_PROVIDER=openai`
  `LLM_API_KEY=not-needed`
- **glm-4.7-flash（智谱）**:
  `LLM_BACKEND=zhipu`
  `LLM_API_BASE_URL=https://open.bigmodel.cn/api/paas/v4`
  `LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4`
  `LLM_PROVIDER=openai`
  `LLM_API_KEY=你的智谱 Key`

#### 第四步：启动服务

```bash
# 构建并启动
docker-compose up -d

# 查看日志（确认启动成功）
docker-compose logs -f

# 看到 "Application startup complete" 表示成功
```

#### 第五步：首次访问

```bash
# 访问 Dashboard
open http://localhost:5001

# 默认账号（首次启动会自动创建管理员）
# 用户名: admin
# 密码: admin123
```

**登录后立即修改密码！** （右上角 → 个人设置）

---

### 方式二：本地开发部署

如果你是开发者，想要修改代码或参与贡献：

#### 安装依赖

```bash
# 安装 uv 包管理器（推荐）
# Windows (PowerShell):
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# Linux/macOS:
curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步 Python 依赖
uv sync

# 安装前端依赖
cd web
npm install
cd ..
```

#### 启动服务

**后端**：

```bash
uv run python main.py
# 服务运行在 http://localhost:5001
```

**前端开发**（可选，如需修改前端）：

```bash
cd web
npm run dev
# 前端开发服务器运行在 http://localhost:5173
```

#### 运行测试

```bash
# 运行所有检查
uv run python scripts/run_all_checks.py

# 单独运行测试
uv run pytest
```

---

## 🆕 最新更新（2026-02-28）

### ✨ 新功能

1. **问题列表完整支持**
   - ✅ MR 事件自动生成问题记录
   - ✅ Push 事件自动生成问题记录
   - ✅ 手动文件审查自动生成问题记录
   - ✅ 所有问题记录可追溯到具体审查来源

2. **增强的问题追溯**
   - 每个问题都关联 `review_log_id`
   - 可准确追溯问题来自 MR、Push 还是手动审查
   - 支持误报标记和智能过滤

3. **脚本工具整理**
   - 新增调试工具 `scripts/debug/check_issues.py`
   - 完善环境检查工具
   - 优化依赖升级流程

### 🐛 Bug 修复

- 修复 `result.get()` 错误（Record 对象不支持 `.get()` 方法）
- 修复 Push 事件不生成问题记录的问题
- 修复手动审查不生成问题记录的问题
- 优化异步事件循环处理

### 📚 文档更新

- 更新故障排查指南
- 完善 scripts 使用说明
- 添加架构设计文档

---

## 🔗 配置 GitLab Webhook

部署成功后，需要配置 GitLab Webhook 才能接收代码事件。

### 步骤

1. **进入项目设置**
   GitLab 项目 → Settings → Webhooks

2. **添加 Webhook**
   点击 "Add new webhook"

3. **填写信息**
   - **URL**: `http://your-server-ip:5001/review/webhook`
     （注意：如果 GitLab 和 AI Code Reviewer 在同一台机器，用 `localhost`；否则用实际 IP）

   - **Secret Token**: （可选）自定义一个密钥，用于验证请求来源

   - **Trigger events**: 勾选以下选项
     - ✅ Merge request events
     - ✅ Push events

   - 取消勾选 "Enable SSL verification"（如果是 HTTP）

4. **测试 Webhook**
   点击 "Test" → "Merge request events"
   看到 "200 OK" 表示配置成功！

---

## 📖 使用指南

### 第一次审查代码

1. **在 GitLab 创建一个 Merge Request**
2. **等待几秒钟**（AI 正在审查）
3. **查看 MR 评论页面**
   你会看到 AI 的审查意见！
4. **登录 Dashboard**
   http://localhost:5001 → 审查日志 → 查看详细报告

### 标记误报

如果 AI 的建议不准确：

1. 打开审查日志页面
2. 找到对应的问题
3. 点击 "标记误报"
4. 系统自动学习，下次不再报告类似问题

### 查看统计报表

- **数据统计**：查看审查趋势、项目排行
- **质量分析**：团队效能、代码质量评分
- **误报规则**：管理已标记的误报规则

---

## ❓ 常见问题（FAQ）

### Q1：启动失败，提示 "MySQL 连接失败"

**A**: 检查以下几点：

```bash
# 1. MySQL 是否运行？
systemctl status mysql  # Linux
# 或打开任务管理器查看 MySQL 服务（Windows）

# 2. 数据库是否存在？
mysql -u root -p
SHOW DATABASES;
# 应该看到 ai_code_review

# 3. 配置是否正确？
cat config/.env | grep MYSQL
```

### Q2：AI 审查没有响应

**A**: 检查 OpenAI 兼容 LLM 服务：

```bash
# 1. 检查关键配置
cat config/.env | grep LLM_

# 2. 智谱默认配置
# LLM_PROVIDER=openai
# LLM_BACKEND=zhipu
# LLM_API_BASE_URL=https://open.bigmodel.cn/api/paas/v4

# 3. 如果使用 llama.cpp，确认 /v1 接口可访问
curl http://127.0.0.1:8080/v1/models
```

### Q3：Webhook 测试返回 500 错误

**A**: 查看后端日志：

```bash
# Docker 部署
docker-compose logs -f

# 本地部署
tail -f logs/code_review.log
```

### Q4：忘记管理员密码

**A**: 重置密码：

```bash
# 停止服务
docker-compose down

# 删除数据库中的用户表（谨慎操作！）
mysql -u root -p ai_code_review
TRUNCATE TABLE users;
EXIT;

# 重新启动
docker-compose up -d
# 新管理员账号：admin / admin123
```

### Q5：如何更换 AI 模型？

**A**: 修改 `config/.env`：

```bash
LLM_MODEL=glm-4.7-flash
# 然后重启服务
docker-compose restart
```

**切换到 llama.cpp 的 Qwen3.5 / Gemma4**：
```bash
LLM_PROVIDER=openai
LLM_BACKEND=llama_cpp
LLM_API_BASE_URL=http://host:port/v1
LLM_BASE_URL=http://host:port/v1
LLM_MODEL=Qwen3.5
LLM_API_KEY=not-needed
LLM_ENABLE_THINKING=false
```

---

## 🛠️ 高级配置

### 自定义审查规则

通过 Dashboard 或 API 配置自定义规则，例如：

- 特定文件类型检查（`*.py` 检查 Python 规范）
- 关键词触发（检测 `password`, `token` 等敏感词）
- 项目级规则隔离

详细指南：[智能策略系统文档](docs/guides/strategy-system.md)

### 启用 Push 审查

默认只审查 MR，启用 Push 审查：

```bash
PUSH_REVIEW_ENABLED=1
```

---

## 📁 项目结构

```
ai-code-reviewer/
├── src/                    # Python 后端源码
│   ├── database/           # 数据库层
│   ├── service/            # 业务逻辑
│   ├── utils/              # 工具类
│   └── llm/                # AI 模型客户端
├── routes/                 # API 路由
├── web/                    # Vue 3 前端
│   ├── src/                # 前端源码
│   └── dist/               # 构建产物
├── config/                 # 配置文件
├── docker-compose.yml      # Docker 编排
└── main.py                 # 服务入口
```

---

## 🤝 参与贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 开源协议

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 🙋 获取帮助

- 📖 [完整文档](docs/README.md)
- 🐛 [问题反馈](https://github.com/Payneffff/ai-code-reviewer/issues)
- 💬 [讨论区](https://github.com/Payneffff/ai-code-reviewer/discussions)

---

**⭐ 如果这个项目对你有帮助，请给个 Star 支持一下！**

[![Star History Chart](https://api.star-history.com/svg?repos=Payneffff/ai-code-reviewer&type=Date)](https://star-history.com/#Payneffff/ai-code-reviewer&Date)
