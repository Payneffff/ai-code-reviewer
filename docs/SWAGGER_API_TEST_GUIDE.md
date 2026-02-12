# Swagger API 测试指南

## 概述

AI Code Reviewer 提供 Swagger UI (OpenAPI) 用于交互式 API 测试。启动服务后，访问以下地址：

- **Swagger UI**: http://localhost:5001/docs
- **ReDoc**: http://localhost:5001/redoc

## 快速开始

### 1. 启动服务

```bash
# 确保已安装依赖（使用 uv）
uv sync

# 启动服务（端口 5001）
uv run python main.py
```

### 2. 访问 Swagger UI

浏览器打开：http://localhost:5001/docs

## 认证流程

大多数 API 端点需要 JWT Token 认证。

### Step 1: 登录获取 Token

1. 在 Swagger UI 中找到 `/api/auth/login` 端点
2. 点击 "Try it out"
3. 输入请求体：
```json
{
  "username": "admin",
  "password": "admin"
}
```
4. 点击 "Execute"
5. 从响应中复制 `access_token`

### Step 2: 设置 Token

1. 点击页面右上角的 **"Authorize"** 按钮
2. 在弹出对话框中输入：`Bearer YOUR_ACCESS_TOKEN`
   - 格式：`Bearer ` + 你的token
   - 示例：`Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`
3. 点击 "Authorize"
4. 点击 "Close"

现在所有需要认证的请求都会自动携带 Token。

## API 测试用例

### 认证模块 (`/api/auth`)

#### 1. 用户登录 ✅

**端点**: `POST /api/auth/login`

**请求体**:
```json
{
  "username": "admin",
  "password": "admin"
}
```

