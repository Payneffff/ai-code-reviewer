"""
StrategyEngine 测试
测试智能审查策略引擎
"""

import asyncio
import os
import tempfile

import pytest

from src.database.unified_impl import UnifiedDatabase


@pytest.fixture
def temp_db():
    """创建临时数据库"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    db_url = f"sqlite+aiosqlite:///{db_path}"
    db = UnifiedDatabase(db_url)
    asyncio.run(db.connect())
    asyncio.run(db.init_db())

    yield db

    # 清理
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except PermissionError:
            pass


@pytest.fixture
def mock_project():
    """模拟项目实体"""

    class MockProject:
        def __init__(self):
            self.id = 1
            self.name = "test-project"

    return MockProject()


class TestStrategyEngine:
    """StrategyEngine 测试"""

    def test_detect_mr_type_hotfix(self, temp_db, mock_project):
        """测试检测 Hotfix 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = temp_db

        # 测试 hotfix 分支
        mr_type = engine._detect_mr_type("hotfix/login-bug", "Fix critical bug")
        assert mr_type == "hotfix"

        # 测试提交信息包含 hotfix
        mr_type2 = engine._detect_mr_type("feature/fix", "Hotfix: security issue")
        assert mr_type2 == "hotfix"

    def test_detect_mr_type_feature(self, temp_db, mock_project):
        """测试检测 Feature 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = temp_db

        mr_type = engine._detect_mr_type("feature/user-auth", "Add user authentication")
        assert mr_type == "feature"

    def test_detect_mr_type_refactor(self, temp_db, mock_project):
        """测试检测 Refactor 类型"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = temp_db

        mr_type = engine._detect_mr_type("refactor/auth-module", "Refactor authentication")
        assert mr_type == "refactor"

    def test_match_hotfix_strategy(self, temp_db, mock_project):
        """测试匹配 Hotfix 策略"""
        from src.service.strategy_engine import StrategyEngine

        # 创建 Hotfix 策略
        temp_db.save_review_strategy(
            {
                "name": "Hotfix 快速审查",
                "description": "针对热修复分支的深度审查",
                "trigger_conditions": '{"mr_types": ["hotfix"], "branch_patterns": "^hotfix/*"}',
                "review_depth": "thorough",
                "focus_areas": '["security", "logic", "resource_leaks"]',
                "strictness": 9,
                "enabled": True,
            }
        )

        engine = StrategyEngine()
        engine.db = temp_db

        # 匹配策略
        strategy = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="hotfix/login-bug",
                commit_message="Fix login bug",
                author="testuser",
                changed_files_count=5,
                lines_changed=100,
            )
        )

        assert strategy is not None
        assert strategy["name"] == "Hotfix 快速审查"
        assert strategy["review_depth"] == "thorough"
        assert strategy["strictness"] == 9

    def test_match_feature_strategy(self, temp_db, mock_project):
        """测试匹配 Feature 策略"""
        from src.service.strategy_engine import StrategyEngine

        # 创建 Feature 策略
        temp_db.save_review_strategy(
            {
                "name": "Feature 标准审查",
                "description": "新功能标准审查",
                "trigger_conditions": '{"mr_types": ["feature"]}',
                "review_depth": "standard",
                "focus_areas": '["code_quality", "maintainability"]',
                "strictness": 5,
                "enabled": True,
            }
        )

        engine = StrategyEngine()
        engine.db = temp_db

        strategy = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="feature/new-api",
                commit_message="Add new API endpoint",
                author="developer",
                changed_files_count=10,
                lines_changed=500,
            )
        )

        assert strategy is not None
        assert strategy["name"] == "Feature 标准审查"
        assert strategy["review_depth"] == "standard"

    def test_no_match_returns_default(self, temp_db, mock_project):
        """测试无匹配时返回默认策略"""
        from src.service.strategy_engine import StrategyEngine

        engine = StrategyEngine()
        engine.db = temp_db

        # 没有创建任何策略
        strategy = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="unknown/branch",
                commit_message="Some change",
                author="developer",
                changed_files_count=5,
                lines_changed=100,
            )
        )

        assert strategy is not None
        assert strategy["name"] == "默认策略"
        assert strategy["review_depth"] == "standard"
        assert strategy["strictness"] == 5

    def test_trigger_conditions_max_files(self, temp_db, mock_project):
        """测试最大文件数条件过滤"""
        from src.service.strategy_engine import StrategyEngine

        # 创建限制文件数的策略
        temp_db.save_review_strategy(
            {
                "name": "小改动快速审查",
                "description": "针对小改动的快速审查",
                "trigger_conditions": '{"max_files": 3}',
                "review_depth": "quick",
                "strictness": 3,
                "enabled": True,
            }
        )

        engine = StrategyEngine()
        engine.db = temp_db

        # 小改动 - 应该匹配
        strategy1 = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="feature/small-change",
                commit_message="Small fix",
                author="dev",
                changed_files_count=2,
                lines_changed=50,
            )
        )

        assert strategy1 is not None
        assert strategy1["name"] == "小改动快速审查"

        # 大改动 - 不应该匹配，返回默认策略
        strategy2 = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="feature/large-change",
                commit_message="Large feature",
                author="dev",
                changed_files_count=10,
                lines_changed=1000,
            )
        )

        # 应该返回默认策略
        assert strategy2["name"] == "默认策略"

    def test_branch_pattern_matching(self, temp_db, mock_project):
        """测试分支模式匹配"""
        from src.service.strategy_engine import StrategyEngine

        # 创建匹配 release/* 分支的策略
        temp_db.save_review_strategy(
            {
                "name": "Release 分支审查",
                "description": "发布分支严格审查",
                "trigger_conditions": '{"branch_patterns": "^release/.*"}',
                "review_depth": "thorough",
                "strictness": 10,
                "enabled": True,
            }
        )

        engine = StrategyEngine()
        engine.db = temp_db

        # release 分支 - 应该匹配
        strategy1 = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="release/v1.0.0",
                commit_message="Prepare release",
                author="dev",
                changed_files_count=5,
                lines_changed=100,
            )
        )

        assert strategy1 is not None
        assert strategy1["name"] == "Release 分支审查"

        # 其他分支 - 不应该匹配
        strategy2 = asyncio.run(
            engine.match_strategy(
                project=mock_project,
                branch_name="feature/something",
                commit_message="New feature",
                author="dev",
                changed_files_count=5,
                lines_changed=100,
            )
        )

        assert strategy2["name"] == "默认策略"
