# 用户管理系统使用指南

## 概述

用户管理系统提供完整的用户认证、权限管理和数据隔离功能。

**核心特性**：
- ✅ 用户自动注册（基于 GitLab 提交记录）
- ✅ 密码管理（bcrypt 加密，默认密码 123456）
- ✅ 角色权限（admin/user）
- ✅ 数据权限隔离（普通用户只能看自己项目的数据）
- ✅ 用户管理（禁用、启用、重置密码）

## 快速开始

### 1. 首次登录

**使用配置文件管理员登录**：
```bash
# 默认账号
用户名: admin
密码: admin

# 或使用环境变量配置的账号
DASHBOARD_USER=your_username
DASHBOARD_PASSWORD=your_password
```

### 2. 用户自动注册

当用户提交代码后，系统会自动注册用户并关联项目：

```bash
# Webhook 触发 → 自动创建用户 → 关联项目
# 默认密码: 123456
# 默认角色: user
```

### 3. 普通用户登录

```bash
# 使用 GitLab username 登录
用户名: <GitLab 用户名>
密码: 123456  # 首次登录使用默认密码

# 建议首次登录后立即修改密码
```

## API 接口

### 认证相关

#### 用户登录
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "zhangsan",
  "password": "123456"
}

Response:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "username": "zhangsan",
  "role": "user",
  "user_id": 1
}
```

#### 获取当前用户信息
```http
GET /api/auth/me
Authorization: Bearer <token>

Response:
{
  "id": 1,
  "username": "zhangsan",
  "full_name": "张三",
  "email": "zhangsan@example.com",
  "role": "user",
  "is_active": true,
  "created_at": 1738889600,
  "last_login_at": 1738890000
}
```

### 用户管理（仅管理员）

#### 获取用户列表
```http
GET /api/users?page=1&page_size=20&include_inactive=false
Authorization: Bearer <admin_token>

Response:
{
  "data": [...],
  "total": 10,
  "page": 1,
  "page_size": 20
}
```

#### 禁用用户
```http
PUT /api/users/{user_id}/disable
Authorization: Bearer <admin_token>

Response:
{
  "success": true,
  "message": "用户已禁用"
}
```

#### 启用用户
```http
PUT /api/users/{user_id}/enable
Authorization: Bearer <admin_token>

Response:
{
  "success": true,
  "message": "用户已启用"
}
```

#### 重置用户密码
```http
PUT /api/users/{user_id}/reset-password
Authorization: Bearer <admin_token>

Response:
{
  "success": true,
  "message": "密码已重置为默认密码：123456"
}
```

### 用户个人操作

#### 修改自己的密码
```http
PUT /api/users/me/password
Authorization: Bearer <token>
Content-Type: application/json

{
  "old_password": "123456",
  "new_password": "new_password_123"
}

Response:
{
  "success": true,
  "message": "密码修改成功"
}
```

#### 获取我的项目列表
```http
GET /api/users/me/projects
Authorization: Bearer <token>

Response:
{
  "data": [
    {
      "id": 1,
      "name": "my-project",
      "url": "https://gitlab.example.com/group/project",
      "access_level": 30
    }
  ],
  "total": 1
}
```

## 数据权限隔离

### 权限规则

1. **管理员 (admin)**
   - 可访问所有项目和数据
   - 可管理用户（禁用、启用、重置密码）
   - 不可禁用自己

2. **普通用户 (user)**
   - 只能访问自己关联的项目
   - 只能查看自己项目相关的审查记录
   - 可修改自己的密码

### 项目关联方式

用户通过以下方式自动关联项目：

1. **提交记录**（主要方式）
   - 用户在项目中提交代码
   - Webhook 触发自动注册和关联

2. **GitLab 成员**（可选）
   - 需配置 `GITLAB_ACCESS_TOKEN`
   - 同步真实的 GitLab 项目成员权限

## 测试流程

### 1. 测试用户自动注册

```bash
# 1. 配置并启动服务
python main.py

# 2. 配置 GitLab Webhook
URL: http://your-server:5001/review/webhook

