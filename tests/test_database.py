"""
Database 层测试
测试数据库工厂、UnifiedDatabase 实现等功能
"""

import asyncio
import time

import pytest

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.database.unified_impl import UnifiedDatabase


class TestDatabaseFactory:
    """测试数据库工厂"""

    def test_factory_has_create_database_method(self):
        """测试工厂有 create_database 方法"""
        assert hasattr(DatabaseFactory, "create_database")
        assert callable(DatabaseFactory.create_database)

    def test_create_sqlite_database(self):
        """测试创建 SQLite 数据库"""
        with pytest.MonkeyPatch.context() as m:
            m.setenv("DATABASE_TYPE", "sqlite")
            m.setenv("SQLITE_DB_PATH", "data/test_factory.db")

            db = DatabaseFactory.create_database()
            assert db is not None
            assert isinstance(db, UnifiedDatabase)
            assert isinstance(db, BaseDatabase)

    def test_create_database_with_invalid_type(self):
        """测试无效的数据库类型"""
        with pytest.MonkeyPatch.context() as m:
            m.setenv("DATABASE_TYPE", "invalid")

            with pytest.raises(ValueError) as exc_info:
                DatabaseFactory.create_database()

            assert "不支持的数据库类型" in str(exc_info.value)

    def test_create_mysql_with_incomplete_config(self):
        """测试 MySQL 配置不完整"""
        with pytest.MonkeyPatch.context() as m:
            m.setenv("DATABASE_TYPE", "mysql")
            m.setenv("MYSQL_HOST", "")
            m.setenv("MYSQL_USERNAME", "test")

            with pytest.raises(ValueError) as exc_info:
                DatabaseFactory.create_database()

            assert "缺少必需的环境变量" in str(exc_info.value)


