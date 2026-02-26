"""
Database factory
数据库工厂，根据配置创建数据库实例
支持使用 databases 库的统一异步 API
"""

import os

from dotenv import load_dotenv

from src.database.base import BaseDatabase
from src.database.unified_impl import UnifiedDatabase
from src.utils.log import logger

load_dotenv("config/.env")


class DatabaseFactory:
    """数据库工厂类"""

    SUPPORTED_DATABASES = {"sqlite", "mysql"}

    @staticmethod
    def create_database() -> BaseDatabase:
        """
        根据配置创建数据库实例
        Create database instance based on configuration

        使用 databases 库提供统一的异步 API：
        - MySQL: mysql+aiomysql://user:pass@host:port/db
        - SQLite: sqlite+aiosqlite:///path/to/db.sqlite

        Returns:
            BaseDatabase: 数据库实例

        Raises:
            ValueError: 不支持的数据库类型
        """
        db_type = os.getenv("DATABASE_TYPE", "mysql").lower()

        if db_type == "sqlite":
            db_path = os.getenv("SQLITE_DB_PATH", "data/data.db")
            database_url = f"sqlite+aiosqlite:///{db_path}"
            logger.info(f"使用 SQLite 数据库 (统一 API): {db_path}")
            return UnifiedDatabase(database_url=database_url)

        elif db_type == "mysql":
            required_vars = {
                "MYSQL_HOST": os.getenv("MYSQL_HOST"),
                "MYSQL_PORT": os.getenv("MYSQL_PORT"),
                "MYSQL_USERNAME": os.getenv("MYSQL_USERNAME"),
                "MYSQL_PASSWORD": os.getenv("MYSQL_PASSWORD"),
                "MYSQL_DATABASE": os.getenv("MYSQL_DATABASE"),
            }

            missing = [k for k, v in required_vars.items() if not v]
            if missing:
                raise ValueError(f"MySQL 配置缺少必需的环境变量: {', '.join(missing)}")

            host = required_vars["MYSQL_HOST"]
            port = required_vars["MYSQL_PORT"]
            username = required_vars["MYSQL_USERNAME"]
            password = required_vars["MYSQL_PASSWORD"]
            database = required_vars["MYSQL_DATABASE"]

            database_url = f"mysql+aiomysql://{username}:{password}@{host}:{port}/{database}?charset=utf8mb4"
            logger.info(f"使用 MySQL 数据库 (统一 API): {host}:{port}/{database}")
            return UnifiedDatabase(database_url=database_url)

        else:
            raise ValueError(f"不支持的数据库类型: {db_type}. 支持的类型: {DatabaseFactory.SUPPORTED_DATABASES}")
