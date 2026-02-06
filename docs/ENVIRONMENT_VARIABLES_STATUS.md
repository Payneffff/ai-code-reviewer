# 环境变量实现状态说明

本文档详细说明了 `.env.dist` 中定义的所有环境变量的当前实现状态。

最后更新：2026-02-05

## 📊 总览

| 类别         | 总数   | 已实现 | 未实现 | 实现率  |
| ------------ | ------ | ------ | ------ | ------- |
| 基础服务配置 | 3      | 2      | 1      | 67%     |
| LLM 配置     | 15     | 12     | 3      | 80%     |
| 代码审查配置 | 8      | 4      | 4      | 50%     |
| 功能开关     | 2      | 2      | 0      | 100%    |
| 安全配置     | 8      | 5      | 3      | 63%     |
| Git 平台配置 | 9      | 7      | 2      | 78%     |
| 数据库配置   | 7      | 7      | 0      | 100%    |
| 队列配置     | 6      | 6      | 0      | 100%    |
| 前端配置     | 3      | 3      | 0      | 100%    |
| 消息推送配置 | 8      | 8      | 0      | 100%    |
| 日志配置     | 4      | 4      | 0      | 100%    |
| 定时任务配置 | 1      | 1      | 0      | 100%    |
| 性能配置     | 2      | 2      | 0      | 100%    |
| 调试配置     | 2      | 0      | 2      | 0%      |
| **总计**     | **80** | **63** | **17** | **79%** |

---

## ✅ 已实现的环境变量

### 📡 基础服务配置