class TestUnifiedDatabaseSQLite:
    """测试 UnifiedDatabase SQLite 实现"""

    @pytest.fixture
    def db(self, tmp_path):
        """创建测试数据库"""
        db_path = tmp_path / "test.db"
        database = UnifiedDatabase(f"sqlite+aiosqlite:///{db_path}")
        asyncio.run(database.connect())
        asyncio.run(database.init_db())
        yield database
        asyncio.run(database.disconnect())

    def test_init_db(self, db):
        """测试数据库初始化"""
        assert asyncio.run(db.test_connection())

    def test_insert_mr_review_log(self, db):
        """测试插入 MR 审查记录"""
        from src.entity.review_entity import MergeRequestReviewEntity

        entity = MergeRequestReviewEntity(
            project_name="test_project",
            author="test_author",
            source_branch="feature/test",
            target_branch="main",
            updated_at=int(time.time()),
            commit_messages="Test commit",
            score=85,
            url="http://example.com/mr/1",
            review_result="Test review result",
            additions=10,
            deletions=5,
        )

        asyncio.run(db.insert_mr_review_log(entity))

        logs, total = asyncio.run(db.get_mr_review_logs(project_names=["test_project"]))
        assert total == 1
        assert len(logs) == 1
        assert logs.iloc[0]["project_name"] == "test_project"

    def test_insert_push_review_log(self, db):
        """测试插入 Push 审查记录"""
        from src.entity.review_entity import PushReviewEntity

        entity = PushReviewEntity(
            project_name="test_project",
            author="test_author",
            branch="main",
            updated_at=int(time.time()),
            commit_messages="Test push",
            score=90,
            review_result="Test push review result",
            additions=20,
            deletions=10,
            url="http://example.com/push/1",
        )

        asyncio.run(db.insert_push_review_log(entity))

        logs, total = asyncio.run(db.get_push_review_logs(project_names=["test_project"]))
        assert total == 1
        assert len(logs) == 1

    def test_project_operations(self, db):
        """测试项目操作"""
        from src.entity.project_entity import ProjectEntity

        project = ProjectEntity(
            name="test_project",
            url="http://example.com/test",
            description="Test project",
            created_at=int(time.time()),
            updated_at=int(time.time()),
        )

        project_id = asyncio.run(db.insert_project(project))
        assert project_id > 0

        fetched = asyncio.run(db.get_project(project_id))
        assert fetched is not None
        assert fetched.name == "test_project"

        df, total = asyncio.run(db.list_projects())
        assert total >= 1

    def test_chat_review_operations(self, db):
        """测试对话审查操作"""
        import uuid

        session_id = str(uuid.uuid4())

        asyncio.run(
            db.insert_chat_session(
                session_id=session_id,
                project_id=1,
                user_id="test_user",
                branch="main",
                title="Test Session",
            )
        )

        session = asyncio.run(db.get_chat_session(session_id))
        assert session is not None
        assert session["title"] == "Test Session"

        asyncio.run(
            db.insert_chat_message(
                session_id=session_id,
                role="user",
                content="Hello",
            )
        )

        messages = asyncio.run(db.get_chat_messages(session_id))
        assert len(messages) == 1
        assert messages[0]["content"] == "Hello"

    def test_file_review_operations(self, db):
        """测试文件审查操作"""
        log_id = db.insert_file_review_log(
            project_id=1,
            project_name="test_project",
            user_id="test_user",
            branch="main",
            file_paths=["src/main.py", "src/utils.py"],
            review_result="Test review",
            score=85.0,
        )
        assert log_id > 0

        logs, total = asyncio.run(db.get_file_review_logs(project_id=1))
        assert total >= 1

    def test_user_operations(self, db):
        """测试用户操作"""
        from src.entity.user_entity import UserEntity

        user = UserEntity(
            username="testuser",
            password_hash="hashed_password",
            full_name="Test User",
            email="test@example.com",
            role="user",
            is_active=True,
        )

        user_id = db.create_user(user)
        assert user_id > 0

        fetched = db.get_user_by_username("testuser")
        assert fetched is not None
        assert fetched["username"] == "testuser"

        db.update_user_password(user_id, "new_hashed_password")
        db.update_user_login_time(user_id)

    def test_project_member_operations(self, db):
        """测试项目成员操作"""
        from src.entity.project_entity import ProjectEntity
        from src.entity.user_entity import ProjectMemberEntity, UserEntity

        project = ProjectEntity(
            name="member_test_project",
            url="http://example.com/member_test",
            created_at=int(time.time()),
            updated_at=int(time.time()),
        )
        project_id = asyncio.run(db.insert_project(project))

        user = UserEntity(
            username="member_user",
            password_hash="hash",
            role="user",
            is_active=True,
        )
        user_id = db.create_user(user)

        member = ProjectMemberEntity(
            project_id=project_id,
            user_id=user_id,
            username="member_user",
            access_level=30,
            source="manual",
        )
        result = db.add_project_member(member)
        assert result is True

        is_member = db.check_project_membership(user_id, project_id)
        assert is_member is True

        members = db.get_project_members(project_id)
        assert len(members) >= 1

    def test_report_operations(self, db):
        """测试报告操作"""
        from src.entity.report_entity import ReportEntity

        entity = ReportEntity(
            report_type="daily",
            report_title="Test Report",
            report_content="Test content",
            start_time=int(time.time()) - 86400,
            end_time=int(time.time()),
            generated_at=int(time.time()),
            summary="Test summary",
            status="completed",
        )

        report_id = db.insert_report_record(entity)
        assert report_id > 0

        fetched = db.get_report_record(report_id)
        assert fetched is not None
        assert fetched["report_title"] == "Test Report"

    def test_review_rule_operations(self, db):
        """测试审查规则操作"""
        rule_data = {
            "name": "Test Rule",
            "rule_type": "security",
            "prompt_template": "Check for security issues",
            "priority": 10,
            "enabled": True,
        }

        rule_id = db.save_review_rule(rule_data)
        assert rule_id > 0

        rules = db.get_review_rules()
        assert len(rules) >= 1


class TestBaseDatabase:
    """测试数据库基类"""

    def test_base_database_is_abstract(self):
        """测试基类是抽象的"""
        with pytest.raises(TypeError):
            BaseDatabase()

    def test_base_database_defines_interface(self):
        """测试基类定义接口"""
        abstract_methods = BaseDatabase.__abstractmethods__

        required_methods = {
            "init_db",
            "get_mr_review_logs",
            "insert_mr_review_log",
            "get_push_review_logs",
            "insert_push_review_log",
            "test_connection",
        }

        assert required_methods.issubset(abstract_methods)