# 3. 在 GitLab 项目中提交代码
git commit --allow-empty -m "Test commit"
git push

# 4. 检查数据库（SQLite）
sqlite3 data/data.db
> SELECT * FROM users;
> SELECT * FROM project_members;
```

### 2. 测试登录

```bash
# 使用 curl 测试登录
curl -X POST http://localhost:5001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'

# 或使用自动注册的用户
curl -X POST http://localhost:5001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "<gitlab_username>", "password": "123456"}'
```

### 3. 测试数据权限隔离

```bash
# 1. 使用普通用户 Token 获取审查日志
TOKEN="<user_token>"
curl -X GET "http://localhost:5001/api/review/logs?type=mr&page=1&page_size=20" \
  -H "Authorization: Bearer $TOKEN"

# 2. 验证只返回用户关联项目的数据
```

## 管理员操作

### 创建管理员用户

方法 1：使用配置文件（已有）
```bash
# .env
DASHBOARD_USER=admin
DASHBOARD_PASSWORD=admin
```

方法 2：数据库直接插入
```sql
-- SQLite
INSERT INTO users (username, password_hash, role, is_active, created_at, updated_at)
VALUES ('admin', '$2b$12$...', 'admin', 1, strftime('%s', 'now'), strftime('%s', 'now'));

-- MySQL
INSERT INTO users (username, password_hash, role, is_active, created_at, updated_at)
VALUES ('admin', '$2b$12$...', 'admin', 1, UNIX_TIMESTAMP(), UNIX_TIMESTAMP());
```

**密码哈希生成**：
```python
import bcrypt
password = "your_password"
hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
print(hash)
```

## 数据库表结构

### users 表

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    email VARCHAR(255),
    avatar_url VARCHAR(500),
    role VARCHAR(20) DEFAULT 'user',
    is_active BOOLEAN DEFAULT 1,
    created_at INTEGER DEFAULT 0,
    updated_at INTEGER DEFAULT 0,
    last_login_at INTEGER
);
```

### project_members 表

```sql
CREATE TABLE project_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    username VARCHAR(100) NOT NULL,
    access_level INTEGER DEFAULT 30,
    source VARCHAR(20) DEFAULT 'commit',
    synced_at INTEGER DEFAULT 0,
    UNIQUE(project_id, user_id),
    FOREIGN KEY (project_id) REFERENCES projects(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

## 常见问题

### Q: 忘记管理员密码怎么办？

**A**: 使用配置文件管理员登录，然后重置密码：
```bash
# 设置环境变量管理员
export DASHBOARD_USER=admin
export DASHBOARD_PASSWORD=admin
python main.py

# 登录后修改数据库用户密码
```

### Q: 如何查看用户有哪些项目权限？

**A**:
```sql
SELECT pm.*, p.name as project_name
FROM project_members pm
JOIN projects p ON pm.project_id = p.id
WHERE pm.user_id = <user_id>;
```

### Q: 如何手动给用户分配项目权限？

**A**:
```sql
INSERT INTO project_members (project_id, user_id, username, access_level, source, synced_at)
VALUES (<project_id>, <user_id>, '<username>', 30, 'manual', strftime('%s', 'now'));
```

### Q: 配置文件用户和数据库用户的区别？

**A**:
- **配置文件用户**: user_id=0，无法被禁用，无法修改密码，向后兼容
- **数据库用户**: user_id>0，完整功能支持，推荐使用

## 安全建议

1. **修改默认密码**
   - 首次登录后立即修改默认密码
   - 使用强密码（至少 8 位，包含大小写字母、数字）

2. **保护管理员账号**
   - 不要公开管理员账号和密码
   - 定期更换管理员密码

3. **配置 JWT 密钥**
   ```bash
   # 生成随机密钥
   python -c "import secrets; print(secrets.token_urlsafe(32))"

   # 配置到 .env
   JWT_SECRET_KEY=<生成的密钥>
   ```

4. **启用 HTTPS**
   - 生产环境必须使用 HTTPS
   - 保护 Token 不被窃取

---

**更新时间**: 2025-02-07
**版本**: v2.1
