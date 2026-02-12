"""
Database package for multi-database support
支持多种数据库：SQLite, MySQL
"""

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory

__all__ = ["BaseDatabase", "DatabaseFactory"]
