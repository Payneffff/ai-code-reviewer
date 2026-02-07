# 数据库表结构文档

**版本**: v10.10
**数据库支持**: SQLite / MySQL
**文档更新时间**: 2025-02-07

---

## 📋 目录

- [表概览](#表概览)
- [核心业务表](#核心业务表)
  - [projects](#1-projects---项目信息表)
  - [mr_review_log](#2-mr_review_log---mr审查记录表)
  - [push_review_log](#3-push_review_log---push审查记录表)
  - [file_review_log](#4-file_review_log---文件审查记录表)
- [用户权限表](#用户权限表)
  - [users](#5-users---用户表)
  - [project_members](#6-project_members---项目成员关系表)
- [对话审查表](#对话审查表)
  - [chat_review_sessions](#7-chat_review_sessions---对话审查会话表)
  - [chat_review_messages](#8-chat_review_messages---对话审查消息表)
- [智能审查表](#智能审查表)
  - [review_issues](#9-review_issues---审查问题表)
  - [false_positive_rules](#10-false_positive_rules---误报规则表)
- [索引说明](#索引说明)
- [数据库迁移](#数据库迁移)

---

## 表概览

| 表名 | 说明 | 关联表 | 主要用途 |
|------|------|--------|----------|
| `projects` | 项目信息 | 无 | 存储项目基本信息和配置 |
| `mr_review_log` | MR 审查记录 | projects | 存储 GitLab MR 审查结果 |
| `push_review_log` | Push 审查记录 | projects | 存储 Push 事件审查结果 |
| `file_review_log` | 文件审查记录 | projects | 存储手动文件审查结果 |
| `users` | 用户信息 | 无 | 存储用户账户和认证信息 |
| `project_members` | 项目成员 | projects, users | 存储用户-项目关联关系 |
| `chat_review_sessions` | 对话会话 | projects | 存储对话审查会话信息 |
| `chat_review_messages` | 对话消息 | chat_review_sessions | 存储对话消息历史 |
| `review_issues` | 审查问题 | mr_review_log | 存储智能分类的审查问题 |
| `false_positive_rules` | 误报规则 | projects | 存储误报屏蔽规则 |

---

## 核心业务表

### 1. projects - 项目信息表

存储 GitLab/GitHub/Gitea 项目的基本信息和配置。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 项目内部 ID |
| `name` | VARCHAR(255) | NOT NULL, UNIQUE | - | 项目名称（唯一标识） |
| `url` | VARCHAR(500) | NULL | - | 项目 URL |
| `description` | TEXT | NULL | - | 项目描述 |
| `avatar_url` | VARCHAR(500) | NULL | - | 项目头像 URL |
| `namespace` | VARCHAR(255) | NULL | - | 命名空间（组/用户） |
| `created_at` | BIGINT | NULL | 0 | 创建时间戳（Unix 秒） |
| `updated_at` | BIGINT | NULL | 0 | 更新时间戳（Unix 秒） |
| `last_activity_at` | BIGINT | NULL | 0 | 最后活动时间戳 |
| `repository_url` | VARCHAR(500) | NULL | - | Git 仓库 URL |
| `default_branch` | VARCHAR(100) | NULL | - | 默认分支（如 main） |
| `developers` | TEXT | NULL | - | 开发者列表（JSON 数组） |
| `stats` | TEXT | NULL | - | 项目统计信息（JSON） |
| `language` | VARCHAR(100) | NULL | - | 主要编程语言 |
| `architecture` | VARCHAR(100) | NULL | - | 架构类型（微服务/Monorepo等） |
| `gitlab_project_id` | INT | NULL | - | GitLab 项目 ID（数字 ID） |
| `custom_system_prompt` | TEXT | NULL | - | 自定义系统提示词 |
| `custom_user_prompt` | TEXT | NULL | - | 自定义用户提示词 |
| `use_custom_prompt` | TINYINT(1) | NULL | 0 | 是否启用自定义提示词 |

#### 索引

```sql
CREATE INDEX idx_name ON projects(name);
CREATE INDEX idx_namespace ON projects(namespace);
```

#### 示例数据

```json
{
  "id": 1,
  "name": "awesome-project",
  "url": "https://gitlab.com/group/awesome-project",
  "namespace": "group",
  "default_branch": "main",
  "language": "Python",
  "architecture": "Microservices",
  "developers": ["alice", "bob", "charlie"]
}
```

---

### 2. mr_review_log - MR 审查记录表

存储 GitLab Merge Request (MR) 的代码审查结果。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 审查记录 ID |
| `project_name` | VARCHAR(255) | NOT NULL | - | 项目名称 |
| `author` | VARCHAR(100) | NOT NULL | - | 提交者用户名 |
| `source_branch` | VARCHAR(255) | NULL | - | 源分支 |
| `target_branch` | VARCHAR(255) | NULL | - | 目标分支 |
| `updated_at` | BIGINT | NOT NULL | - | MR 更新时间戳（Unix 秒） |
| `commit_messages` | TEXT | NULL | - | 提交信息 |
| `score` | INT | NULL | - | 审查分数（0-100） |
| `url` | VARCHAR(500) | NULL | - | MR 链接 |
| `review_result` | TEXT | NULL | - | 审查结果内容（Markdown） |
| `additions` | INT | NULL | 0 | 新增行数 |
| `deletions` | INT | NULL | 0 | 删除行数 |
| `status` | VARCHAR(50) | NULL | 'pending' | 处理状态 |
| `processed_by` | VARCHAR(100) | NULL | - | 处理人 |
| `processed_at` | BIGINT | NULL | - | 处理时间戳 |
| `process_note` | TEXT | NULL | - | 处理备注 |

#### 索引

```sql
CREATE INDEX idx_mr_updated ON mr_review_log(updated_at DESC);
CREATE INDEX idx_mr_project ON mr_review_log(project_name);
```

#### 字段说明

- **score**: 0-100 分，100 表示完美代码质量
- **status**: 可选值 `pending`（待处理）、`processing`（处理中）、`completed`（已完成）、`failed`（失败）
- **additions/deletions**: 代码变更行数统计

---

### 3. push_review_log - Push 审查记录表

存储 Push 事件的代码审查结果。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 审查记录 ID |
| `project_name` | VARCHAR(255) | NOT NULL | - | 项目名称 |
| `author` | VARCHAR(100) | NOT NULL | - | 提交者用户名 |
| `branch` | VARCHAR(255) | NULL | - | 分支名称 |
| `updated_at` | BIGINT | NOT NULL | - | Push 时间戳（Unix 秒） |
| `commit_messages` | TEXT | NULL | - | 提交信息 |
| `score` | INT | NULL | - | 审查分数（0-100） |
| `review_result` | TEXT | NULL | - | 审查结果内容（Markdown） |
| `additions` | INT | NULL | 0 | 新增行数 |
| `deletions` | INT | NULL | 0 | 删除行数 |
| `url` | VARCHAR(500) | NULL | - | Commit/MR 链接 |
| `status` | VARCHAR(50) | NULL | 'pending' | 处理状态 |
| `processed_by` | VARCHAR(100) | NULL | - | 处理人 |
| `processed_at` | BIGINT | NULL | - | 处理时间戳 |
| `process_note` | TEXT | NULL | - | 处理备注 |

#### 索引

```sql
CREATE INDEX idx_push_updated ON push_review_log(updated_at DESC);
CREATE INDEX idx_push_project ON push_review_log(project_name);
```

---

### 4. file_review_log - 文件审查记录表

存储用户手动提交的文件审查结果。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 审查记录 ID |
| `project_id` | INT | NOT NULL, FK | - | 项目 ID |
| `project_name` | VARCHAR(255) | NOT NULL | - | 项目名称（冗余字段） |
| `user_id` | VARCHAR(100) | NOT NULL | - | 用户 ID（用户名） |
| `branch` | VARCHAR(255) | NOT NULL | - | 分支名称 |
| `file_paths` | TEXT | NOT NULL | - | 文件路径列表（JSON 数组） |
| `review_result` | TEXT | NULL | - | 审查结果内容（Markdown） |
| `score` | REAL | NULL | - | 审查分数（0-100） |
| `file_count` | INT | NULL | 1 | 审查的文件数量 |
| `additions` | INT | NULL | 0 | 新增行数 |
| `deletions` | INT | NULL | 0 | 删除行数 |
| `created_at` | BIGINT | NOT NULL | CURRENT_TIMESTAMP | 创建时间戳 |
| `status` | VARCHAR(50) | NULL | 'pending' | 处理状态 |
| `processed_by` | VARCHAR(100) | NULL | - | 处理人 |
| `processed_at` | BIGINT | NULL | - | 处理时间戳 |
| `process_note` | TEXT | NULL | - | 处理备注 |

#### 外键

```sql
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
```

#### 索引

```sql
CREATE INDEX idx_file_review_project ON file_review_log(project_id);
CREATE INDEX idx_file_review_created ON file_review_log(created_at DESC);
CREATE INDEX idx_file_review_user ON file_review_log(user_id);
```

#### file_paths 字段示例

```json
["src/main.py", "src/utils/helper.py", "tests/test_main.py"]
```

---

## 用户权限表

### 5. users - 用户表

存储系统用户账户信息（从 GitLab Webhook 自动注册）。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 用户内部 ID |
| `username` | VARCHAR(100) | UNIQUE, NOT NULL | - | GitLab 用户名（唯一） |
| `password_hash` | VARCHAR(255) | NOT NULL | - | 密码哈希（bcrypt） |
| `full_name` | VARCHAR(100) | NULL | - | 用户全名 |
| `email` | VARCHAR(255) | NULL | - | 邮箱地址 |
| `avatar_url` | VARCHAR(500) | NULL | - | 头像 URL |
| `role` | VARCHAR(20) | NULL | 'user' | 角色：admin/user |
| `is_active` | TINYINT(1) | NULL | 1 | 是否启用（1=启用，0=禁用） |
| `created_at` | INT | NULL | 0 | 创建时间戳（Unix 秒） |
| `updated_at` | INT | NULL | 0 | 更新时间戳（Unix 秒） |
| `last_login_at` | INT | NULL | - | 最后登录时间戳 |

#### 索引

```sql
CREATE INDEX idx_username ON users(username);
CREATE INDEX idx_role ON users(role);
CREATE INDEX idx_is_active ON users(is_active);
CREATE INDEX idx_created_at ON users(created_at DESC);
```

#### 角色说明

- **admin**: 管理员，可以访问所有项目和用户管理功能
- **user**: 普通用户，只能访问关联的项目数据

#### 默认账户

系统首次启动时自动创建默认管理员：
- **用户名**: `admin`
- **密码**: `admin123`
- **角色**: `admin`

⚠️ **安全警告**: 生产环境请立即修改默认密码！

---

### 6. project_members - 项目成员关系表

存储用户与项目的关联关系，用于数据权限隔离。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 关联记录 ID |
| `project_id` | INT | NOT NULL, FK | - | 项目 ID |
| `user_id` | INT | NOT NULL, FK | - | 用户 ID |
| `username` | VARCHAR(100) | NOT NULL | - | 用户名（冗余字段，便于查询） |
| `access_level` | INT | NULL | 30 | GitLab 权限级别 |
| `source` | VARCHAR(20) | NULL | 'commit' | 来源：commit/gitlab/manual |
| `synced_at` | INT | NULL | 0 | 同步时间戳（Unix 秒） |

#### 外键和约束

```sql
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
UNIQUE KEY uniq_project_user (project_id, user_id)
```

#### 索引

```sql
CREATE INDEX idx_project ON project_members(project_id);
CREATE INDEX idx_user ON project_members(user_id);
```

#### access_level 说明（GitLab 权限级别）

| 值 | 级别 | 说明 |
|----|------|------|
| 10 | Guest | 访客 |
| 20 | Reporter | 报告者 |
| 30 | Developer | 开发者（默认） |
| 40 | Maintainer | 维护者 |
| 50 | Owner | 所有者 |

#### source 说明

- **commit**: 从 GitLab Commit Webhook 自动注册
- **gitlab**: 从 GitLab API 同步的成员列表
- **manual**: 管理员手动添加

---

## 对话审查表

### 7. chat_review_sessions - 对话审查会话表

存储对话式代码审查的会话信息。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 会话内部 ID |
| `session_id` | VARCHAR(100) | UNIQUE, NOT NULL | - | 会话 ID（UUID） |
| `project_id` | INT | NOT NULL, FK | - | 项目 ID |
| `user_id` | VARCHAR(100) | NOT NULL | - | 用户 ID |
| `branch` | VARCHAR(255) | NULL | - | 分支名称 |
| `title` | VARCHAR(255) | NULL | - | 会话标题 |
| `created_at` | BIGINT | NOT NULL | CURRENT_TIMESTAMP | 创建时间戳 |
| `updated_at` | BIGINT | NOT NULL | CURRENT_TIMESTAMP | 更新时间戳 |
| `message_count` | INT | NULL | 0 | 消息数量 |

#### 外键

```sql
FOREIGN KEY (project_id) REFERENCES projects(id)
```

#### 索引

```sql
CREATE INDEX idx_chat_sessions_project ON chat_review_sessions(project_id);
CREATE INDEX idx_chat_sessions_user ON chat_review_sessions(user_id);
```

---

### 8. chat_review_messages - 对话审查消息表

存储对话式代码审查的消息历史。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 消息内部 ID |
| `session_id` | VARCHAR(100) | NOT NULL, FK | - | 会话 ID |
| `role` | VARCHAR(20) | NOT NULL | - | 角色：user/assistant |
| `content` | TEXT | NOT NULL | - | 消息内容（Markdown） |
| `created_at` | BIGINT | NOT NULL | CURRENT_TIMESTAMP | 创建时间戳 |

#### 外键

```sql
FOREIGN KEY (session_id) REFERENCES chat_review_sessions(session_id)
```

#### 索引

```sql
CREATE INDEX idx_chat_messages_session ON chat_review_messages(session_id);
```

#### role 说明

- **user**: 用户发送的消息
- **assistant**: AI 助手回复的消息

---

## 智能审查表

### 9. review_issues - 审查问题表

存储智能分类和分级后的代码审查问题。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 问题内部 ID |
| `review_log_id` | INT | NOT NULL, FK | - | 关联的审查记录 ID |
| `issue_type` | VARCHAR(20) | NOT NULL | - | 问题类型 |
| `severity` | VARCHAR(10) | NOT NULL | - | 严重程度 |
| `rule_id` | VARCHAR(50) | NULL | - | 规则 ID |
| `title` | VARCHAR(200) | NULL | - | 问题标题 |
| `description` | TEXT | NULL | - | 问题描述 |
| `file_path` | VARCHAR(500) | NULL | - | 文件路径 |
| `line_number` | INT | NULL | - | 行号 |
| `suggestion` | TEXT | NULL | - | 修复建议 |
| `confidence` | DECIMAL(3,2) | NULL | - | 置信度（0.00-1.00） |
| `is_false_positive` | TINYINT(1) | NULL | 0 | 是否误报 |
| `created_at` | INT | NULL | 0 | 创建时间戳 |
| `updated_at` | INT | NULL | 0 | 更新时间戳 |

#### 外键

```sql
FOREIGN KEY (review_log_id) REFERENCES mr_review_log(id)
```

#### 索引

```sql
CREATE INDEX idx_review_log ON review_issues(review_log_id);
CREATE INDEX idx_type_severity ON review_issues(issue_type, severity);
```

#### issue_type 说明

| 类型 | 说明 | 示例 |
|------|------|------|
| `bug` | 潜在缺陷 | 空指针引用、资源泄漏 |
| `security` | 安全问题 | SQL 注入、XSS 漏洞 |
| `performance` | 性能问题 | N+1 查询、未优化的循环 |
| `code_smell` | 代码异味 | 重复代码、过长函数 |
| `style` | 代码风格 | 命名不规范、格式问题 |

#### severity 说明

| 级别 | 说明 | 建议处理 |
|------|------|----------|
| `critical` | 严重 | 必须立即修复 |
| `high` | 高 | 尽快修复 |
| `medium` | 中 | 应该修复 |
| `low` | 低 | 建议修复 |

---

### 10. false_positive_rules - 误报规则表

存储误报屏蔽规则，用于过滤特定模式的误报。

#### 表结构

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `id` | INT | PK, AUTO_INCREMENT | - | 规则内部 ID |
| `project_id` | INT | NULL, FK | - | 项目 ID（NULL 表示全局规则） |
| `rule_id` | VARCHAR(50) | NOT NULL | - | 规则 ID |
| `file_pattern` | VARCHAR(200) | NULL | - | 文件路径模式（正则） |
| `line_pattern` | VARCHAR(500) | NULL | - | 代码行模式（正则） |
| `created_by` | INT | NULL | - | 创建人用户 ID |
| `created_at` | INT | NULL | 0 | 创建时间戳 |

#### 外键

```sql
FOREIGN KEY (project_id) REFERENCES projects(id)
```

#### 索引

```sql
CREATE INDEX idx_project_rule ON false_positive_rules(project_id, rule_id);
```

#### 使用场景

```python
# 示例：屏蔽测试文件中的某个规则
{
  "project_id": 1,
  "rule_id": "unused-import",
  "file_pattern": ".*_test\\.py",
  "line_pattern": null
}

# 示例：屏蔽特定代码模式的警告
{
  "project_id": null,  # 全局规则
  "rule_id": "no-console",
  "file_pattern": null,
  "line_pattern": "console\\.error\\(.*'DEBUG'"
}
```

---

## 索引说明

### 索引命名规范

- `idx_<table>_<column>`: 单列索引
- `idx_<table>_<column1>_<column2>`: 复合索引
- `uniq_<table>_<column>`: 唯一索引

### 性能优化索引

| 表名 | 索引 | 用途 |
|------|------|------|
| `mr_review_log` | `idx_mr_updated` | 按时间倒序查询最新记录 |
| `mr_review_log` | `idx_mr_project` | 按项目过滤审查记录 |
| `push_review_log` | `idx_push_updated` | 按时间倒序查询最新记录 |
| `push_review_log` | `idx_push_project` | 按项目过滤审查记录 |
| `file_review_log` | `idx_file_review_project` | 按项目查询文件审查 |
| `file_review_log` | `idx_file_review_created` | 按创建时间倒序 |
| `file_review_log` | `idx_file_review_user` | 按用户查询审查历史 |
| `users` | `idx_users_is_active` | 查询激活用户 |
| `users` | `idx_users_created_at` | 按注册时间排序 |
| `projects` | `idx_projects_name` | 按项目名搜索 |
| `projects` | `idx_projects_namespace` | 按命名空间分组 |

---

## 数据库迁移

### 版本历史

| 版本 | 日期 | 主要变更 |
|------|------|----------|
| v10.0 | 2024-12-01 | 初始版本，基础审查表 |
| v10.5 | 2025-01-15 | 添加文件审查和对话审查 |
| v10.8 | 2025-01-30 | 添加用户权限系统 |
| v10.10 | 2025-02-07 | 添加智能审查分类和误报过滤 |

### 迁移脚本

#### SQLite 迁移

```sql
-- 添加 users 表（v10.8）
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT,
    email TEXT,
    avatar_url TEXT,
    role TEXT DEFAULT 'user',
    is_active BOOLEAN DEFAULT 1,
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    updated_at INTEGER DEFAULT (strftime('%s', 'now')),
    last_login_at INTEGER
);

-- 添加 project_members 表（v10.8）
CREATE TABLE IF NOT EXISTS project_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    username TEXT NOT NULL,
    access_level INTEGER DEFAULT 30,
    source TEXT DEFAULT 'commit',
    synced_at INTEGER DEFAULT (strftime('%s', 'now')),
    UNIQUE(project_id, user_id),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 添加智能审查表（v10.10）
CREATE TABLE IF NOT EXISTS review_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    review_log_id INTEGER NOT NULL,
    issue_type VARCHAR(20) NOT NULL,
    severity VARCHAR(10) NOT NULL,
    rule_id VARCHAR(50),
    title VARCHAR(200),
    description TEXT,
    file_path VARCHAR(500),
    line_number INTEGER,
    suggestion TEXT,
    confidence DECIMAL(3,2),
    is_false_positive BOOLEAN DEFAULT 0,
    created_at INTEGER DEFAULT 0,
    updated_at INTEGER DEFAULT 0,
    FOREIGN KEY (review_log_id) REFERENCES mr_review_log(id)
);

CREATE TABLE IF NOT EXISTS false_positive_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    rule_id VARCHAR(50) NOT NULL,
    file_pattern VARCHAR(200),
    line_pattern VARCHAR(500),
    created_by INTEGER,
    created_at INTEGER DEFAULT 0
);
```

#### MySQL 迁移

```sql
-- 添加 users 表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
    username VARCHAR(100) UNIQUE NOT NULL COMMENT 'GitLab 用户名（唯一）',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希（bcrypt）',
    full_name VARCHAR(100) COMMENT '全名',
    email VARCHAR(255) COMMENT '邮箱',
    avatar_url VARCHAR(500) COMMENT '头像 URL',
    role VARCHAR(20) DEFAULT 'user' COMMENT '角色：admin/user',
    is_active TINYINT(1) DEFAULT 1 COMMENT '是否启用（1=启用，0=禁用）',
    created_at INT DEFAULT 0 COMMENT '创建时间戳',
    updated_at INT DEFAULT 0 COMMENT '更新时间戳',
    last_login_at INT DEFAULT NULL COMMENT '最后登录时间',
    INDEX idx_username (username),
    INDEX idx_role (role),
    INDEX idx_is_active (is_active),
    INDEX idx_created_at (created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 添加 project_members 表
CREATE TABLE IF NOT EXISTS project_members (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
    project_id INT NOT NULL COMMENT '项目 ID',
    user_id INT NOT NULL COMMENT '用户 ID',
    username VARCHAR(100) NOT NULL COMMENT '用户名（冗余，便于查询）',
    access_level INT DEFAULT 30 COMMENT 'GitLab 权限级别（10/30/40/50）',
    source VARCHAR(20) DEFAULT 'commit' COMMENT '来源：commit/gitlab/manual',
    synced_at INT DEFAULT 0 COMMENT '同步时间戳',
    UNIQUE KEY uniq_project_user (project_id, user_id),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_project (project_id),
    INDEX idx_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目成员关系表';
```

---

## 附录

### 数据库选择

| 数据库 | 适用场景 | 优势 | 劣势 |
|--------|----------|------|------|
| **SQLite** | 开发环境、小型部署 | 零配置、单文件 | 并发写入受限 |
| **MySQL** | 生产环境、大规模部署 | 高并发、事务支持 | 需要单独部署 |

### 环境变量配置

```bash
# 数据库类型（sqlite/mysql）
DB_TYPE=mysql

# SQLite 配置
SQLITE_DB_PATH=data/data.db

# MySQL 配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=review_user
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=code_review
```

### 备份策略

#### SQLite 备份

```bash
# 完整备份
cp data/data.db data/data.db.backup.$(date +%Y%m%d)

# 使用 SQLite 导出
sqlite3 data/data.db .dump > backup.sql
```

#### MySQL 备份

```bash
# 完整备份
mysqldump -u root -p code_review > backup_$(date +%Y%m%d).sql

# 仅备份表结构
mysqldump -u root -p --no-data code_review > schema.sql

# 仅备份数据
mysqldump -u root -p --no-create-info code_review > data.sql
```

---

**文档维护**: 本文档应随数据库结构变更同步更新。

**问题反馈**: 如发现文档与实际结构不符，请提交 Issue。