| 变量名        | 实现位置                           | 说明                 |
| ------------- | ---------------------------------- | -------------------- |
| `SERVER_PORT` | [api.py:603](../api.py#L603)       | API 服务端口         |
| `UI_PORT`     | [server.py:388](../server.py#L388) | Dashboard 服务端口   |
| `TZ`          | ⚠️ **未实现**                      | 时区设置（未来规划） |

### 🤖 LLM 配置

| 变量名                  | 实现位置                                                    | 说明                                      |
| ----------------------- | ----------------------------------------------------------- | ----------------------------------------- |
| `LLM_PROVIDER`          | [src/llm/factory.py](../src/llm/factory.py)                 | LLM 提供商选择                            |
| `OLLAMA_API_BASE_URL`   | [src/llm/client/ollama.py](../src/llm/client/ollama.py)     | Ollama API 地址                           |
| `OLLAMA_API_MODEL`      | ⚠️ **未实现**                                               | Ollama 模型名称（代码中使用默认值）       |
| `DEEPSEEK_API_KEY`      | [src/llm/client/deepseek.py](../src/llm/client/deepseek.py) | DeepSeek API Key                          |
| `DEEPSEEK_API_BASE_URL` | [src/llm/client/deepseek.py](../src/llm/client/deepseek.py) | DeepSeek API 地址                         |
| `DEEPSEEK_API_MODEL`    | [src/llm/client/deepseek.py](../src/llm/client/deepseek.py) | DeepSeek 模型名称                         |
| `OPENAI_API_KEY`        | [src/llm/client/openai.py](../src/llm/client/openai.py)     | OpenAI API Key                            |
| `OPENAI_API_BASE_URL`   | [src/llm/client/openai.py](../src/llm/client/openai.py)     | OpenAI API 地址                           |
| `OPENAI_API_MODEL`      | [src/llm/client/openai.py](../src/llm/client/openai.py)     | OpenAI 模型名称                           |
| `QWEN_API_KEY`          | ⚠️ **未实现**                                               | 通义千问 API Key（客户端已实现但未集成）  |
| `QWEN_API_BASE_URL`     | ⚠️ **未实现**                                               | 通义千问 API 地址（客户端已实现但未集成） |
| `QWEN_API_MODEL`        | ⚠️ **未实现**                                               | 通义千问模型名称（客户端已实现但未集成）  |

### 🔍 代码审查配置

| 变量名                      | 实现位置                                                    | 说明                       |
| --------------------------- | ----------------------------------------------------------- | -------------------------- |
| `REVIEW_STYLE`              | [src/utils/code_reviewer.py](../src/utils/code_reviewer.py) | 审查风格                   |
| `REVIEW_MAX_TOKENS`         | [src/utils/code_reviewer.py](../src/utils/code_reviewer.py) | 最大 Token 数              |
| `SUPPORTED_EXTENSIONS`      | [src/queue/worker.py](../src/queue/worker.py)               | 支持的文件扩展名           |
| `ENABLE_LANGUAGE_DETECTION` | ⚠️ **未实现**                                               | 语言自动检测（未来功能）   |
| `ENABLE_DETAILED_REVIEW`    | ⚠️ **未实现**                                               | 详细审查模式（未来功能）   |
| `REVIEW_DIMENSIONS`         | ⚠️ **未实现**                                               | 审查维度（未来功能）       |
| `MIN_ISSUE_PRIORITY`        | ⚠️ **未实现**                                               | 问题优先级过滤（未来功能） |

### ⚙️ 功能开关

| 变量名                                         | 实现位置                                      | 说明               |
| ---------------------------------------------- | --------------------------------------------- | ------------------ |
| `PUSH_REVIEW_ENABLED`                          | [api.py:48](../api.py#L48)                    | 启用 Push 事件审查 |
| `MERGE_REVIEW_ONLY_PROTECTED_BRANCHES_ENABLED` | [src/queue/worker.py](../src/queue/worker.py) | 仅审查受保护分支   |

### 🔐 安全配置

| 变量名                  | 实现位置                                | 说明                                         |
| ----------------------- | --------------------------------------- | -------------------------------------------- |
| `ENABLE_TOKEN_MASKING`  | [src/utils/log.py](../src/utils/log.py) | Token 脱敏显示                               |
| `GITHUB_WEBHOOK_SECRET` | [api.py:408](../api.py#L408)            | GitHub Webhook 密钥                          |
| `GITLAB_WEBHOOK_SECRET` | [api.py:427](../api.py#L427)            | GitLab Webhook 密钥                          |
| `GITEA_WEBHOOK_SECRET`  | ⚠️ **未实现**                           | Gitea Webhook 密钥（配置已定义，功能已实现） |
| `SSL_VERIFY`            | ⚠️ **未实现**                           | SSL 证书验证（未来功能）                     |
| `WEBHOOK_IP_WHITELIST`  | [api.py:35-40](../api.py#L35-L40)       | IP 白名单 ✅ **新增**                        |
| `MAX_REQUEST_SIZE`      | [api.py:33](../api.py#L33)              | 请求大小限制 ✅ **新增**                     |

### 🌐 Git 平台配置

| 变量名                      | 实现位置                                                        | 说明                         |
| --------------------------- | --------------------------------------------------------------- | ---------------------------- |
| `GITLAB_URL`                | [api.py:480](../api.py#L480)                                    | GitLab 实例地址              |
| `GITLAB_ACCESS_TOKEN`       | [api.py:495](../api.py#L495)                                    | GitLab Access Token          |
| `GITHUB_URL`                | [api.py:451](../api.py#L451)                                    | GitHub 实例地址              |
| `GITHUB_ACCESS_TOKEN`       | [api.py:446](../api.py#L446)                                    | GitHub Access Token          |
| `GITEA_URL`                 | [api.py:538](../api.py#L538)                                    | Gitea 实例地址               |
| `GITEA_ACCESS_TOKEN`        | [api.py:531](../api.py#L531)                                    | Gitea Access Token           |
| `GITEA_USE_ISSUE_MODE`      | [src/gitea/webhook_handler.py](../src/gitea/webhook_handler.py) | Gitea Issue 模式             |
| `GITEA_REVIEW_ISSUE_LABELS` | ⚠️ **未实现**                                                   | Gitea Issue 标签（未来功能） |

### 💾 数据库配置

| 变量名           | 实现位置                                              | 说明              |
| ---------------- | ----------------------------------------------------- | ----------------- |
| `DATABASE_TYPE`  | [src/database/factory.py](../src/database/factory.py) | 数据库类型        |
| `MYSQL_HOST`     | [src/database/factory.py](../src/database/factory.py) | MySQL 主机地址    |
| `MYSQL_PORT`     | [src/database/factory.py](../src/database/factory.py) | MySQL 端口        |
| `MYSQL_USERNAME` | [src/database/factory.py](../src/database/factory.py) | MySQL 用户名      |
| `MYSQL_PASSWORD` | [src/database/factory.py](../src/database/factory.py) | MySQL 密码        |
| `MYSQL_DATABASE` | [src/database/factory.py](../src/database/factory.py) | MySQL 数据库名    |
| `SQLITE_DB_PATH` | [src/database/factory.py](../src/database/factory.py) | SQLite 数据库路径 |

### 📬 队列配置

| 变量名           | 实现位置                                           | 说明             |
| ---------------- | -------------------------------------------------- | ---------------- |
| `QUEUE_DRIVER`   | [src/utils/queue.py:11](../src/utils/queue.py#L11) | 队列驱动模式     |
| `REDIS_HOST`     | [src/utils/queue.py:23](../src/utils/queue.py#L23) | Redis 主机地址   |
| `REDIS_PORT`     | [src/utils/queue.py:24](../src/utils/queue.py#L24) | Redis 端口       |
| `REDIS_PASSWORD` | [src/utils/queue.py:25](../src/utils/queue.py#L25) | Redis 密码       |
| `REDIS_DB`       | [src/utils/queue.py:26](../src/utils/queue.py#L26) | Redis 数据库编号 |

### 🎨 前端配置

| 变量名               | 实现位置                         | 说明             |
| -------------------- | -------------------------------- | ---------------- |
| `DASHBOARD_USER`     | [server.py:57](../server.py#L57) | Dashboard 用户名 |
| `DASHBOARD_PASSWORD` | [server.py:58](../server.py#L58) | Dashboard 密码   |

### 📢 消息推送配置

| 变量名                  | 实现位置                                                              | 说明                 |
| ----------------------- | --------------------------------------------------------------------- | -------------------- |
| `DINGTALK_ENABLED`      | [src/utils/messaging/dingtalk.py](../src/utils/messaging/dingtalk.py) | 启用钉钉推送         |
| `DINGTALK_WEBHOOK_URL`  | [src/utils/messaging/dingtalk.py](../src/utils/messaging/dingtalk.py) | 钉钉 Webhook URL     |
| `WECOM_ENABLED`         | [src/utils/messaging/wecom.py](../src/utils/messaging/wecom.py)       | 启用企业微信推送     |
| `WECOM_WEBHOOK_URL`     | [src/utils/messaging/wecom.py](../src/utils/messaging/wecom.py)       | 企业微信 Webhook URL |
| `FEISHU_ENABLED`        | [src/utils/messaging/feishu.py](../src/utils/messaging/feishu.py)     | 启用飞书推送         |
| `FEISHU_WEBHOOK_URL`    | [src/utils/messaging/feishu.py](../src/utils/messaging/feishu.py)     | 飞书 Webhook URL     |
| `EXTRA_WEBHOOK_ENABLED` | [src/utils/messaging/webhook.py](../src/utils/messaging/webhook.py)   | 启用自定义 Webhook   |
| `EXTRA_WEBHOOK_URL`     | [src/utils/messaging/webhook.py](../src/utils/messaging/webhook.py)   | 自定义 Webhook URL   |

### 📝 日志配置

| 变量名             | 实现位置                                       | 说明                           |
| ------------------ | ---------------------------------------------- | ------------------------------ |
| `LOG_LEVEL`        | [src/utils/log.py:29](../src/utils/log.py#L29) | 日志级别                       |
| `LOG_FILE`         | [src/utils/log.py:19](../src/utils/log.py#L19) | 日志文件路径                   |
| `LOG_MAX_BYTES`    | [src/utils/log.py:26](../src/utils/log.py#L26) | 日志文件最大大小 ✅ **已优化** |
| `LOG_BACKUP_COUNT` | [src/utils/log.py:27](../src/utils/log.py#L27) | 日志文件保留数量 ✅ **已优化** |

### ⏰ 定时任务配置

| 变量名                      | 实现位置                     | 说明         |
| --------------------------- | ---------------------------- | ------------ |
| `REPORT_CRONTAB_EXPRESSION` | [api.py:292](../api.py#L292) | 日报发送时间 |

### ⚡ 性能配置

| 变量名                   | 实现位置                                    | 说明              |
| ------------------------ | ------------------------------------------- | ----------------- |
| `MAX_CONCURRENT_REVIEWS` | [src/utils/queue.py](../src/utils/queue.py) | 最大并发审查数量  |
| `REQUEST_TIMEOUT`        | [src/utils/queue.py](../src/utils/queue.py) | HTTP 请求超时时间 |

---

## ❌ 未实现的环境变量（未来规划）

### 🔧 调试配置

| 变量名    | 状态   | 计划                             |
| --------- | ------ | -------------------------------- |
| `DEBUG`   | 未实现 | 计划在 v2.0 版本实现详细调试模式 |
| `PROFILE` | 未实现 | 计划在 v2.0 版本实现性能分析功能 |

### 🔍 代码审查高级功能

| 变量名                      | 状态   | 计划                               |
| --------------------------- | ------ | ---------------------------------- |
| `ENABLE_LANGUAGE_DETECTION` | 未实现 | 计划在 v1.5 版本实现自动语言检测   |
| `ENABLE_DETAILED_REVIEW`    | 未实现 | 计划在 v1.5 版本实现详细审查模式   |
| `REVIEW_DIMENSIONS`         | 未实现 | 计划在 v1.5 版本实现自定义审查维度 |
| `MIN_ISSUE_PRIORITY`        | 未实现 | 计划在 v1.5 版本实现问题优先级过滤 |

### 🔐 安全配置（未实现）

| 变量名                 | 状态     | 计划                                  |
| ---------------------- | -------- | ------------------------------------- |
| `SSL_VERIFY`           | 未实现   | 计划在 v1.4 版本实现 SSL 证书验证开关 |
| `GITEA_WEBHOOK_SECRET` | 部分实现 | 已有功能，待文档更新                  |

### 🤖 LLM 配置（未集成）

| 变量名              | 状态         | 计划                           |
| ------------------- | ------------ | ------------------------------ |
| `OLLAMA_API_MODEL`  | 未实现       | 计划在 v1.4 版本支持自定义模型 |
| `QWEN_API_KEY`      | 客户端已实现 | 计划在 v1.4 版本集成到工厂类   |
| `QWEN_API_BASE_URL` | 客户端已实现 | 计划在 v1.4 版本集成到工厂类   |
| `QWEN_API_MODEL`    | 客户端已实现 | 计划在 v1.4 版本集成到工厂类   |

### 🌐 Git 平台配置（未实现）

| 变量名                      | 状态   | 计划                                  |
| --------------------------- | ------ | ------------------------------------- |
| `GITEA_REVIEW_ISSUE_LABELS` | 未实现 | 计划在 v1.4 版本实现 Issue 标签自定义 |

### 🔍 代码审查高级功能

| 变量名                      | 状态   | 计划                               |
| --------------------------- | ------ | ---------------------------------- |
| `ENABLE_LANGUAGE_DETECTION` | 未实现 | 计划在 v1.5 版本实现自动语言检测   |
| `ENABLE_DETAILED_REVIEW`    | 未实现 | 计划在 v1.5 版本实现详细审查模式   |
| `REVIEW_DIMENSIONS`         | 未实现 | 计划在 v1.5 版本实现自定义审查维度 |
| `MIN_ISSUE_PRIORITY`        | 未实现 | 计划在 v1.5 版本实现问题优先级过滤 |

### 🔐 安全配置（未实现）

| 变量名                 | 状态        | 计划                                                 |
| ---------------------- | ----------- | ---------------------------------------------------- |
| `ENABLE_TOKEN_MASKING` | ⚠️ 部分实现 | `mask_sensitive_data()` 函数已实现但未集成到日志系统 |
| `SSL_VERIFY`           | 未实现      | 计划在 v1.4 版本实现 SSL 证书验证开关                |
| `GITEA_WEBHOOK_SECRET` | 部分实现    | 已有功能，待文档更新                                 |

### 📡 基础服务配置（未实现）

| 变量名 | 状态   | 计划                         |
| ------ | ------ | ---------------------------- |
| `TZ`   | 未实现 | 计划在 v1.4 版本实现时区设置 |

---

## 🎯 最近更新

### 2026-02-05

**新增功能**：

- ✅ 实现 `WEBHOOK_IP_WHITELIST` - IP 白名单功能
  - 支持精确 IP 匹配和 CIDR 范围
  - 应用于所有 Webhook 端点
  - 实现位置：[src/utils/security.py](../src/utils/security.py#L309)

- ✅ 实现 `MAX_REQUEST_SIZE` - 请求大小限制
  - 防止大文件攻击
  - 配置 Flask `MAX_CONTENT_LENGTH`
  - 应用于 API 和 UI 服务

- ✅ 实现 `MAX_FILE_SIZE` - 文件大小限制
  - 用于静态文件服务
  - 从环境变量读取，默认 50MB
  - 实现位置：[server.py:374](../server.py#L374)

**优化改进**：

- ✅ `LOG_MAX_BYTES` 和 `LOG_BACKUP_COUNT` 已从硬编码改为环境变量读取
- ✅ 添加 IP 白名单检查函数 `check_ip_whitelist()`
- ✅ 添加请求大小检查函数 `is_request_size_allowed()`

---

## 📝 说明

1. **已实现**：环境变量已在代码中被使用，配置生效
2. **未实现**：环境变量定义在 `.env.dist` 中，但代码中未使用或未完全实现
3. **预留配置**：为未来功能预留的配置项，当前版本不使用
4. **部分实现**：功能已实现但配置项未被使用，或配置项已定义但功能未完全实现

---

## 🔗 相关文档

- [配置指南](CONFIGURATION_GUIDE.md)
- [安全配置指南](SECURITY_FIXES.md)
- [常见问题](faq.md)
