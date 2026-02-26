"""
测试数据库工厂
"""

import os
from unittest.mock import patch

import pytest

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.database.unified_impl import UnifiedDatabase


class TestDatabaseFactory:
    """测试数据库工厂"""

    @patch.dict(os.environ, {"DATABASE_TYPE": "sqlite", "SQLITE_DB_PATH": "data/test.db"})
    def test_create_sqlite_database(self):
        """测试创建 SQLite 数据库"""
        db = DatabaseFactory.create_database()

        assert isinstance(db, UnifiedDatabase)
        assert isinstance(db, BaseDatabase)

    @patch.dict(
        os.environ,
        {
            "DATABASE_TYPE": "mysql",
            "MYSQL_HOST": "localhost",
            "MYSQL_PORT": "3306",
            "MYSQL_USERNAME": "root",
            "MYSQL_PASSWORD": "password",
            "MYSQL_DATABASE": "test_db",
        },
    )
    def test_create_mysql_database(self):
        """测试创建 MySQL 数据库"""
        db = DatabaseFactory.create_database()

        assert isinstance(db, UnifiedDatabase)
        assert isinstance(db, BaseDatabase)

    @patch.dict(os.environ, {"DATABASE_TYPE": "sqlite", "SQLITE_DB_PATH": "data/test.db"})
    def test_create_database_returns_correct_type(self):
        """测试数据库返回正确类型"""
        db = DatabaseFactory.create_database()
        assert isinstance(db, UnifiedDatabase)

    @patch.dict(os.environ, {}, clear=True)
    def test_create_database_with_no_type(self):
        """测试没有指定数据库类型 - 默认 MySQL"""
        # 默认使用 MySQL，但没有配置会抛出异常
        with pytest.raises(ValueError):
            DatabaseFactory.create_database()

    @patch.dict(os.environ, {"DATABASE_TYPE": "invalid"})
    def test_create_database_with_invalid_type(self):
        """测试无效的数据库类型"""
        with pytest.raises(ValueError) as exc_info:
            DatabaseFactory.create_database()

        assert "不支持的数据库类型" in str(exc_info.value)

    @patch.dict(
        os.environ,
        {
            "DATABASE_TYPE": "mysql",
            "MYSQL_HOST": "",
            "MYSQL_USERNAME": "test",
        },
    )
    def test_create_mysql_with_incomplete_config(self):
        """测试 MySQL 配置不完整"""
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
