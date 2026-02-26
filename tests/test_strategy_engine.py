"""
StrategyEngine 测试
测试智能审查策略引擎
"""

import pytest


class MockProject:
    """模拟项目实体"""

    def __init__(self):
        self.id = 1
        self.name = "test-project"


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


@pytest.fixture
def mock_project():
    """模拟项目实体"""
    return MockProject()


class TestStrategyEngine:
    """StrategyEngine 测试"""

    def test_detect_mr_type_hotfix(self, mock_db, mock_project):
        """测试检测 Hotfix 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        mr_type = engine._detect_mr_type("hotfix/login-bug", "Fix critical bug")
        assert mr_type == "hotfix"

        mr_type2 = engine._detect_mr_type("feature/fix", "Hotfix: security issue")
        assert mr_type2 == "hotfix"

    def test_detect_mr_type_feature(self, mock_db, mock_project):
        """测试检测 Feature 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        mr_type = engine._detect_mr_type("feature/user-auth", "Add user authentication")
        assert mr_type == "feature"

    def test_detect_mr_type_refactor(self, mock_db, mock_project):
        """测试检测 Refactor 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        mr_type = engine._detect_mr_type("refactor/auth-module", "Refactor authentication")
        assert mr_type == "refactor"

    def test_detect_mr_type_test(self, mock_db, mock_project):
        """测试检测 Test 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        mr_type = engine._detect_mr_type("test/unit-tests", "Add unit tests")
        assert mr_type == "test"

    def test_detect_mr_type_docs(self, mock_db, mock_project):
        """测试检测 Docs 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        mr_type = engine._detect_mr_type("docs/readme", "Update documentation")
        assert mr_type == "docs"

    def test_detect_mr_type_default(self, mock_db, mock_project):
        """测试默认类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        mr_type = engine._detect_mr_type("unknown/branch", "Some change")
        assert mr_type == "default"

    def test_get_default_strategy(self, mock_db, mock_project):
        """测试获取默认策略"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = mock_db

        strategy = engine._get_default_strategy()

        assert strategy is not None
        assert strategy["name"] == "默认策略"
        assert strategy["review_depth"] == "standard"
        assert strategy["strictness"] == 5