**预期响应** (200 OK):
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "username": "admin",
    "role": "admin",
    "user_id": 0
  },
  "status": "success",
  "message": "登录成功"
}
```

**测试场景**:
- ✅ 正确的用户名和密码
- ❌ 错误的密码 (应返回 401)
- ❌ 不存在的用户 (应返回 401)

#### 2. 获取当前用户信息

**端点**: `GET /api/auth/me`

**Headers**: `Authorization: Bearer YOUR_TOKEN`

**预期响应** (200 OK):
```json
{
  "data": {
    "id": 0,
    "username": "admin",
    "role": "admin",
    ...
  },
  "status": "success",
  "message": "获取成功"
}
```

---

### 项目管理 (`/api/projects`)

#### 1. 获取项目列表

**端点**: `GET /api/projects`

**查询参数**:
- `page`: 页码 (默认: 1)
- `page_size`: 每页大小 (默认: 20, 最大: 100)
- `search`: 搜索关键词

**示例**: `/api/projects?page=1&page_size=10&search=test`

**预期响应**:
```json
{
  "data": [...],
  "status": "success",
  "message": "查询成功",
  "total": 100,
  "page": 1,
  "page_size": 10
}
```

#### 2. 获取项目详情

**端点**: `GET /api/projects/{project_id}`

**示例**: `/api/projects/1`

**预期响应** (200 OK):
```json
{
  "data": {
    "id": 1,
    "name": "test-project",
    "url": "https://gitlab.example.com/test-project",
    ...
  },
  "status": "success",
  "message": "查询成功"
}
```

**测试场景**:
- ✅ 存在的项目 ID
- ❌ 不存在的项目 ID (应返回 404)

#### 3. 更新项目配置

**端点**: `PUT /api/projects/{project_id}/config`

**请求体**:
```json
{
  "language": "Python",
  "architecture": "Microservices",
  "custom_system_prompt": "你是一个代码审查专家...",
  "custom_user_prompt": "请重点检查...",
  "use_custom_prompt": true
}
```

**预期响应** (200 OK):
```json
{
  "data": {
    "message": "项目配置更新成功",
    "project": {...}
  },
  "status": "success",
  "message": "更新成功"
}
```

---

### 审查记录 (`/api/review`)

#### 1. 获取审查日志

**端点**: `GET /api/review/logs`

**查询参数**:
- `type`: 审查类型 (`push` | `mr` | `file`)
- `page`: 页码
- `page_size`: 每页大小
- `authors`: 作者列表 (逗号分隔)
- `project_names`: 项目名称列表 (逗号分隔)
- `status`: 状态 (`pending` | `processed`)

**示例**: `/api/review/logs?type=push&page=1&page_size=20`

**预期响应**:
```json
{
  "data": [...],
  "status": "success",
  "message": "查询成功",
  "total": 500,
  "page": 1,
  "page_size": 20,
  "total_pages": 25,
  "average_score": 7.5
}
```

#### 2. 获取审查统计

**端点**: `GET /api/review/stats`

**查询参数**:
- `type`: 审查类型 (`push` | `mr`)
- `authors`: 作者筛选
- `project_names`: 项目筛选

**示例**: `/api/review/stats?type=push`

**预期响应**:
```json
{
  "data": {
    "project_counts": [...],
    "project_scores": [...],
    "author_counts": [...],
    "author_scores": [...]
  },
  "status": "success",
  "message": "查询成功"
}
```

#### 3. 获取审查趋势

**端点**: `GET /api/review/trends`

**查询参数**:
- `days`: 天数 (默认: 30)
- `interval`: 时间间隔 (`daily` | `weekly`)

**示例**: `/api/review/trends?days=30&interval=daily`

**预期响应**:
```json
{
  "data": {
    "dates": [...],
    "scores": [...]
  },
  "status": "success",
  "message": "查询成功"
}
```

---

### 文件审查 (`/api/projects/{project_id}`)

#### 1. 获取项目分支列表

**端点**: `GET /api/projects/{project_id}/branches`

**示例**: `/api/projects/1/branches`

**预期响应**:
```json
{
  "data": {
    "branches": ["main", "develop", "feature/*"]
  },
  "status": "success",
  "message": "获取成功"
}
```

#### 2. 审查文件

**端点**: `POST /api/projects/{project_id}/review/file`

**请求体**:
```json
{
  "branch": "main",
  "file_paths": [
    "src/test.py",
    "src/utils.py"
  ]
}
```

**预期响应** (200 OK):
```json
{
  "data": {
    "results": [...]
  },
  "status": "success",
  "message": "审查完成"
}
```

---

### 设置管理 (`/api/settings`)

#### 1. 获取通知配置

**端点**: `GET /api/settings/notification`

**预期响应**:
```json
{
  "data": {
    "dingtalk": {
      "enabled": false,
      "webhook_url": "",
      "webhook_urls": {}
    },
    "wecom": {
      "enabled": false,
      "webhook_url": "",
      "webhook_urls": {}
    },
    "feishu": {
      "enabled": false,
      "webhook_url": "",
      "webhook_urls": {}
    }
  },
  "status": "success",
  "message": "获取成功"
}
```

#### 2. 测试通知发送

**端点**: `POST /api/settings/notification/test`

**请求体**:
```json
{
  "platform": "dingtalk",
  "webhook_url": "https://oapi.dingtalk.com/robot/send...",
  "msg_type": "text",
  "title": "测试消息"
}
```

---

### Webhook 端点

#### 1. 测试 Webhook 端点

**端点**: `GET/POST /webhook/test`

**说明**: 用于测试 Webhook 配置是否正确

**预期响应**:
```json
{
  "data": {
    "message": "Webhook 端点正常工作",
    "remote_addr": "127.0.0.1",
    "timestamp": "2026-02-12T10:30:00"
  },
  "status": "success",
  "message": "测试成功"
}
```

---

## 响应格式说明

### 成功响应

所有成功响应遵循统一格式：

```json
{
  "data": <any>,        // 响应数据
  "status": "success",   // 固定值
  "message": "操作成功"  // 操作描述
}
```

### 分页响应

分页接口额外包含：

```json
{
  "data": [...],
  "status": "success",
  "message": "查询成功",
  "total": 100,        // 总记录数
  "page": 1,           // 当前页码
  "page_size": 20       // 每页大小
}
```

### 错误响应

```json
{
  "data": null,
  "status": "fail",
  "message": "错误描述",
  "error_code": "ERROR_CODE"
}
```

---

## 测试检查清单

### 认证模块

- [ ] 正确的登录凭证
- [ ] 错误的密码
- [ ] 不存在的用户
- [ ] 获取当前用户信息
- [ ] Token 过期处理

### 项目管理

- [ ] 获取项目列表
- [ ] 项目分页
- [ ] 项目搜索
- [ ] 获取项目详情
- [ ] 更新项目配置
- [ ] 权限检查

### 审查记录

- [ ] Push 类型日志
- [ ] MR 类型日志
- [ ] File 类型日志
- [ ] 筛选条件 (authors, projects, status)
- [ ] 分页功能
- [ ] 统计数据
- [ ] 趋势数据

### 文件审查

- [ ] 获取分支列表
- [ ] 获取文件树
- [ ] 审查单个文件
- [ ] 审查多个文件
- [ ] 获取审查历史

### 设置管理

- [ ] 获取通知配置
- [ ] 测试通知发送
- [ ] 获取时区配置

---

## 常见问题

### Q: 如何处理 401 Unauthorized?

**A**: Token 已过期或无效，需要重新登录：
1. 调用 `/api/auth/login` 获取新 Token
2. 更新 Swagger UI 的 Authorization 设置

### Q: 如何测试需要项目 ID 的接口?

**A**:
1. 先调用 `/api/projects` 获取项目列表
2. 从响应中选择一个有效的 `project_id`
3. 使用该 ID 进行后续测试

### Q: 分页参数如何工作?

**A**:
- `page`: 页码，从 1 开始
- `page_size`: 每页记录数，默认 20，最大 100
- 示例：`page=2&page_size=10` 表示获取第 2 页，每页 10 条记录

### Q: 如何模拟 Webhook 事件?

**A**: 使用 `/webhook/test` 端点进行连通性测试，或使用 curl/postman 向 `/review/webhook` 发送真实 Webhook payload。

---

## 高级测试场景

### 压力测试

使用 Apache Bench 或 wrk 进行简单压力测试：

```bash
# 安装 Apache Bench
# Ubuntu: sudo apt-get install apache2-utils
# macOS: 内置

