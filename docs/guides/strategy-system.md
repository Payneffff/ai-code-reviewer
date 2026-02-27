# 智能策略系统功能指南

## 概述

智能策略系统引入三大核心功能：自定义审查规则、智能审查策略引擎、审查反馈闭环。

---

## 功能一：自定义审查规则

### 核心概念

针对特定场景定制审查逻辑，支持文件模式匹配和关键词触发。

**规则类型**: `security` | `quality` | `performance` | `logic` | `custom`

### 规则组成

```python
{
    "name": "敏感信息检查",
    "rule_type": "security",
    "keywords": ["password", "token"],
    "prompt_template": "检查硬编码的: {{ keyword }}",
    "priority": 10,
    "enabled": True
}
```

### API 使用

```bash
# 创建规则
POST /api/rules
{
    "name": "敏感信息检查",
    "rule_type": "security",
    "keywords": ["password", "token"],
    "prompt_template": "检查硬编码的: {{ keyword }}",
    "priority": 10,
    "file_patterns": ["*.py"]
}

# 查询规则
GET /api/rules?project_id=1&enabled=true

# 更新规则
PUT /api/rules/1

# 删除规则
DELETE /api/rules/1
```

### 最佳实践

| 优先级 | 适用场景 |
|--------|----------|
| 8-10 | 安全规则 |
| 7-9 | 逻辑错误 |
| 5-7 | 性能问题 |
| 3-5 | 代码风格 |

---

## 功能二：智能审查策略引擎

### 核心概念

根据代码变更类型自动选择审查策略。

**MR 类型**: `hotfix` | `feature` | `refactor` | `test` | `docs`

### 策略参数

```python
{
    "name": "Hotfix 深度审查",
    "trigger_conditions": {
        "mr_types": ["hotfix"],
        "branch_patterns": "^hotfix/.*"
    },
    "review_depth": "thorough",  # quick/standard/thorough
    "focus_areas": ["security", "logic"],
    "strictness": 9  # 1-10
}
```

### 审查深度

| 深度 | 适用场景 |
|------|----------|
| `quick` | 文档修正、小改动 |
| `standard` | 常规开发 |
| `thorough` | Hotfix、核心模块 |

### API 使用

```bash
# 创建策略
POST /api/strategies
{
    "name": "Hotfix 深度审查",
    "trigger_conditions": {"mr_types": ["hotfix"]},
    "review_depth": "thorough",
    "focus_areas": ["security", "logic"],
    "strictness": 9
}

# 查询策略
GET /api/strategies?project_id=1
```

---

## 功能三：误报规则管理

### 核心概念

基于用户反馈自动学习和过滤误报，避免重复报告相同问题。

**误报规则组成**：

- **文件模式**: `*.py`, `src/utils/*.js` 等
- **行模式**: 从建议文本中提取关键词
- **项目范围**: 支持项目级规则隔离

### 工作流程

```mermaid
graph LR
    A[LLM 报告问题] --> B{用户审核}
    B -->|有效问题| C[接受建议]
    B -->|误报| D[标记误报]
    D --> E[自动生成规则]
    E --> F[保存到数据库]
    F --> G[未来审查过滤]
```

### API 使用

```bash
# 标记问题为误报
POST /api/issues/{issue_id}/false-positive
# 系统自动生成规则并保存

# 查询误报规则列表
GET /api/false-positive/rules?project_id=1
# 返回: 规则ID、文件模式、行模式、创建时间

# 删除误报规则（未来功能）
DELETE /api/false-positive/rules/{rule_id}
```

### 规则生成逻辑

**文件模式提取**：

```python
# 输入: src/service/user_service.py
# 输出: *.py

# 输入: src/utils/formatters/date_helper.js
# 输出: *.js
```

**行模式提取**：

```python
# 输入: "检测到空指针异常风险"
# 输出: "空指针"

# 输入: "可能存在 SQL 注入漏洞"
# 输出: "SQL注入"
```

### 规则匹配逻辑

