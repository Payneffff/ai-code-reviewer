# Phase 2 功能指南：智能审查策略与自定义规则

## 概述

Phase 2 引入了三大核心功能，使 AI Code Reviewer 从简单的自动化审查工具升级为智能化的代码质量管理平台：

1. **自定义审查规则系统** - 针对特定场景定制审查逻辑
2. **智能审查策略引擎** - 根据代码变更类型自动调整审查深度
3. **审查反馈闭环** - 持续学习，提升准确率

---

## 功能一：自定义审查规则

### 核心概念

自定义审查规则允许你为不同的项目、文件类型、代码场景定义特定的审查逻辑。

**规则类型**：
- `security` - 安全检查（密钥泄露、SQL 注入、XSS 漏洞等）
- `quality` - 代码质量（命名规范、复杂度、注释文档）
- `performance` - 性能问题（N+1 查询、内存泄漏）
- `logic` - 逻辑错误（边界条件、空指针）
- `custom` - 自定义类型

**规则组成**：
```python
{
    "name": "敏感信息检查",           # 规则名称
    "rule_type": "security",          # 规则类型
    "keywords": ["password", "token"], # 触发关键词
    "prompt_template": "...",         # 提示词模板（Jinja2）
    "priority": 10,                   # 优先级（1-10）
    "enabled": True                   # 是否启用
}
```

### 文件模式匹配

规则可以关联到特定的文件模式：

```python
# 匹配所有 Python 文件
*.py

# 匹配特定目录
src/auth/*.py

# 匹配多个文件类型
*.py,*.js,*.go

# 匹配特定文件
config/database.py
```

### 关键词触发

当代码中包含特定关键词时，规则会被自动应用：

```python
keywords = ["password", "token", "secret", "api_key"]
```

### Jinja2 模板渲染

规则提示词支持 Jinja2 模板语法：

```jinja2
特别注意检查以下安全问题:
- 硬编码的密码、密钥、token
- 不安全的随机数生成
- SQL注入风险

文件: {{ file_path }}
关键词: {{ keyword }}

{{ custom_instructions }}
```

**可用变量**：
- `{{ file_path }}` - 当前文件路径
- `{{ keyword }}` - 触发关键词
- `{{ project_name }}` - 项目名称
- `{{ custom_instructions }}` - 自定义指令

### API 使用示例

#### 1. 创建自定义规则

**请求**：
```http
POST /api/rules
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
    "name": "敏感信息检查",
    "rule_type": "security",
    "keywords": ["password", "token", "secret", "api_key"],
    "prompt_template": "特别注意检查代码中是否包含硬编码的: {{ keyword }}。如果发现，请建议使用环境变量或密钥管理服务。",
    "priority": 10,
    "enabled": true,
    "project_id": 1,
    "file_patterns": ["*.py", "*.js", "*.go"]
}
```

**响应**：
```json
{
    "success": true,
    "data": {
        "id": 1,
        "name": "敏感信息检查",
        "rule_type": "security",
        "message": "规则创建成功"
    }
}
```

#### 2. 查询规则列表

**请求**：
```http
GET /api/rules?project_id=1&enabled=true
```

**响应**：
```json
{
    "success": true,
    "data": [
        {
            "id": 1,
            "name": "敏感信息检查",
            "rule_type": "security",
            "priority": 10,
            "enabled": true
        }
    ],
    "total": 1
}
```

#### 3. 更新规则

**请求**：
```http
PUT /api/rules/1
Content-Type: application/json

{
    "priority": 9,
    "enabled": false
}
```

#### 4. 删除规则

**请求**：
```http
DELETE /api/rules/1
```

### 全局规则 vs 项目规则

**全局规则**（`project_id = null`）：
- 适用于所有项目
- 适合通用性规则（如安全检查）
- 优先级低于项目规则

**项目规则**（`project_id = <id>`）：
- 仅适用于指定项目
- 适合项目特定逻辑
- 优先级更高

**合并规则**：系统会自动合并全局规则和项目规则，按优先级排序后应用。

### 最佳实践

