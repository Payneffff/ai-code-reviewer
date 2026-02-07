# SQLite 和 MySQL 数据库实现一致性报告

生成时间：2026-02-07

## 概述

本报告对比了 `src/database/sqlite_impl.py` 和 `src/database/mysql_impl.py` 两个数据库实现的功能一致性。

## 结论

✅ **两个实现在代码层面完全一致**

- 表结构定义一致
- API 方法完全一致
- 字段定义一致
- 功能行为一致

## 详细对比

### 1. 表结构对比

两个实现都包含以下 10 个表：

| 表名 | 说明 | 状态 |
|-----|------|------|
| `users` | 用户表 | ✅ 一致 |
| `project_members` | 项目成员表 | ✅ 一致 |
| `projects` | 项目信息表 | ✅ 一致 |
| `mr_review_log` | MR 审查记录表 | ✅ 一致 |
| `push_review_log` | Push 审查记录表 | ✅ 一致 |
| `file_review_log` | 文件审查记录表 | ✅ 一致 |
| `chat_review_sessions` | 对话会话表 | ✅ 一致 |
| `chat_review_messages` | 对话消息表 | ✅ 一致 |
| `review_issues` | 审查问题表 | ✅ 一致 |
| `false_positive_rules` | 误报规则表 | ✅ 一致 |

### 2. 字段一致性

所有表的关键字段完全一致：

#### users 表（11 个字段）
- id, username, password_hash, full_name, email, avatar_url
- role, is_active, created_at, updated_at, last_login_at

#### project_members 表（6 个字段）
- id, project_id, user_id, username, access_level, created_at

#### chat_review_sessions 表（9 个字段）
- id, session_id, project_id, user_id, branch, title
- created_at, updated_at, message_count

#### chat_review_messages 表（5 个字段）
- id, session_id, role, content, created_at

#### review_issues 表（14 个字段）
- id, review_log_id, issue_type, severity, rule_id, title
- description, file_path, line_number, suggestion, confidence
- is_false_positive, created_at, updated_at

#### false_positive_rules 表（7 个字段）
- id, project_id, rule_id, file_pattern, line_pattern
- created_by, created_at

### 3. API 方法一致性

两个实现都完整实现了 `BaseDatabase` 抽象基类定义的 **43 个抽象方法**：

#### MR/Push 审查相关
- `insert_mr_review_log()` - 插入 MR 审查记录
- `get_mr_review_logs()` - 查询 MR 审查记录
- `insert_push_review_log()` - 插入 Push 审查记录
- `get_push_review_logs()` - 查询 Push 审查记录

#### 文件审查相关
- `insert_file_review_log()` - 插入文件审查记录
- `get_file_review_logs()` - 查询文件审查记录

#### 对话审查相关
- `insert_chat_session()` - 插入对话会话
- `get_chat_session()` - 获取对话会话
- `get_chat_sessions()` - 查询对话会话列表
- `update_chat_session()` - 更新对话会话
- `delete_chat_session()` - 删除对话会话
- `insert_chat_message()` - 插入对话消息
- `get_chat_messages()` - 获取对话消息

#### 问题管理相关（Phase 1）
- `insert_review_issues()` - 批量插入审查问题
- `get_review_issues()` - 查询审查问题
- `insert_false_positive_rule()` - 插入误报规则
- `get_false_positive_rules()` - 查询误报规则
- `mark_false_positive()` - 标记误报

#### 项目管理相关
- `insert_project()` - 插入项目
- `get_project()` - 获取项目
- `get_project_by_name()` - 根据名称获取项目
- `list_projects()` - 查询项目列表
- `update_project()` - 更新项目
- `get_project_stats()` - 获取项目统计
- `batch_get_project_stats()` - 批量获取项目统计

#### 用户管理相关
- `create_user()` - 创建用户
- `get_user_by_id()` - 根据 ID 获取用户
- `get_user_by_username()` - 根据用户名获取用户
- `get_all_users()` - 获取所有用户
- `update_user_password()` - 更新用户密码
- `update_user_login_time()` - 更新登录时间
- `toggle_user_active()` - 切换用户状态

