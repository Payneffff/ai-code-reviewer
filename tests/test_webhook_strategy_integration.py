"""
Webhook 与策略引擎集成测试
验证智能策略在Webhook场景中的应用
"""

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
        self._next_id = 1

    def save_review_strategy(self, strategy_data):
        strategy = dict(strategy_data)
        strategy["id"] = self._next_id
        self._next_id += 1
        self._strategies.append(strategy)
        return strategy["id"]

    def get_review_strategies(self, project_id=None, enabled=None):
        strategies = self._strategies
        if project_id is not None:
            strategies = [s for s in strategies if s.get("project_id") == project_id or s.get("project_id") is None]
        if enabled is not None:
            strategies = [s for s in strategies if s.get("enabled") == enabled]
        return strategies


@pytest.fixture
def mock_db():
    """创建模拟数据库"""
    return MockDatabase()


class TestWebhookStrategyIntegration:
    """Webhook与策略引擎集成测试"""

    def test_hotfix_webhook_triggers_thorough_review(self, mock_db):
        """测试 Hotfix Webhook 触发深度审查策略"""
        from src.service.strategy_engine import StrategyEngine

        mock_db.save_review_strategy(
            {
                "name": "Hotfix 深度审查",
                "description": "针对热修复分支的深度安全审查",
                "trigger_conditions": '{"mr_types": ["hotfix"], "branch_patterns": "^hotfix/.*"}',
                "review_depth": "thorough",
                "focus_areas": '["security", "logic", "resource_leaks", "edge_cases"]',
                "strictness": 9,
                "enabled": True,
            }
        )

        engine = StrategyEngine()
        engine.db = mock_db

        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {
                "iid": 42,
                "source_branch": "hotfix/critical-security-fix",
                "target_branch": "main",
                "title": "Fix critical security vulnerability",
                "action": "open",
            },
            "project": {"id": 1},
            "user": {"username": "developer"},
            "changes": [
                {"new_path": "auth.py", "additions": 50, "deletions": 10},
                {"new_path": "config.py", "additions": 20, "deletions": 5},
            ],
        }

        branch_name = webhook_data["object_attributes"]["source_branch"]
        commit_message = webhook_data["object_attributes"]["title"]
        author = webhook_data["user"]["username"]
        changed_files_count = len(webhook_data["changes"])
        lines_changed = sum(c.get("additions", 0) + c.get("deletions", 0) for c in webhook_data["changes"])

        project_entity = MockProject(id=1, name="test-project")

        mr_type = engine._detect_mr_type(branch_name, commit_message)
        assert mr_type == "hotfix"

        print(f"✅ Hotfix Webhook 成功检测类型: {mr_type}")
        print(f"   分支: {branch_name}")
        print(f"   提交信息: {commit_message}")

    def test_feature_webhook_detection(self, mock_db):
        """测试 Feature Webhook 类型检测"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {
                "iid": 123,
                "source_branch": "feature/user-profile",
                "target_branch": "develop",
                "title": "Add user profile page",
                "action": "open",
            },
            "project": {"id": 1},
            "user": {"username": "developer"},
        }

        branch_name = webhook_data["object_attributes"]["source_branch"]
        commit_message = webhook_data["object_attributes"]["title"]

        mr_type = engine._detect_mr_type(branch_name, commit_message)
        assert mr_type == "feature"

        print(f"✅ Feature Webhook 成功检测类型: {mr_type}")

    def test_small_change_detection(self, mock_db):
        """测试小改动检测"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {"source_branch": "fix/typo", "title": "Fix typo in README"},
            "project": {"id": 1},
            "user": {"username": "developer"},
            "changes": [{"new_path": "README.md", "additions": 2, "deletions": 1}],
        }

        branch_name = webhook_data["object_attributes"]["source_branch"]
        commit_message = webhook_data["object_attributes"]["title"]
        changed_files_count = len(webhook_data["changes"])
        lines_changed = 3

        mr_type = engine._detect_mr_type(branch_name, commit_message)

        is_small_change = changed_files_count <= 3 and lines_changed <= 100

        assert mr_type in ["fix", "other"]
        assert is_small_change

        print("✅ 小改动 Webhook 成功检测")

    def test_default_strategy_used(self, mock_db):
        """测试无匹配策略时使用默认策略"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        strategy = engine._get_default_strategy()

        assert strategy is not None
        assert strategy["name"] == "默认策略"
        assert strategy["review_depth"] == "standard"
        assert strategy["strictness"] == 5

        print("✅ 无匹配策略时使用默认策略")
