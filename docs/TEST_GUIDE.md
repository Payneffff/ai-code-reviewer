# 测试指南

---

## 快速开始

```bash
# 安装依赖
uv sync --group test

# 运行所有测试
uv run pytest tests/ -v

# 带覆盖率
uv run pytest tests/ --cov=src --cov-report=html
```

---

## 后端测试

### 运行测试

```bash
# 所有测试
pytest tests/ -v

# 特定文件
pytest tests/test_database.py -v

# 特定测试类
pytest tests/test_api_routes.py::TestAuthAPI -v

# 带覆盖率
pytest tests/ --cov=src --cov-report=html
```

### 测试结构

```
tests/
├── conftest.py                 # pytest 配置
├── test_database.py            # 数据库测试
├── test_service.py             # 服务层测试
├── test_rule_service.py        # Phase 2: 规则服务
├── test_strategy_engine.py     # Phase 2: 策略引擎
├── test_e2e_phase2.py          # Phase 2: 端到端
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

### 访问地址

启动服务后访问:
- Swagger UI: http://localhost:5001/docs
- ReDoc: http://localhost:5001/redoc

### 认证流程

```bash
# 1. 登录获取 Token
POST /api/auth/login
{
  "username": "admin",
  "password": "admin"
}

# 2. 设置 Authorization
# 点击 "Authorize" 按钮，输入:
Bearer YOUR_ACCESS_TOKEN
```

### 测试清单

**认证模块**
- [ ] POST `/api/auth/login` - 登录
- [ ] GET `/api/auth/me` - 获取当前用户

**项目管理**
- [ ] GET `/api/projects` - 项目列表
- [ ] GET `/api/projects/{id}` - 项目详情
- [ ] PUT `/api/projects/{id}/config` - 更新配置

**审查记录**
- [ ] GET `/api/review/logs` - 审查日志
- [ ] GET `/api/review/stats` - 统计数据
- [ ] GET `/api/review/trends` - 趋势分析

**文件审查**
- [ ] GET `/api/projects/{id}/branches` - 分支列表
- [ ] POST `/api/projects/{id}/review/file` - 审查文件

---

## 持续集成

### GitHub Actions 示例

```yaml
name: 测试

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: 安装 uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
      - name: 安装依赖
        run: uv sync --group test
      - name: 运行测试
        run: uv run pytest tests/ -v --cov=src
```

---

## 测试最佳实践

### 1. 测试命名

```python
# ✅ 清晰的命名
def test_login_success_with_valid_credentials():
    pass

def test_login_wrong_password():
    pass
```

### 2. 使用 Fixtures

```python
@pytest.fixture
def auth_token(client):
    response = client.post("/api/auth/login", json={
        "username": "admin",
        "password": "admin"
    })
    return response.json()["data"]["access_token"]
```

### 3. Mock 外部依赖

```python
@pytest.fixture
def mock_llm_client():
    class MockLLM:
        def chat(self, messages):
            return "Mock response"
    return MockLLM()
```

---

## 常见问题

### Q: 如何跳过某些测试?

```python
@pytest.mark.skip(reason="暂未实现")
def test_feature_not_ready():
    pass
```

### Q: 如何测试需要数据库的接口?

```python
def test_with_temp_db(temp_db_file):
    # temp_db_file 会自动清理
    pass
```

---

## 相关资源

- [pytest 文档](https://docs.pytest.org/)
- [FastAPI 测试](https://fastapi.tiangolo.com/tutorial/testing/)
- [Vitest 文档](https://vitest.dev/)

---

**最后更新**: 2026-02-26
