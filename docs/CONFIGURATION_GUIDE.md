# 环境变量配置指南

## 📋 概述

本项目使用环境变量文件进行配置管理，包含三个配置文件：

| 文件 | 用途 | 是否提交到 Git |
|------|------|----------------|
| `.env` | 实际配置（包含敏感信息） | ❌ 否 |
| `.env.dist` | 配置模板（无敏感信息） | ✅ 是 |
| `example.env` | 简化示例（快速参考） | ✅ 是 |

## 🚀 快速开始

### 1. 创建配置文件

```bash
# 复制模板文件
cp config/.env.dist config/.env

# 编辑配置文件
vim config/.env  # 或使用其他编辑器
```

### 2. 最小化配置（用于快速测试）

编辑 `.env` 文件，至少配置以下项：

```bash
# LLM 配置（三选一）
LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_API_MODEL=glm-4.7-flash:latest

# Git 平台配置
GITLAB_URL=https://your-gitlab.com
GITLAB_ACCESS_TOKEN=glpat-xxxx

# 数据库配置
DATABASE_TYPE=sqlite
```

### 3. 启动服务

```bash
# 启动 API 服务
python api.py

# 启动 Dashboard 服务
python server.py

# 或者同时启动两个服务
python main.py
```

## 📖 配置项详解

### 🤖 LLM 配置

#### DeepSeek（推荐，性价比高）

```bash
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxx
DEEPSEEK_API_MODEL=deepseek-chat
```

**获取 API Key**：
1. 访问 https://platform.deepseek.com/
2. 注册/登录账号
3. 进入 API Keys 页面创建密钥

**优势**：
- ✅ 性价比高（约 ¥1/百万 tokens）
- ✅ 中文支持好
- ✅ 代码审查能力强

#### Ollama（本地，免费）

```bash
LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_API_MODEL=glm-4.7-flash:latest
```

**安装 Ollama**：

```bash
# Linux/Mac
curl -fsSL https://ollama.com/install.sh | sh

# Windows
# 下载安装包: https://ollama.com/download

# 拉取模型
ollama pull glm-4.7-flash:latest
```

**优势**：
- ✅ 完全免费
- ✅ 数据隐私安全
- ✅ 无网络限制

**注意**：
- ⚠️ 需要足够的硬件资源（建议 8GB+ RAM）
- ⚠️ 模型质量取决于选择的模型

#### OpenAI（质量最好）

```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-xxxx
OPENAI_API_MODEL=gpt-4
```

**优势**：
- ✅ 质量最好
- ✅ 稳定可靠

**劣势**：
- ❌ 成本较高
- ❌ 国内访问可能需要代理

### 🔐 安全配置

#### Webhook 签名验证

**生成密钥**：

```bash
python scripts/generate_webhook_secret.py
```

**配置示例**：

```bash
GITHUB_WEBHOOK_SECRET=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6
GITLAB_WEBHOOK_SECRET=b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a1
GITEA_WEBHOOK_SECRET=c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a1b2
```

**配置 Git 平台**：

**GitHub**:
```
Settings → Webhooks → Add webhook
Payload URL: http://your-server:5001/review/webhook
Secret: [粘贴 GITHUB_WEBHOOK_SECRET 的值]
```

**GitLab**:
```
Settings → Webhooks
URL: http://your-server:5001/review/webhook
Secret token: [粘贴 GITLAB_WEBHOOK_SECRET 的值]
```

**Gitea**:
```
Settings → Webhooks → Add webhook
Payload URL: http://your-server:5001/review/webhook
Secret: [粘贴 GITEA_WEBHOOK_SECRET 的值]
```

### 💾 数据库配置

#### SQLite（开发环境）

```bash
DATABASE_TYPE=sqlite
SQLITE_DB_PATH=data/data.db
```

**优势**：
- ✅ 无需额外安装
- ✅ 配置简单
- ✅ 适合小型项目

#### MySQL（生产环境）

```bash
DATABASE_TYPE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=ai_code_review
```

**创建数据库**：

