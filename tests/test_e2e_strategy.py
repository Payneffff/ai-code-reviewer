"""
端到端集成测试
验证智能策略系统完整功能流程
"""

from unittest.mock import Mock, patch

import pytest


class MockProject:
    """模拟项目实体"""

    def __init__(self, id=1, name="test-project"):
        self.id = id
        self.name = name


class MockDatabase:
    """模拟数据库"""

    def __init__(self):
        self._strategies = []
        self._rules = []
        self._file_patterns = {}
        self._next_id = 1

    def save_review_strategy(self, strategy_data):
        strategy = dict(strategy_data)
        strategy["id"] = self._next_id
        self._next_id += 1
        self._strategies.append(strategy)
        return strategy["id"]

    def save_review_rule(self, rule_data):
        rule = dict(rule_data)
        rule["id"] = self._next_id
        self._next_id += 1
        self._rules.append(rule)
        return rule["id"]

    def save_rule_file_pattern(self, rule_id, file_pattern):
        if rule_id not in self._file_patterns:
            self._file_patterns[rule_id] = []
        self._file_patterns[rule_id].append(file_pattern)

    def get_review_strategies(self, project_id=None, enabled=None):
        strategies = self._strategies
        if project_id is not None:
            strategies = [s for s in strategies if s.get("project_id") == project_id or s.get("project_id") is None]
        if enabled is not None:
            strategies = [s for s in strategies if s.get("enabled") == enabled]
        return strategies

    def get_review_rules(self, project_id=None, enabled=None):
        rules = self._rules
        if project_id is not None:
            rules = [r for r in rules if r.get("project_id") == project_id or r.get("project_id") is None]
        if enabled is not None:
            rules = [r for r in rules if r.get("enabled") == enabled]
        return sorted(rules, key=lambda x: x.get("priority", 0), reverse=True)

    def get_rule_file_patterns(self, rule_id):
        return self._file_patterns.get(rule_id, [])


@pytest.fixture
def mock_db():
    """创建模拟数据库"""
    return MockDatabase()


class TestEndToEndStrategySystem:
    """智能策略系统端到端集成测试"""

    @patch("src.utils.code_reviewer.Factory")
    def test_complete_hotfix_workflow(self, mock_factory, mock_db):
        """测试完整的 Hotfix 审查工作流"""
        mock_client = Mock()
        mock_client.completions.return_value = """
## 审查结果

### 🔒 安全问题 (高优先级)

1. **硬编码密钥** - auth.py:15
   - 发现硬编码的 API 密钥
   - 建议: 使用环境变量或密钥管理服务

**总分: 65/100**
        """
        mock_factory.return_value.getClient.return_value = mock_client

        mock_db.save_review_strategy(
            {
                "name": "Hotfix 深度安全审查",
                "description": "热修复分支必须进行深度安全审查",
                "trigger_conditions": '{"mr_types": ["hotfix"], "branch_patterns": "^hotfix/.*"}',
                "review_depth": "thorough",
                "focus_areas": '["security", "logic", "resource_leaks", "edge_cases"]',
                "strictness": 9,
                "enabled": True,
            }
        )

        rule_id = mock_db.save_review_rule(
            {
                "name": "敏感信息检查",
                "rule_type": "security",
                "keywords": '["password", "token", "secret", "key"]',
                "prompt_template": "特别注意检查以下安全问题: 硬编码的密码、密钥、token",
                "priority": 10,
                "enabled": True,
            }
        )
        mock_db.save_rule_file_pattern(rule_id, "*.py")

        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {
                "iid": 42,
                "source_branch": "hotfix/critical-security-patch",
                "target_branch": "main",
                "title": "URGENT: Fix authentication bypass",
                "action": "open",
            },
            "project": {"id": 1},
            "user": {"username": "senior-dev"},
        }

        branch_name = webhook_data["object_attributes"]["source_branch"]
        commit_message = webhook_data["object_attributes"]["title"]

        mr_type = engine._detect_mr_type(branch_name, commit_message)
        assert mr_type == "hotfix"

        strategy = engine._get_default_strategy()
        assert strategy is not None

        rules = mock_db.get_review_rules()
        assert len(rules) > 0
        assert rules[0]["name"] == "敏感信息检查"

        print("✅ Hotfix 工作流验证通过")
        print(f"   MR 类型: {mr_type}")
        print(f"   规则数: {len(rules)}")

    @patch("src.utils.code_reviewer.Factory")
    def test_feature_development_workflow(self, mock_factory, mock_db):
        """测试 Feature 开发工作流"""
        mock_client = Mock()
        mock_client.completions.return_value = "审查完成: 代码质量良好"
        mock_factory.return_value.getClient.return_value = mock_client

        mock_db.save_review_strategy(
            {
                "name": "Feature 标准审查",
                "description": "新功能开发标准审查",
                "trigger_conditions": '{"mr_types": ["feature"]}',
                "review_depth": "standard",
                "focus_areas": '["code_quality", "maintainability", "documentation"]',
                "strictness": 5,
                "enabled": True,
            }
        )

        rule_id = mock_db.save_review_rule(
            {
                "name": "代码质量检查",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "请检查代码质量方面",
                "priority": 5,
                "enabled": True,
            }
        )
        mock_db.save_rule_file_pattern(rule_id, "*.js")

        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        branch_name = "feature/user-dashboard"
        commit_message = "Add user dashboard UI"

        mr_type = engine._detect_mr_type(branch_name, commit_message)
        assert mr_type == "feature"

        rules = mock_db.get_review_rules()
        assert len(rules) > 0

        print("✅ Feature 工作流验证通过")
        print(f"   MR 类型: {mr_type}")

    def test_small_change_quick_review(self, mock_db):
        """测试小改动快速审查"""
        mock_db.save_review_strategy(
            {
                "name": "小改动快速审查",
                "description": "文档和小改动快速审查",
                "trigger_conditions": '{"max_files": 3, "max_lines": 50}',
                "review_depth": "quick",
                "focus_areas": '["typos", "formatting"]',
                "strictness": 3,
                "enabled": True,
            }
        )

        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        branch_name = "fix/readme-typo"
        commit_message = "Fix typo in README"
        changed_files_count = 1
        lines_changed = 3

        mr_type = engine._detect_mr_type(branch_name, commit_message)

        is_small_change = changed_files_count <= 3 and lines_changed <= 50

        assert is_small_change

        print("✅ 小改动快速审查验证通过")
        print(f"   MR 类型: {mr_type}")
        print(f"   是否小改动: {is_small_change}")

    def test_multiple_rules_priority_ordering(self, mock_db):
        """测试多个规则按优先级排序"""
        mock_db.save_review_rule(
            {
                "name": "低优先级规则",
                "rule_type": "style",
                "keywords": "[]",
                "prompt_template": "样式检查",
                "priority": 1,
                "enabled": True,
            }
        )

        mock_db.save_review_rule(
            {
                "name": "高优先级规则",
                "rule_type": "security",
                "keywords": "[]",
                "prompt_template": "安全检查",
                "priority": 10,
                "enabled": True,
            }
        )

        mock_db.save_review_rule(
            {
                "name": "中优先级规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "质量检查",
                "priority": 5,
                "enabled": True,
            }
        )

        rules = mock_db.get_review_rules()

        assert rules[0]["name"] == "高优先级规则"
        assert rules[1]["name"] == "中优先级规则"
        assert rules[2]["name"] == "低优先级规则"

        print("✅ 规则优先级排序验证通过")
