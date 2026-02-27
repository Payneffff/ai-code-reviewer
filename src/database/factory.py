"""
Database factory
数据库工厂，创建 MySQL 数据库实例
"""

import os

from dotenv import load_dotenv

from src.database.unified_impl import UnifiedDatabase
from src.utils.log import logger

load_dotenv("config/.env")


class DatabaseFactory:
    """数据库工厂类"""

    _instance: UnifiedDatabase | None = None
    _connected: bool = False

    @classmethod
    def create_database(cls) -> UnifiedDatabase:
        """
        根据配置创建数据库实例（单例模式）

        Returns:
            UnifiedDatabase: 数据库实例（单例）

        Raises:
            ValueError: 配置缺失
        """
        if cls._instance is not None:
            return cls._instance

        return cls._create_new_instance()

    @classmethod
    def _create_new_instance(cls) -> UnifiedDatabase:
        """创建新的数据库实例"""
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
        logger.info(f"使用 MySQL 数据库: {host}:{port}/{database}")
        cls._instance = UnifiedDatabase(database_url=database_url)

        return cls._instance

    @classmethod
    async def connect(cls) -> None:
        """连接数据库（仅首次调用时实际连接）"""
        if cls._connected:
            return
        db = cls.create_database()
        await db.connect()
        cls._connected = True

    @classmethod
    async def disconnect(cls) -> None:
        """断开数据库连接"""
        if cls._instance and cls._connected:
            await cls._instance.disconnect()
            cls._connected = False

    @classmethod
    def get_instance(cls) -> UnifiedDatabase:
        """获取数据库实例（必须已初始化）"""
        if cls._instance is None:
            return cls.create_database()
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """重置单例（仅用于测试）"""
        cls._instance = None
        cls._connected = False

    @classmethod
    def reset_for_subprocess(cls) -> None:
        """重置单例用于子进程（子进程需要重新建立数据库连接）"""
        cls._instance = None
        cls._connected = False
