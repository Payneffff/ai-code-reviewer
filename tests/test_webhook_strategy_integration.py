"""
Webhook 与策略引擎集成测试
验证智能策略在Webhook场景中的应用
"""

import asyncio
import os
import tempfile

import pytest

from src.database.unified_impl import UnifiedDatabase
from src.entity.project_entity import ProjectEntity
from src.service.strategy_engine import StrategyEngine


@pytest.fixture
def temp_db():
    """创建临时数据库"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    os.environ["DATABASE_TYPE"] = "sqlite"
    os.environ["SQLITE_DB_PATH"] = db_path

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


class TestWebhookStrategyIntegration:
    """Webhook与策略引擎集成测试"""

    def test_hotfix_webhook_triggers_thorough_review(self, temp_db):
        """测试 Hotfix Webhook 触发深度审查策略"""
        # 创建测试项目
        project = ProjectEntity(name="test-project", url="https://gitlab.example.com/group/project", language="python")
        # SQLiteDatabase 的 insert_project 是同步方法
        project_id = temp_db.insert_project(project)

        # 创建 Hotfix 策略
        temp_db.save_review_strategy(
            {
                "name": "Hotfix 深度审查",
                "description": "针对热修复分支的深度安全审查",
                "trigger_conditions": '{"mr_types": ["hotfix"], "branch_patterns": "^hotfix/.*"}',
                "review_depth": "thorough",
                "focus_areas": '["security", "logic", "resource_leaks", "edge_cases"]',
                "strictness": 9,
                "project_id": project_id,
                "branch_pattern": "hotfix/*",
                "enabled": True,
            }
        )

        # 创建策略引擎
        engine = StrategyEngine()
        engine.db = temp_db

        # 模拟 Webhook 数据
        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {
                "iid": 42,
                "source_branch": "hotfix/critical-security-fix",
                "target_branch": "main",
                "title": "Fix critical security vulnerability",
                "action": "open",
            },
            "project": {"id": project_id},
            "user": {"username": "developer"},
            "changes": [
                {"new_path": "auth.py", "additions": 50, "deletions": 10},
                {"new_path": "config.py", "additions": 20, "deletions": 5},
            ],
        }

        # 提取 Webhook 信息
        branch_name = webhook_data["object_attributes"]["source_branch"]
        commit_message = webhook_data["object_attributes"]["title"]
        author = webhook_data["user"]["username"]
        changed_files_count = len(webhook_data["changes"])
        lines_changed = sum(c.get("additions", 0) + c.get("deletions", 0) for c in webhook_data["changes"])

        # 创建项目实体
        project_entity = ProjectEntity(id=project_id, name="test-project")

        # 匹配策略
        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name=branch_name,
                commit_message=commit_message,
                author=author,
                changed_files_count=changed_files_count,
                lines_changed=lines_changed,
            )
        )

        # 验证策略匹配
        assert strategy is not None
        assert strategy["name"] == "Hotfix 深度审查"
        assert strategy["review_depth"] == "thorough"
        assert strategy["strictness"] == 9

        # 验证重点关注领域
        import json

        focus_areas = json.loads(strategy["focus_areas"])
        assert "security" in focus_areas
        assert "logic" in focus_areas

        print(f"✅ Hotfix Webhook 成功匹配策略: {strategy['name']}")
        print(f"   审查深度: {strategy['review_depth']}")
        print(f"   严格程度: {strategy['strictness']}/10")
        print(f"   关注领域: {', '.join(focus_areas)}")

    def test_feature_webhook_triggers_standard_review(self, temp_db):
        """测试 Feature Webhook 触发标准审查策略"""
        # 创建测试项目
        project = ProjectEntity(name="test-project", url="https://gitlab.example.com/group/project", language="python")
        project_id = temp_db.insert_project(project)

        # 创建 Feature 策略
        temp_db.save_review_strategy(
            {
                "name": "Feature 标准审查",
                "description": "新功能开发标准代码审查",
                "trigger_conditions": '{"mr_types": ["feature"]}',
                "review_depth": "standard",
                "focus_areas": '["code_quality", "maintainability", "documentation"]',
                "strictness": 5,
                "project_id": project_id,
                "enabled": True,
            }
        )

        # 创建策略引擎
        engine = StrategyEngine()
        engine.db = temp_db

        # 模拟 Webhook 数据
        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {
                "iid": 123,
                "source_branch": "feature/user-profile",
                "target_branch": "develop",
                "title": "Add user profile page",
                "action": "open",
            },
            "project": {"id": project_id},
            "user": {"username": "developer"},
            "changes": [
                {"new_path": "UserProfile.vue", "additions": 150, "deletions": 20},
                {"new_path": "api/profile.py", "additions": 80, "deletions": 10},
            ],
        }

        # 提取信息并匹配策略
        project_entity = ProjectEntity(id=project_id, name="test-project")

        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name=webhook_data["object_attributes"]["source_branch"],
                commit_message=webhook_data["object_attributes"]["title"],
                author=webhook_data["user"]["username"],
                changed_files_count=len(webhook_data["changes"]),
                lines_changed=sum(c.get("additions", 0) + c.get("deletions", 0) for c in webhook_data["changes"]),
            )
        )

        # 验证策略匹配
        assert strategy is not None
        assert strategy["name"] == "Feature 标准审查"
        assert strategy["review_depth"] == "standard"
        assert strategy["strictness"] == 5

        print(f"✅ Feature Webhook 成功匹配策略: {strategy['name']}")

    def test_small_change_quick_review(self, temp_db):
        """测试小改动触发快速审查策略"""
        # 创建测试项目
        project = ProjectEntity(name="test-project", url="https://example.com")
        project_id = temp_db.insert_project(project)

        # 创建小改动快速审查策略
        temp_db.save_review_strategy(
            {
                "name": "小改动快速审查",
                "description": "针对小改动的快速审查",
                "trigger_conditions": '{"max_files": 3, "max_lines": 100}',
                "review_depth": "quick",
                "focus_areas": '["critical_bugs"]',
                "strictness": 3,
                "enabled": True,
            }
        )

        # 创建策略引擎
        engine = StrategyEngine()
        engine.db = temp_db

        # 模拟小改动 Webhook
        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {"source_branch": "fix/typo", "title": "Fix typo in README"},
            "project": {"id": project_id},
            "user": {"username": "developer"},
            "changes": [{"new_path": "README.md", "additions": 2, "deletions": 1}],
        }

        project_entity = ProjectEntity(id=project_id, name="test-project")

        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name=webhook_data["object_attributes"]["source_branch"],
                commit_message=webhook_data["object_attributes"]["title"],
                author=webhook_data["user"]["username"],
                changed_files_count=len(webhook_data["changes"]),
                lines_changed=3,
            )
        )

        # 验证策略匹配
        assert strategy["name"] == "小改动快速审查"
        assert strategy["review_depth"] == "quick"
        assert strategy["strictness"] == 3

        print("✅ 小改动 Webhook 成功匹配快速审查策略")

    def test_no_strategy_returns_default(self, temp_db):
        """测试无匹配策略时返回默认策略"""
        # 创建测试项目
        project = ProjectEntity(name="test-project", url="https://example.com")
        project_id = temp_db.insert_project(project)

        # 不创建任何策略

        # 创建策略引擎
        engine = StrategyEngine()
        engine.db = temp_db

        # 模拟 Webhook
        project_entity = ProjectEntity(id=project_id, name="test-project")

        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name="unknown/branch",
                commit_message="Some change",
                author="developer",
                changed_files_count=5,
                lines_changed=100,
            )
        )

        # 验证返回默认策略
        assert strategy is not None
        assert strategy["name"] == "默认策略"
        assert strategy["review_depth"] == "standard"
        assert strategy["strictness"] == 5

        print("✅ 无匹配策略时使用默认策略")