#### 项目成员相关
- `add_project_member()` - 添加项目成员
- `get_project_members()` - 获取项目成员
- `update_project_member_access()` - 更新成员权限
- `check_project_membership()` - 检查成员权限
- `get_user_projects()` - 获取用户的项目列表
- `get_accessible_project_ids()` - 获取可访问的项目 ID

#### 其他
- `init_db()` - 初始化数据库
- `init_chat_review_db()` - 初始化对话审查表
- `get_review_log_detail()` - 获取审查日志详情
- `update_review_log_status()` - 更新审查日志状态
- `test_connection()` - 测试连接

### 4. 数据类型映射

SQLite 和 MySQL 的数据类型正确映射：

| SQLite | MySQL | 说明 |
|--------|-------|------|
| `INTEGER` | `INT` / `BIGINT` | 整数 |
| `TEXT` | `VARCHAR(n)` / `TEXT` | 字符串 |
| `BOOLEAN` | `TINYINT(1)` | 布尔值 |
| `DECIMAL(3,2)` | `DECIMAL(3,2)` | 小数 |
| `AUTOINCREMENT` | `AUTO_INCREMENT` | 自增 |

### 5. 索引一致性

两个实现都创建了相同的索引：

#### users 表
- `idx_username` (username)
- `idx_role` (role)
- `idx_is_active` (is_active)
- `idx_created_at` (created_at DESC)

#### project_members 表
- `idx_project_member` (project_id, user_id)

#### review_issues 表
- `idx_review_log` (review_log_id)
- `idx_type_severity` (issue_type, severity)

#### false_positive_rules 表
- `idx_project_rule` (project_id, rule_id)

## 已修复的问题

### 1. MySQL 缺少 Phase 1 表（已修复 ✅）

**问题**：MySQL 实现缺少 `review_issues` 和 `false_positive_rules` 表

**修复**：在 `src/database/mysql_impl.py` 的 `init_db()` 函数中添加了这两个表的创建语句（第 254-290 行）

**影响**：修复后，对话审查和文件审查功能不再报错

## 注意事项

### 数据库迁移

现有数据库可能缺少新增的字段。如果遇到字段不存在的错误，需要：

**方案 1：删除重建数据库**
```bash
rm data/data.db  # SQLite
# 或者在 MySQL 中 DROP DATABASE
```

**方案 2：添加缺失字段**
```sql
-- SQLite
ALTER TABLE projects ADD COLUMN language TEXT;
ALTER TABLE projects ADD COLUMN architecture TEXT;
ALTER TABLE projects ADD COLUMN custom_system_prompt TEXT;
ALTER TABLE projects ADD COLUMN custom_user_prompt TEXT;
ALTER TABLE projects ADD COLUMN use_custom_prompt BOOLEAN DEFAULT 0;

-- MySQL
ALTER TABLE projects ADD COLUMN language VARCHAR(100);
ALTER TABLE projects ADD COLUMN architecture VARCHAR(100);
ALTER TABLE projects ADD COLUMN custom_system_prompt TEXT;
ALTER TABLE projects ADD COLUMN custom_user_prompt TEXT;
ALTER TABLE projects ADD COLUMN use_custom_prompt TINYINT(1) DEFAULT 0;
```

### MySQL 连接问题

如果遇到 MySQL 连接被拒绝的错误，检查：
1. 用户名和密码是否正确
2. 用户权限是否足够
3. 主机访问权限配置

```python
# 正确的初始化方式
mysql_db = MySQLDatabase(
    host='192.168.10.10',
    port=4405,
    username='root',      # 注意是 username 不是 user
    password='123456',
    database='ai_code_review'
)
```

## 总结

两个数据库实现在以下方面完全一致：

✅ 表结构定义
✅ 字段名称和类型
✅ API 方法签名
✅ 功能行为
✅ 索引和约束

这确保了应用可以在 SQLite 和 MySQL 之间无缝切换，只需要通过环境变量 `DB_TYPE` 配置即可。

---

**报告生成者**：Claude Code
**验证时间**：2026-02-07
**状态**：✅ 通过