1. **优先级设置**：
   - 安全规则：8-10
   - 逻辑错误：7-9
   - 性能问题：5-7
   - 代码风格：3-5

2. **关键词选择**：
   - 使用具体的技术术语（`password` 而非 `pass`）
   - 避免过于通用的词（`get`, `set`）
   - 考虑多种变体（`password`, `passwd`, `pwd`）

3. **提示词编写**：
   - 明确指出需要检查的内容
   - 提供具体的修复建议
   - 包含代码示例（如果可能）

4. **文件模式**：
   - 避免过于宽泛的模式（`*.*`）
   - 合理使用目录限定
   - 考虑语言特性（`*.py` vs `*_test.py`）

---

## 功能二：智能审查策略引擎

### 核心概念

智能审查策略引擎根据代码变更的上下文（分支类型、代码规模、提交信息）自动选择最合适的审查策略。

**MR 类型自动检测**：
- `hotfix` - 热修复分支
- `feature` - 新功能开发
- `refactor` - 代码重构
- `test` - 测试代码
- `docs` - 文档更新
- `default` - 默认类型

**策略参数**：
```python
{
    "name": "Hotfix 深度审查",
    "description": "热修复分支必须进行深度安全审查",
    "trigger_conditions": {
        "mr_types": ["hotfix"],
        "branch_patterns": "^hotfix/.*"
    },
    "review_depth": "thorough",      # quick/standard/thorough
    "focus_areas": ["security", "logic", "edge_cases"],
    "strictness": 9                  # 1-10
}
```

### 审查深度

| 深度 | 适用场景 | 特点 |
|------|---------|------|
| `quick` | 文档修正、小改动 | 快速检查，只关注关键问题 |
| `standard` | 常规开发 | 标准审查流程 |
| `thorough` | Hotfix、核心模块 | 深度分析，严格审查 |

### 重点关注领域

- `security` - 安全问题
- `logic` - 逻辑错误
- `performance` - 性能问题
- `code_quality` - 代码质量
- `maintainability` - 可维护性
- `documentation` - 文档完整性
- `resource_leaks` - 资源泄漏
- `edge_cases` - 边界条件
- `concurrency` - 并发问题
- `error_handling` - 错误处理

### 严格程度（1-10）

- **1-3**: 宽松，适合文档、注释
- **4-6**: 标准，适合常规开发
- **7-8**: 严格，适合重要模块
- **9-10**: 极严，适合安全关键代码

### API 使用示例

#### 1. 创建审查策略

**请求**：
```http
POST /api/strategies
Content-Type: application/json

{
    "name": "Hotfix 深度审查",
    "description": "热修复分支必须进行深度安全审查",
    "trigger_conditions": {
        "mr_types": ["hotfix"],
        "branch_patterns": "^hotfix/.*"
    },
    "review_depth": "thorough",
    "focus_areas": ["security", "logic", "resource_leaks", "edge_cases"],
    "strictness": 9,
    "project_id": 1,
    "enabled": true
}
```

**响应**：
```json
{
    "success": true,
    "data": {
        "id": 1,
        "name": "Hotfix 深度审查",
        "message": "策略创建成功"
    }
}
```

#### 2. 查询策略列表

**请求**：
```http
GET /api/strategies?project_id=1&enabled=true
```

#### 3. 更新策略

**请求**：
```http
PUT /api/strategies/1
Content-Type: application/json

{
    "strictness": 10
}
```

### Webhook 自动匹配

当收到 Webhook 事件时，系统会自动：

1. 检测 MR 类型（从分支名和提交信息）
2. 查询匹配的策略
3. 应用策略参数到 LLM 审查

**示例流程**：

```python
# Webhook 数据
{
    "object_attributes": {
        "source_branch": "hotfix/critical-security-patch",
        "title": "Fix authentication bypass"
    },
    "changes": [
        {"new_path": "auth.py", "additions": 50}
    ]
}

# 自动匹配结果
{
    "strategy": "Hotfix 深度审查",
    "review_depth": "thorough",
    "focus_areas": ["security", "logic", "edge_cases"],
    "strictness": 9
}
```

### 策略优先级

