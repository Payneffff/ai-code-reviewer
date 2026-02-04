"""
SQLite database implementation
SQLite 数据库实现，封装现有的 SQLite 逻辑
"""

import sqlite3
import os
from typing import Optional, List
import pandas as pd

from src.database.base import BaseDatabase
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.utils.log import logger


class SQLiteDatabase(BaseDatabase):
    """SQLite 数据库实现"""

    def __init__(self, db_path: str = "data/data.db"):
        """
        初始化 SQLite 数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        # 确保数据目录存在
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    def init_db(self) -> None:
        """初始化数据库表结构"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                        CREATE TABLE IF NOT EXISTS mr_review_log (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            project_name TEXT,
                            author TEXT,
                            source_branch TEXT,
                            target_branch TEXT,
                            updated_at INTEGER,
                            commit_messages TEXT,
                            score INTEGER,
                            url TEXT,
                            review_result TEXT,
                            additions INTEGER DEFAULT 0,
                            deletions INTEGER DEFAULT 0
                        )
                    ''')
                cursor.execute('''
                        CREATE TABLE IF NOT EXISTS push_review_log (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            project_name TEXT,
                            author TEXT,
                            branch TEXT,
                            updated_at INTEGER,
                            commit_messages TEXT,
                            score INTEGER,
                            review_result TEXT,
                            additions INTEGER DEFAULT 0,
                            deletions INTEGER DEFAULT 0
                        )
                    ''')
                # 确保旧版本的表添加additions、deletions列
                tables = ["mr_review_log", "push_review_log"]
                columns = ["additions", "deletions"]
                for table in tables:
                    cursor.execute(f"PRAGMA table_info({table})")
                    current_columns = [col[1] for col in cursor.fetchall()]
                    for column in columns:
                        if column not in current_columns:
                            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} INTEGER DEFAULT 0")
                conn.commit()
                logger.info(f"SQLite 数据库初始化成功: {self.db_path}")
        except sqlite3.DatabaseError as e:
            logger.error(f"Database initialization failed: {e}")
            raise

    def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """插入 MR 审查记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                                INSERT INTO mr_review_log
                                (project_name, author, source_branch, target_branch, updated_at,
                                 commit_messages, score, url, review_result, additions, deletions)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''',
                               (entity.project_name, entity.author, entity.source_branch,
                                entity.target_branch, entity.updated_at, entity.commit_messages,
                                entity.score, entity.url, entity.review_result,
                                entity.additions, entity.deletions))
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting MR review log: {e}")
            raise

    def get_mr_review_logs(
        self,
        authors: Optional[List[str]] = None,
        project_names: Optional[List[str]] = None,
        updated_at_gte: Optional[int] = None,
        updated_at_lte: Optional[int] = None
    ) -> pd.DataFrame:
        """查询 MR 审查记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = """
                            SELECT project_name, author, source_branch, target_branch, updated_at,
                                   commit_messages, score, url, review_result, additions, deletions
                            FROM mr_review_log
                            WHERE 1=1
                            """
                params = []

                if authors:
                    placeholders = ','.join(['?'] * len(authors))
                    query += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ','.join(['?'] * len(project_names))
                    query += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if updated_at_gte is not None:
                    query += " AND updated_at >= ?"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    query += " AND updated_at <= ?"
                    params.append(updated_at_lte)

                query += " ORDER BY updated_at DESC"
                df = pd.read_sql_query(sql=query, con=conn, params=params)
            return df
        except sqlite3.DatabaseError as e:
            logger.error(f"Error retrieving MR review logs: {e}")
            return pd.DataFrame()

    def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """插入 Push 审查记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                                INSERT INTO push_review_log
                                (project_name, author, branch, updated_at, commit_messages,
                                 score, review_result, additions, deletions)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''',
                               (entity.project_name, entity.author, entity.branch,
                                entity.updated_at, entity.commit_messages, entity.score,
                                entity.review_result, entity.additions, entity.deletions))
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting push review log: {e}")
            raise

    def get_push_review_logs(
        self,
        authors: Optional[List[str]] = None,
        project_names: Optional[List[str]] = None,
        updated_at_gte: Optional[int] = None,
        updated_at_lte: Optional[int] = None
    ) -> pd.DataFrame:
        """查询 Push 审查记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = """
                    SELECT project_name, author, branch, updated_at, commit_messages,
                           score, review_result, additions, deletions
                    FROM push_review_log
                    WHERE 1=1
                """
                params = []

                if authors:
                    placeholders = ','.join(['?'] * len(authors))
                    query += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ','.join(['?'] * len(project_names))
                    query += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if updated_at_gte is not None:
                    query += " AND updated_at >= ?"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    query += " AND updated_at <= ?"
                    params.append(updated_at_lte)

                query += " ORDER BY updated_at DESC"

                df = pd.read_sql_query(sql=query, con=conn, params=params)
                return df
        except sqlite3.DatabaseError as e:
            logger.error(f"Error retrieving push review logs: {e}")
            return pd.DataFrame()

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                return True
        except Exception as e:
            logger.error(f"SQLite connection test failed: {e}")
            return False