```sql
CREATE DATABASE ai_code_review CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 📢 消息推送配置

#### 钉钉推送

1. 进入钉钉群 → 群设置 → 智能群助手
2. 添加机器人 → 自定义
3. 获取 Webhook URL

```bash
DINGTALK_ENABLED=1
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxxx
```

#### 企业微信推送

1. 进入企业微信群 → 群聊 → 群机器人
2. 添加机器人
3. 获取 Webhook URL

```bash
WECOM_ENABLED=1
WECOM_WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxx
```

#### 飞书推送

1. 进入飞书群 → 群设置 → 群机器人
2. 添加自定义机器人
3. 获取 Webhook URL

```bash
FEISHU_ENABLED=1
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxxx
```

## 🎯 常见配置场景

### 场景 1：本地开发 + Ollama

```bash
# config/.env
LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_API_MODEL=glm-4.7-flash:latest

GITLAB_URL=http://192.168.1.100:8080
GITLAB_ACCESS_TOKEN=glpat-xxxx

DATABASE_TYPE=sqlite
LOG_LEVEL=DEBUG
```

### 场景 2：生产环境 + DeepSeek + MySQL

```bash
# config/.env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxxx
DEEPSEEK_API_MODEL=deepseek-chat

GITLAB_URL=https://gitlab.example.com
GITLAB_ACCESS_TOKEN=glpat-xxxx

DATABASE_TYPE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USERNAME=ai_review
MYSQL_PASSWORD=StrongPassword123!
MYSQL_DATABASE=ai_code_review

# 安全配置
GITHUB_WEBHOOK_SECRET=xxxx
GITLAB_WEBHOOK_SECRET=xxxx
SSL_VERIFY=true

# 消息推送
DINGTALK_ENABLED=1
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxxx

# 日志配置
LOG_LEVEL=INFO
```

### 场景 3：Windows 环境

```bash
# config/.env
# Windows 必须使用 async 队列
QUEUE_DRIVER=async

# 推荐使用 SQLite（更简单）
DATABASE_TYPE=sqlite

LLM_PROVIDER=ollama
OLLAMA_API_BASE_URL=http://192.168.20.6:11434/v1
OLLAMA_API_MODEL=glm-4.7-flash:latest
```

## 🔍 配置验证

### 检查配置是否正确

```bash
python -m src.utils.config_checker
```

**预期输出**：

```
✅ LLM Provider: deepseek
✅ LLM API Key: 已配置
✅ LLM 连接: 成功
✅ GitLab URL: 已配置
✅ GitLab Token: 已配置
✅ 数据库配置: 正确
✅ 所有配置项检查通过！
```

### 查看服务日志

```bash
# 查看日志
tail -f logs/code_review.log

# 检查错误
grep ERROR logs/code_review.log
```

## ⚠️ 安全建议

### 1. 保护敏感信息

```bash
# 确保 .env 在 .gitignore 中
echo "config/.env" >> .gitignore

# 检查文件权限
chmod 600 config/.env
```

### 2. 定期更换凭证

- GitLab Token
- LLM API Key
- Webhook Secret
- 数据库密码

### 3. 使用强密码

生成强密码：

```bash
python scripts/generate_webhook_secret.py
```

### 4. 配置 Webhook 签名验证

**强烈建议**配置签名验证，防止伪造请求！

## 🐛 常见问题

### Q1: LLM 连接失败

**错误**：`Failed to connect to LLM API`

**解决方案**：
1. 检查 `LLM_PROVIDER` 配置
2. 验证 API Key 是否正确
3. 检查网络连接
4. 如果使用 Ollama，确认服务已启动：`ollama serve`

### Q2: GitLab Token 无效

**错误**：`Invalid GitLab access token`

**解决方案**：
1. 确认 Token 权限包含：`api`, `read_repository`, `read_api`
2. 重新生成 Token
3. 检查 Token 是否过期

### Q3: 数据库连接失败

**错误**：`Can't connect to MySQL server`

**解决方案**：
1. 检查 MySQL 服务是否启动
2. 验证数据库用户名和密码
3. 确认数据库已创建
4. 检查防火墙设置

### Q4: Webhook 不触发

**解决方案**：
1. 检查 Webhook URL 是否正确
2. 查看服务器日志
3. 测试 Webhook 连通性：`curl http://your-server:5001/webhook/test`

## 📚 更多资源

- [项目文档](../README.md)
- [安全配置指南](SECURITY_FIXES.md)
- [Webhook 安全指南](WEBHOOK_SECURITY_GUIDE.md)
- [FAQ](../docs/faq.md)