当多个策略匹配时：
1. 选择触发条件最具体的策略
2. 分支模式优先于 MR 类型
3. 代码规模条件作为最后筛选

### 默认策略

如果没有任何策略匹配，系统使用默认策略：

```python
{
    "name": "默认策略",
    "review_depth": "standard",
    "focus_areas": [],
    "strictness": 5
}
```

### 最佳实践

1. **Hotfix 策略**：
   - 审查深度: `thorough`
   - 严格程度: 8-10
   - 关注领域: `security`, `logic`, `edge_cases`

2. **Feature 策略**：
   - 审查深度: `standard`
   - 严格程度: 5-7
   - 关注领域: `code_quality`, `maintainability`, `documentation`

3. **小改动策略**：
   - 审查深度: `quick`
   - 严格程度: 3-4
   - 关注领域: `critical_bugs`

4. **分支模式**：
   - 使用正则表达式精确匹配
   - 避免过于宽泛的模式
   - 测试模式是否正确匹配

---

## 功能三：审查反馈闭环

### 核心概念

反馈闭环允许开发者对 AI 的审查结果进行反馈，系统会持续学习并优化审查质量。

**反馈类型**：
- `accepted` - 开发者接受该问题
- `rejected` - 开发者拒绝该问题（认为不需要修复）
- `false_positive` - 误报（AI 识别错误）

### API 使用示例

#### 1. 提交反馈

**请求**：
```http
POST /api/feedback/submit
Content-Type: application/json

{
    "issue_id": 123,
    "status": "accepted",
    "note": "确实存在安全问题，已修复"
}
```

**响应**：
```json
{
    "success": true,
    "data": {
        "message": "反馈已提交"
    }
}
```

#### 2. 查询准确率统计

**请求**：
```http
GET /api/feedback/accuracy?days=30
```

**响应**：
```json
{
    "success": true,
    "data": {
        "total": 150,
        "accepted": 120,
        "rejected": 20,
        "false_positive": 10,
        "accuracy": 80.0,
        "false_positive_rate": 6.67
    }
}
```

### 数据字段说明

**review_issues 表扩展字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `feedback_status` | VARCHAR(20) | 反馈状态（accepted/rejected/false_positive） |
| `feedback_note` | TEXT | 反馈说明 |
| `feedback_author` | VARCHAR(100) | 反馈提交者 |
| `feedback_time` | INTEGER | 反馈时间（Unix 时间戳） |

### 准确率计算

```python
accuracy = (accepted / total) * 100
false_positive_rate = (false_positive / total) * 100
```

### 最佳实践

1. **及时反馈**：
   - 在修复或拒绝问题时立即提交反馈
   - 添加详细的说明帮助系统学习

2. **误报标记**：
   - 明确标记误报，帮助系统优化
   - 说明为何认为是误报

3. **定期查看统计**：
   - 关注准确率趋势
   - 分析误报原因并优化规则

---

## 完整工作流示例

### 场景：Hotfix 安全补丁

#### 1. 创建项目规则

```http
POST /api/rules
{
    "name": "密码安全检查",
    "rule_type": "security",
    "keywords": ["password", "token", "secret"],
    "prompt_template": "检查是否存在硬编码的: {{ keyword }}，建议使用环境变量。",
    "priority": 10,
    "project_id": 1,
    "file_patterns": ["*.py"]
}
```

#### 2. 创建 Hotfix 策略

```http
POST /api/strategies
{
    "name": "Hotfix 深度审查",
    "trigger_conditions": {
        "mr_types": ["hotfix"],
        "branch_patterns": "^hotfix/.*"
    },
    "review_depth": "thorough",
    "focus_areas": ["security", "logic"],
    "strictness": 9,
    "project_id": 1
}
```

#### 3. 开发者提交代码

```bash
git checkout -b hotfix/auth-patch
# 修改代码
git push origin hotfix/auth-patch
```

#### 4. 系统自动处理

```python
# 1. 接收 Webhook
# 2. 检测 MR 类型: hotfix
# 3. 匹配策略: Hotfix 深度审查
# 4. 获取活动规则: 密码安全检查
# 5. 调用 LLM 审查
# 6. 发布评论
```

