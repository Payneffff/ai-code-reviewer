#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试数据库工厂
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from src.database.factory import DatabaseFactory
from src.database.base import BaseDatabase
from src.database.sqlite_impl import SQLiteDatabase
from src.database.mysql_impl import MySQLDatabase


class TestDatabaseFactory:
    """测试数据库工厂"""

    @patch.dict(os.environ, {'DATABASE_TYPE': 'sqlite'})
    def test_create_sqlite_database(self):
        """测试创建 SQLite 数据库"""
        db = DatabaseFactory.create_database()

        assert isinstance(db, SQLiteDatabase)
        assert isinstance(db, BaseDatabase)

    @patch.dict(os.environ, {
        'DATABASE_TYPE': 'mysql',
        'MYSQL_HOST': 'localhost',
        'MYSQL_PORT': '3306',
        'MYSQL_USER': 'root',
        'MYSQL_PASSWORD': 'password',
        'MYSQL_DATABASE': 'test_db'
    })
    @patch('src.database.mysql_impl pymysql')
    def test_create_mysql_database(self, mock_pymysql):
        """测试创建 MySQL 数据库"""
        # Mock pymysql 连接
        mock_connection = MagicMock()
        mock_pymysql.connect.return_value = mock_connection

        db = DatabaseFactory.create_database()

        assert isinstance(db, MySQLDatabase)
        assert isinstance(db, BaseDatabase)

    @patch.dict(os.environ, {'DATABASE_TYPE': 'sqlite'})
    def test_create_database_singleton(self):
        """测试数据库单例"""
        db1 = DatabaseFactory.create_database()
        db2 = DatabaseFactory.create_database()

        # 应该返回相同实例
        assert db1 is db2

    @patch.dict(os.environ, {}, clear=True)
    def test_create_database_with_no_type(self):
        """测试没有指定数据库类型"""
        # 应该默认使用 SQLite
        db = DatabaseFactory.create_database()
        assert isinstance(db, SQLiteDatabase)

    @patch.dict(os.environ, {'DATABASE_TYPE': 'invalid'})
    def test_create_database_with_invalid_type(self):
        """测试无效的数据库类型"""
        with pytest.raises(ValueError) as exc_info:
            DatabaseFactory.create_database()

        assert "Invalid database type" in str(exc_info.value) or \
               "Unsupported database" in str(exc_info.value)

    @patch.dict(os.environ, {
        'DATABASE_TYPE': 'mysql',
        'MYSQL_HOST': '',
        'MYSQL_USER': 'test'
    })
    def test_create_mysql_with_incomplete_config(self):
        """测试 MySQL 配置不完整"""
        with pytest.raises(Exception):
            DatabaseFactory.create_database()

    @patch.dict(os.environ, {'DATABASE_TYPE': 'sqlite'})
    def test_database_factory_caching(self):
        """测试数据库工厂缓存"""
        # 创建多个实例
        instances = [DatabaseFactory.create_database() for _ in range(5)]

        # 应该都是同一个实例
        assert all(inst is instances[0] for inst in instances)

    def test_database_factory_reset(self):
        """测试重置数据库工厂"""
        # 如果有 reset 方法
        if hasattr(DatabaseFactory, 'reset'):
            DatabaseFactory.reset()
            # 重新创建应该得到新实例
            db1 = DatabaseFactory.create_database()
            DatabaseFactory.reset()
            db2 = DatabaseFactory.create_database()
            assert db1 is not db2


class TestBaseDatabase:
    """测试数据库基类"""

    def test_base_database_is_abstract(self):
        """测试基类是抽象的"""
        # BaseDatabase 不能直接实例化
        with pytest.raises(TypeError):
            BaseDatabase()

    def test_base_database_defines_interface(self):
        """测试基类定义接口"""
        # 检查基类定义了必要的抽象方法
        abstract_methods = BaseDatabase.__abstractmethods__

        required_methods = {
            'init_db',
            'get_mr_review_logs',
            'save_mr_review_log',
            'get_push_review_logs',
            'save_push_review_log',
            # ... 其他必要方法
        }

        assert required_methods.issubset(abstract_methods)
