# Phase 2 功能指南：智能策略与自定义规则

## 概述

Phase 2 引入三大核心功能：自定义审查规则、智能审查策略引擎、审查反馈闭环。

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

## 功能三：审查反馈闭环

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
# Phase 2 测试（100% 覆盖）
pytest tests/test_rule_service.py -v
pytest tests/test_strategy_engine.py -v
pytest tests/test_e2e_phase2.py -v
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
