# 测试指南

## 快速开始

```bash
# 安装测试依赖
uv sync --group test

# 运行所有测试
uv run pytest tests/ -v

# 带覆盖率报告
uv run pytest tests/ --cov=src --cov-report=html
```

---

## 后端测试

### 测试命令

```bash
# 所有测试
uv run pytest tests/ -v

# 特定文件
uv run pytest tests/test_database.py -v

# 特定测试类
uv run pytest tests/test_api_routes.py::TestAuthAPI -v

# 带覆盖率
uv run pytest tests/ --cov=src --cov-report=html
```

### 测试结构

```
tests/
├── conftest.py                 # pytest 配置
├── test_database.py            # 数据库测试
├── test_service.py             # 服务层测试
├── test_rule_service.py        # 智能策略系统: 规则服务
├── test_strategy_engine.py     # 智能策略系统: 策略引擎
├── test_e2e_strategy.py       # 智能策略系统: 端到端
└── test_utils_*.py             # 工具类测试
```

---

## 前端测试

```bash
cd web

# 运行测试
npm test

# 覆盖率
npm run test:coverage

# 监听模式
npm test -- --watch
```

---

## Swagger API 测试

启动服务后访问:
- **Swagger UI**: http://localhost:5001/docs
- **ReDoc**: http://localhost:5001/redoc

### 认证流程

```bash
# 1. 登录获取 Token
POST /api/auth/login
{
  "username": "admin",
  "password": "admin"
}

# 2. 设置 Authorization
# 点击 "Authorize" 按钮，输入: Bearer YOUR_ACCESS_TOKEN
```

---

## 测试最佳实践

### 测试命名

```python
# ✅ 清晰的命名
def test_login_success_with_valid_credentials():
    pass

def test_login_wrong_password():
    pass
```

### 使用 Fixtures

```python
@pytest.fixture
def auth_token(client):
    response = client.post("/api/auth/login", json={
        "username": "admin",
        "password": "admin"
    })
    return response.json()["data"]["access_token"]
```

### Mock 外部依赖

```python
@pytest.fixture
def mock_llm_client():
    class MockLLM:
        def chat(self, messages):
            return "Mock response"
    return MockLLM()
```

---

**最后更新**: 2026-02-26
