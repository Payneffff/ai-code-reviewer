# 测试指南

## 目录

- [快速开始](#快速开始)
- [后端测试](#后端测试)
- [前端测试](#前端测试)
- [Swagger API 测试](#swagger-api-测试)
- [持续集成](#持续集成)

---

## 快速开始

### 环境准备

```bash
# 1. 安装后端依赖（使用 uv）
uv sync --group test

# 2. 安装前端依赖
cd web
npm install

# 3. 配置环境变量
cp config/.env.dist config/.env
# 编辑 config/.env 设置必要配置
```

### 一键运行所有测试

```bash
# 使用测试运行脚本（推荐）
uv run python scripts/run_tests.py

# 或直接使用 pytest
uv run pytest tests/ -v
```

---

## 后端测试

### 运行后端单元测试

```bash
# 运行所有后端测试
pytest tests/ -v

# 运行特定测试文件
pytest tests/test_api_routes.py -v

# 运行特定测试类
pytest tests/test_api_routes.py::TestAuthAPI -v

# 运行特定测试用例
pytest tests/test_api_routes.py::TestAuthAPI::test_login_success -v

# 带覆盖率报告
pytest tests/ --cov=src --cov-report=html --cov-report=term
```

### 测试覆盖率

```bash
# 生成 HTML 覆盖率报告
pytest tests/ --cov=src --cov-report=html

# 查看报告
# 报告生成在 htmlcov/index.html
```

### 后端测试结构

```
tests/
├── conftest.py                 # pytest 配置和 fixtures
├── test_api_routes.py          # API 路由集成测试
├── test_routes_review.py       # 审查路由测试
├── test_database.py            # 数据库测试（含 Phase 2）
├── test_llm_factory.py         # LLM 工厂测试
├── test_service.py             # 服务层测试
├── test_rule_service.py        # Phase 2: 规则服务测试
├── test_strategy_engine.py     # Phase 2: 策略引擎测试
├── test_webhook_strategy_integration.py  # Phase 2: Webhook 集成测试
├── test_code_reviewer_integration.py     # Phase 2: 代码审查器集成测试
├── test_e2e_phase2.py          # Phase 2: 端到端测试
└── test_utils_*.py             # 工具类测试
```

### 主要测试类别

#### 1. API 路由测试

**文件**: `tests/test_api_routes.py`

**测试内容**:
- 认证 API (`/api/auth`)
- 项目管理 API (`/api/projects`)
- 审查记录 API (`/api/review`)
- 文件审查 API (`/api/file_review`)
- 设置 API (`/api/settings`)
- 统一响应格式

**示例**:
```bash
pytest tests/test_api_routes.py::TestAuthAPI -v
pytest tests/test_api_routes.py::TestProjectsAPI -v
pytest tests/test_api_routes.py::TestReviewAPI -v
```

#### 2. 数据库测试

**文件**: `tests/test_database.py`

**测试内容**:
- SQLite/MySQL 工厂模式
- 数据库连接和初始化
- CRUD 操作
- 事务处理

#### 3. LLM 测试

**文件**: `tests/test_llm_factory.py`

**测试内容**:
- LLM 客户端工厂
- 各提供商客户端创建
- 聊天接口
- 流式输出

#### 4. Phase 2 规则服务测试

**文件**: `tests/test_rule_service.py`

**测试内容**:
- 获取活动规则（全局 + 项目）
- 文件模式匹配
- 关键词触发检测
- Jinja2 模板渲染
- 规则优先级排序

**运行测试**:
```bash
pytest tests/test_rule_service.py -v
```

#### 5. Phase 2 策略引擎测试

**文件**: `tests/test_strategy_engine.py`

**测试内容**:
- MR 类型自动检测
- 策略匹配逻辑
- 触发条件解析
- 默认策略返回
- Webhook 事件集成

**运行测试**:
```bash
pytest tests/test_strategy_engine.py -v
```

#### 6. Phase 2 端到端测试

**文件**: `tests/test_e2e_phase2.py`

**测试内容**:
- 完整的 Hotfix 工作流
- Feature 开发工作流
- 小改动快速审查
- 多规则优先级排序
- 全局和项目规则合并

**运行测试**:
```bash
pytest tests/test_e2e_phase2.py -v
```

---

## 前端测试

### 运行前端测试

```bash
cd web

# 运行所有测试
npm test

# 运行带 UI 的测试（交互式）
npm run test:ui

# 运行覆盖率测试
npm run test:coverage

# 监听模式（文件变更时自动重新运行）
npm test -- --watch
```

### 前端测试结构

```
web/src/tests/
├── setup.js                   # Vitest 测试环境设置
├── api.test.js                # API 模块测试
└── components.test.js         # 组件测试示例
```

### 主要测试类别

#### 1. API 模块测试

**文件**: `web/src/tests/api.test.js`

**测试内容**:
- GET/POST/PUT/DELETE 请求
- 认证 Store
- 响应格式验证
- 错误处理

#### 2. 组件测试

**文件**: `web/src/tests/components.test.js`

**测试内容**:
- 组件渲染
- Props 传递
- 事件处理
- 用户交互

#### 3. 工具函数测试

测试格式化、验证等工具函数的正确性。

---

## Swagger API 测试

### 访问 Swagger UI

1. **启动服务**:
   ```bash
   python main.py
   ```

2. **访问 Swagger UI**:
   - URL: http://localhost:5001/docs
   - ReDoc: http://localhost:5001/redoc

3. **配置认证**:
   - 点击 "Authorize" 按钮
   - 输入: `Bearer YOUR_TOKEN`
   - 先调用 `/api/auth/login` 获取 token

### API 测试清单

#### 认证模块

- [ ] POST `/api/auth/login` - 正确凭证
- [ ] POST `/api/auth/login` - 错误密码
- [ ] GET `/api/auth/me` - 获取当前用户
- [ ] Token 过期处理

#### 项目管理

- [ ] GET `/api/projects` - 项目列表
- [ ] GET `/api/projects` - 分页查询
- [ ] GET `/api/projects` - 搜索功能
- [ ] GET `/api/projects/{id}` - 项目详情
- [ ] PUT `/api/projects/{id}/config` - 更新配置

#### 审查记录

- [ ] GET `/api/review/logs` - Push 日志
- [ ] GET `/api/review/logs` - MR 日志
- [ ] GET `/api/review/logs` - 筛选条件
- [ ] GET `/api/review/stats` - 统计数据
- [ ] GET `/api/review/trends` - 趋势分析

#### 文件审查

- [ ] GET `/api/projects/{id}/branches` - 分支列表
- [ ] GET `/api/projects/{id}/filetree` - 文件树
- [ ] POST `/api/projects/{id}/review/file` - 审查文件
- [ ] GET `/api/projects/{id}/file-review/logs` - 审查历史

#### 设置管理

- [ ] GET `/api/settings/notification` - 通知配置
- [ ] POST `/api/settings/notification/test` - 测试通知
- [ ] GET `/api/settings/timezone` - 时区配置

### 详细的 Swagger API 测试指南

请参考: [docs/SWAGGER_API_TEST_GUIDE.md](docs/SWAGGER_API_TEST_GUIDE.md)

---

## 持续集成

### GitHub Actions 配置

创建 `.github/workflows/test.yml`:

```yaml
name: 测试

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  backend-tests:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: 设置 Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'

    - name: 安装 uv
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "$HOME/.local/bin" >> $GITHUB_PATH

    - name: 安装依赖
      run: |
        uv sync --group test

    - name: 运行后端测试
      run: |
        uv run pytest tests/ -v --tb=short
        uv run pytest tests/ --cov=src --cov-report=xml

    - name: 上传覆盖率
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml

  frontend-tests:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: 设置 Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'

    - name: 安装依赖
      working-directory: ./web
      run: npm ci

    - name: 运行前端测试
      working-directory: ./web
      run: npm test

    - name: 上传覆盖率
      uses: codecov/codecov-action@v3
      with:
        directory: ./web/coverage
```

### 本地 Pre-commit Hook

创建 `.git/hooks/pre-commit`:

```bash
#!/bin/bash

# 运行后端测试
echo "运行后端测试..."
pytest tests/ -q

if [ $? -ne 0 ]; then
    echo "❌ 后端测试失败"
    exit 1
fi

# 运行前端测试
echo "运行前端测试..."
cd web && npm test

if [ $? -ne 0 ]; then
    echo "❌ 前端测试失败"
    exit 1
fi

echo "✅ 所有测试通过"
```

---

## 测试最佳实践

### 1. 测试命名

使用清晰的描述性名称：

```python
def test_login_success_with_valid_credentials():
    """好的命名"""
    pass

def test_login_wrong_password():
    """清晰的意图"""
    pass
```

### 2. 测试隔离

每个测试应该独立运行：

```python
class TestUserAPI:
    def test_create_user(self):
        # 不依赖其他测试的状态
        user_data = {"username": "test_user"}
        # ...
```

### 3. 使用 Fixtures

复用测试数据和配置：

```python
@pytest.fixture
def auth_token(client):
    """复用的认证 fixture"""
    response = client.post("/api/auth/login", json={
        "username": "admin",
        "password": "admin"
    })
    return response.json()["data"]["access_token"]
```

### 4. Mock 外部依赖

避免真实的 LLM 调用：

```python
@pytest.fixture
def mock_llm_client():
    """Mock LLM 客户端"""
    class MockLLM:
        def chat(self, messages):
            return "Mock response"
    return MockLLM()
```

### 5. 测试边界条件

测试错误输入和边界情况：

```python
def test_get_project_with_invalid_id():
    """测试无效项目 ID"""
    response = client.get("/api/projects/-1")
    assert response.status_code in [400, 404]

def test_get_project_with_huge_page_size():
    """测试超大分页"""
    response = client.get("/api/projects?page_size=10000")
    assert response.status_code == 400
```

### 6. 断言明确

使用有意义的断言消息：

```python
assert response.status_code == 200, "登录应该返回 200"
assert "access_token" in data, "响应应该包含 access_token"
```

---

## 调试测试

### 使用 pdb 调试

```bash
# 运行测试时进入调试器
pytest --pdb tests/test_api_routes.py::TestAuthAPI::test_login_success
```

### 只运行失败的测试

```bash
# 运行上次失败的测试
pytest --lf

# 先运行失败测试，再运行其他测试
pytest --ff
```

### 详细输出

```bash
# 显示详细输出
pytest -v -s

# 显示本地变量
pytest --showlocals
```

---

## 常见问题

### Q: 如何跳过某些测试?

**A**: 使用 pytest.mark:
```python
@pytest.mark.skip(reason="暂未实现")
def test_feature_not_ready():
    pass

@pytest.mark.skipif(sys.version_info < (3, 8), reason="需要 Python 3.8+")
def test_new_feature():
    pass
```

### Q: 如何测试需要数据库的接口?

**A**: 使用 `temp_db_file` fixture:
```python
def test_with_temp_db(temp_db_file):
    """使用临时数据库文件"""
    # temp_db_file 会自动清理
    pass
```

### Q: 如何模拟 LLM 响应?

**A**: 使用 `mock_llm_response` fixture:
```python
def test_with_mock_llm(mock_llm_response):
    """使用模拟的 LLM 响应"""
    llm_response = """
    ## 审查结果
    ### 总体评价
    代码质量良好
    """
    # ...
```

### Q: 前端测试提示 window is not defined?

**A**: 在 setup.js 中添加:
```javascript
global.window = { location: { href: 'http://localhost:5173' } }
```

---

## 测试覆盖率目标

### 后端

- **目标**: 80%+ 覆盖率
- **关键模块**: 90%+
  - API 路由
  - 业务服务层
  - 错误处理

**Phase 2 测试覆盖**：

| 模块 | 测试文件 | 测试数量 | 覆盖率 |
|------|---------|---------|--------|
| 数据库层 | test_database.py | 6 | 100% |
| 规则服务 | test_rule_service.py | 5 | 100% |
| 策略引擎 | test_strategy_engine.py | 8 | 100% |
| Webhook 集成 | test_webhook_strategy_integration.py | 4 | 100% |
| 代码审查器 | test_code_reviewer_integration.py | 4 | 100% |
| 端到端 | test_e2e_phase2.py | 5 | 100% |
| **总计** | **6 个文件** | **32** | **100%** |

### 前端

- **目标**: 70%+ 覆盖率
- **关键模块**: 80%+
  - API 模块
  - Store/状态管理
  - 工具函数

---

## 参考资源

- [pytest 文档](https://docs.pytest.org/)
- [Vitest 文档](https://vitest.dev/)
- [FastAPI 测试](https://fastapi.tiangolo.com/tutorial/testing/)
- [Vue Test Utils](https://test-utils.vuejs.org/)
- [OpenAPI 规范](https://spec.openapis.org/oas/latest.html)
