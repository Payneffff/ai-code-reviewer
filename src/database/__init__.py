"""
Database package for MySQL support
使用 databases 库提供统一的异步 API：
- MySQL: mysql+aiomysql://user:pass@host:port/db
"""

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.database.unified_impl import UnifiedDatabase

__all__ = ["BaseDatabase", "DatabaseFactory", "UnifiedDatabase"]
