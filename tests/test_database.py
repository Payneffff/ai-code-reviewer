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
