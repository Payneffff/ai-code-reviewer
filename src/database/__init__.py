"""
Database package for multi-database support
支持多种数据库：SQLite, MySQL

使用 databases 库提供统一的异步 API：
- MySQL: mysql+aiomysql://user:pass@host:port/db
- SQLite: sqlite+aiosqlite:///path/to/db.sqlite
"""

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.database.unified_impl import UnifiedDatabase

__all__ = ["BaseDatabase", "DatabaseFactory", "UnifiedDatabase"]
