"""
Database 层测试
测试数据库工厂、UnifiedDatabase 实现等功能
"""

import asyncio
import time

import pytest

from src.database.factory import DatabaseFactory
from src.database.unified_impl import UnifiedDatabase


class TestDatabaseFactory:
    """测试数据库工厂"""

    def test_factory_has_create_database_method(self):
        """测试工厂有 create_database 方法"""
        assert hasattr(DatabaseFactory, "create_database")
        assert callable(DatabaseFactory.create_database)

    def test_factory_has_get_instance_method(self):
        """测试工厂有 get_instance 方法"""
        assert hasattr(DatabaseFactory, "get_instance")
        assert callable(DatabaseFactory.get_instance)

    def test_factory_has_connect_method(self):
        """测试工厂有 connect 方法"""
        assert hasattr(DatabaseFactory, "connect")
        assert callable(DatabaseFactory.connect)

    def test_factory_has_disconnect_method(self):
        """测试工厂有 disconnect 方法"""
        assert hasattr(DatabaseFactory, "disconnect")
        assert callable(DatabaseFactory.disconnect)

    def test_create_mysql_with_incomplete_config(self):
        """测试 MySQL 配置不完整"""
        DatabaseFactory.reset()
        with pytest.MonkeyPatch.context() as m:
            m.setenv("MYSQL_HOST", "")
            m.setenv("MYSQL_USERNAME", "test")
            m.setenv("MYSQL_PASSWORD", "")
            m.setenv("MYSQL_DATABASE", "")
            m.setenv("MYSQL_PORT", "")

            with pytest.raises(ValueError) as exc_info:
                DatabaseFactory.create_database()

            assert "MySQL 配置缺少必需的环境变量" in str(exc_info.value)


class TestUnifiedDatabase:
    """测试 UnifiedDatabase 类"""

    def test_unified_database_has_required_methods(self):
        """测试 UnifiedDatabase 有必需的方法"""
        required_methods = {
            "init_db",
            "get_mr_review_logs",
            "insert_mr_review_log",
            "get_push_review_logs",
            "insert_push_review_log",
            "connect",
            "disconnect",
        }

        for method in required_methods:
            assert hasattr(UnifiedDatabase, method), f"UnifiedDatabase 缺少方法: {method}"

    def test_safe_pagination_method(self):
        """测试分页参数处理方法"""
        db = UnifiedDatabase.__new__(UnifiedDatabase)
        safe_limit, safe_offset = db._safe_pagination(100, 0)
        assert safe_limit == 100
        assert safe_offset == 0

        safe_limit, safe_offset = db._safe_pagination(2000, -10)
        assert safe_limit == 1000
        assert safe_offset == 0