#### 5. 开发者反馈

```http
POST /api/feedback/submit
{
    "issue_id": 456,
    "status": "accepted",
    "note": "确实存在硬编码密码，已改为环境变量"
}
```

#### 6. 查看统计

```http
GET /api/feedback/accuracy?days=7
```

---

## 数据库表结构

### review_rules 表

```sql
CREATE TABLE review_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL,
    project_id INTEGER,
    rule_type VARCHAR(20) NOT NULL,
    keywords TEXT,
    prompt_template TEXT NOT NULL,
    priority INTEGER DEFAULT 0,
    enabled BOOLEAN DEFAULT 1,
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
```

### rule_file_patterns 表

```sql
CREATE TABLE rule_file_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id INTEGER NOT NULL,
    file_pattern VARCHAR(255) NOT NULL,
    FOREIGN KEY (rule_id) REFERENCES review_rules(id) ON DELETE CASCADE
);
```

### review_strategies 表

```sql
CREATE TABLE review_strategies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    project_id INTEGER,
    trigger_conditions TEXT NOT NULL,
    review_depth VARCHAR(20) NOT NULL,
    focus_areas TEXT,
    strictness INTEGER DEFAULT 5,
    enabled BOOLEAN DEFAULT 1,
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
```

### review_issues 表扩展

```sql
ALTER TABLE review_issues ADD COLUMN feedback_status VARCHAR(20);
ALTER TABLE review_issues ADD COLUMN feedback_note TEXT;
ALTER TABLE review_issues ADD COLUMN feedback_author VARCHAR(100);
ALTER TABLE review_issues ADD COLUMN feedback_time INTEGER;
```

---

## 测试覆盖

Phase 2 功能包含 **32 个测试用例**，100% 测试覆盖率：

- **数据库测试** (6 个)
- **规则服务测试** (5 个)
- **策略引擎测试** (8 个)
- **Webhook 集成测试** (4 个)
- **代码审查器集成测试** (4 个)
- **端到端测试** (5 个)

运行测试：

```bash
# 运行所有 Phase 2 测试
pytest tests/test_rule_service.py -v
pytest tests/test_strategy_engine.py -v
pytest tests/test_webhook_strategy_integration.py -v
pytest tests/test_e2e_phase2.py -v
```

---

## 常见问题

### Q1: 规则和策略有什么区别？

**A**:
- **规则**: 定义"如何审查"（检查什么内容、使用什么提示词）
- **策略**: 定义"审查深度"（深度、严格程度、关注领域）

两者配合使用：策略决定审查的"力度"，规则决定审查的"方向"。

### Q2: 如何调试规则是否生效？

**A**:
1. 查看日志 `logs/code_review.log`
2. 搜索 `匹配到规则` 或 `匹配到策略`
3. 在 Swagger UI 测试 `/api/rules` 接口
4. 运行端到端测试 `pytest tests/test_e2e_phase2.py`

### Q3: 为什么我的规则没有触发？

**A**: 检查以下几点：
1. 规则是否启用（`enabled = true`）
2. 文件路径是否匹配 `file_patterns`
3. 代码中是否包含 `keywords`
4. 规则优先级是否被更高优先级规则覆盖

### Q4: 可以禁用某个项目的所有规则吗？

**A**: 可以，有两种方式：
1. 删除项目规则（保留全局规则）
2. 在 Webhook 中添加特殊标记（需要自定义开发）

### Q5: 准确率统计如何计算？

**A**:
```python
accuracy = accepted / (accepted + rejected + false_positive) * 100
false_positive_rate = false_positive / total * 100
```

只有收到反馈的问题才会计入统计。

---

## 相关文档

- **[项目主 README](../../README.md)** - 项目介绍和快速开始
- **[文档中心](../README.md)** - 完整文档索引
- **[开发规范](../standards/README.md)** - 时间处理、安全配置规范
- **[测试指南](../TEST_GUIDE.md)** - 如何运行和编写测试
- **[API 文档](http://localhost:5001/docs)** - Swagger API 文档

---

**最后更新**: 2026-02-15
**维护者**: AI Code Reviewer Team