# 测试登录接口（1000 请求，100 并发）
ab -n 1000 -c 100 -p login_payload.json -T application/json \
   http://localhost:5001/api/auth/login
```

### 性能测试

使用 pytest 的执行时间测量：

```bash
# 安装 pytest-benchmark（使用 uv）
uv add --dev pytest-benchmark

# 运行性能测试
uv run pytest tests/test_api_performance.py --benchmark-only
```

---

## 自动化测试脚本

### Python 测试脚本

```python
# scripts/swagger_api_test.py
import requests
import json

BASE_URL = "http://localhost:5001"

def test_full_workflow():
    """测试完整工作流"""

    # 1. 登录
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "admin",
        "password": "admin"
    })
    assert response.status_code == 200
    token = response.json()["data"]["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    # 2. 获取项目列表
    response = requests.get(f"{BASE_URL}/api/projects", headers=headers)
    assert response.status_code == 200
    projects = response.json()["data"]

    # 3. 获取审查日志
    response = requests.get(
        f"{BASE_URL}/api/review/logs?type=push",
        headers=headers
    )
    assert response.status_code == 200

    # 4. 获取统计
    response = requests.get(
        f"{BASE_URL}/api/review/stats?type=push",
        headers=headers
    )
    assert response.status_code == 200

    print("✅ 所有测试通过!")

if __name__ == "__main__":
    test_full_workflow()
```

### cURL 测试脚本

```bash
#!/bin/bash
# scripts/test_api.sh

BASE_URL="http://localhost:5001"

# 1. 登录
echo "测试登录..."
TOKEN=$(curl -s -X POST "$BASE_URL/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}' \
  | jq -r '.data.access_token')

echo "Token: $TOKEN"

# 2. 获取项目列表
echo "获取项目列表..."
curl -s -X GET "$BASE_URL/api/projects?page=1&page_size=10" \
  -H "Authorization: Bearer $TOKEN" \
  | jq '.'

# 3. 获取审查日志
echo "获取审查日志..."
curl -s -X GET "$BASE_URL/api/review/logs?type=push" \
  -H "Authorization: Bearer $TOKEN" \
  | jq '.status'

echo "✅ 测试完成"
```

---

## 最佳实践

1. **使用环境变量**: 将 BASE_URL、凭证等存储为环境变量
2. **保存常用 Token**: 测试期间保存 Token，避免重复登录
3. **使用 jq 解析 JSON**: `jq` 工具可以方便地提取 JSON 字段
4. **检查响应格式**: 每次测试都验证 `status` 和 `data` 字段
5. **测试边界条件**: 包括空列表、无效ID、超大分页等

---

## 相关链接

- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Swagger UI 文档](https://swagger.io/tools/swagger-ui/)
- [OpenAPI 规范](https://spec.openapis.org/oas/latest.html)
- [pytest 文档](https://docs.pytest.org/)