```python
# 文件模式匹配
matches_file_pattern("src/api/user.py", "*.py")  # True
matches_file_pattern("src/api/user.py", "*.js")  # False

# 行模式匹配
matches_line_pattern("检测到空指针风险", "空指针")  # True
matches_line_pattern("检测到内存泄漏", "空指针")    # False
```

### Web 界面操作

**审查日志页面**：

1. 点击操作菜单
2. 选择"标记误报"
3. 确认后自动生成规则

**误报规则管理页面** (`/false-positive-rules`)：

- 查看所有误报规则
- 按项目筛选
- 查看规则详情
- 删除无效规则

---

## 功能四：提示词工程优化

### 核心概念

通过注入项目上下文、策略配置和反馈总结，让 LLM 生成更精准的审查建议。

### 上下文变量

提示词模板支持的变量：

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `{language}` | 项目主要语言 | `Python`, `JavaScript` |
| `{architecture}` | 架构框架 | `Django`, `Vue 3` |
| `{strategy}` | 审查策略 | `standard`, `thorough` |
| `{custom_rules}` | 自定义规则摘要 | 已启用的安全、性能规则 |
| `{false_positive_summary}` | 误报反馈总结 | 最近的误报模式 |

### 提示词模板

```yaml
code_review_prompt:
  system_prompt: |-
    ### 项目上下文：
    - 项目语言：{language}
    - 架构框架：{architecture}
    - 审查策略：{strategy}

    ### 自定义审查规则：
    {custom_rules}

    ### 最近误报反馈（请避免重复类似问题）：
    {false_positive_summary}

    请根据以上信息进行代码审查...
```

### API 使用

提示词上下文自动注入，无需额外 API 调用：

```bash
# 审查时自动注入上下文
POST /api/review
# 系统自动：
# 1. 查询项目配置（语言、架构）
# 2. 匹配审查策略
# 3. 渲染自定义规则
# 4. 查询最近误报反馈
# 5. 生成最终提示词
```

---

## 功能五：审查反馈闭环

### 反馈类型

- `accepted` - 开发者接受
- `rejected` - 开发者拒绝
- `false_positive` - 误报

### API 使用

```bash
# 提交反馈
POST /api/feedback/submit
{
    "issue_id": 123,
    "status": "accepted",
    "note": "确实存在问题，已修复"
}

# 查询准确率
GET /api/feedback/accuracy?days=30
```

### 准确率计算

```
accuracy = (accepted / total) * 100
false_positive_rate = (false_positive / total) * 100
```

---

## 完整工作流

```bash
# 1. 创建规则
POST /api/rules { "rule_type": "security", "keywords": ["password"] }

# 2. 创建策略
POST /api/strategies { "mr_types": ["hotfix"], "strictness": 9 }

# 3. 提交代码触发 Webhook
git push origin hotfix/fix-auth

# 4. 系统自动应用策略和规则

# 5. 查看反馈统计
GET /api/feedback/accuracy
```

---

## 数据库表

```sql
-- 规则表
CREATE TABLE review_rules (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    rule_type VARCHAR(20) NOT NULL,
    keywords TEXT,
    priority INTEGER DEFAULT 0
);

-- 策略表
CREATE TABLE review_strategies (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    trigger_conditions TEXT NOT NULL,
    review_depth VARCHAR(20) NOT NULL,
    strictness INTEGER DEFAULT 5
);

-- 问题表扩展
ALTER TABLE review_issues ADD COLUMN feedback_status VARCHAR(20);
```

---

## 测试

```bash
# 智能策略系统测试（100% 覆盖）
pytest tests/test_rule_service.py -v
pytest tests/test_strategy_engine.py -v
pytest tests/test_e2e_strategy.py -v
```

---

## 常见问题

**Q: 规则和策略有什么区别？**

- **规则**: 定义"如何审查"（检查什么内容）
- **策略**: 定义"审查深度"（深度、严格程度）

**Q: 如何调试规则是否生效？**

1. 查看日志 `logs/code_review.log`
2. 搜索 `匹配到规则` 或 `匹配到策略`
3. 运行端到端测试

---

**最后更新**: 2026-02-26
