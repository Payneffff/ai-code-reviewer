"""
Database factory
数据库工厂，根据配置创建数据库实例
"""

import os

from dotenv import load_dotenv

from src.database.base import BaseDatabase
from src.database.mysql_impl import AsyncMySQLDatabase  # 异步MySQL实现
from src.database.sqlite_impl import SQLiteDatabase
from src.utils.log import logger

load_dotenv("config/.env")


class DatabaseFactory:
    """数据库工厂类"""

    SUPPORTED_DATABASES = {'sqlite', 'mysql'}

    @staticmethod
    def create_database() -> BaseDatabase:
        """
        根据配置创建数据库实例
        Create database instance based on configuration

        Returns:
            BaseDatabase: 数据库实例

        Raises:
            ValueError: 不支持的数据库类型
        """
        db_type = os.getenv('DATABASE_TYPE', 'mysql').lower()

        if db_type == 'sqlite':
            db_path = os.getenv('SQLITE_DB_PATH', 'data/data.db')
            logger.info(f"使用 SQLite 数据库: {db_path}")
            return SQLiteDatabase(db_path=db_path)

        elif db_type == 'mysql':
            # 验证必需的环境变量
            required_vars = {
                'MYSQL_HOST': os.getenv('MYSQL_HOST'),
                'MYSQL_PORT': os.getenv('MYSQL_PORT'),
                'MYSQL_USERNAME': os.getenv('MYSQL_USERNAME'),
                'MYSQL_PASSWORD': os.getenv('MYSQL_PASSWORD'),
                'MYSQL_DATABASE': os.getenv('MYSQL_DATABASE')
            }

            missing = [k for k, v in required_vars.items() if not v]
            if missing:
                raise ValueError(
                    f"MySQL 配置缺少必需的环境变量: {', '.join(missing)}"
                )

            # 使用异步MySQL实现（性能优化）
            pool_size = int(os.getenv('MYSQL_POOL_SIZE', '10'))  # 连接池大小
            max_overflow = int(os.getenv('MYSQL_MAX_OVERFLOW', '20'))  # 最大溢出连接
            pool_timeout = int(os.getenv('MYSQL_POOL_TIMEOUT', '30'))  # 连接池超时（秒）

            logger.info(f"使用异步 MySQL 数据库（连接池: {pool_size}+{max_overflow}）")
            return AsyncMySQLDatabase(  # 使用异步MySQL实现
                host=required_vars['MYSQL_HOST'],
                port=int(required_vars['MYSQL_PORT']),
                username=required_vars['MYSQL_USERNAME'],
                password=required_vars['MYSQL_PASSWORD'],
                database=required_vars['MYSQL_DATABASE'],
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_timeout=pool_timeout
            )

        else:
            raise ValueError(
                f"不支持的数据库类型: {db_type}. "
                f"支持的类型: {DatabaseFactory.SUPPORTED_DATABASES}"
            )
