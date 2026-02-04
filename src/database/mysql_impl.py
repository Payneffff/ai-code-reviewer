"""
MySQL database implementation
MySQL 数据库实现，处理 MySQL 特定语法
"""

import pymysql
from typing import Optional, List
import pandas as pd

from src.database.base import BaseDatabase
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.utils.log import logger


class MySQLDatabase(BaseDatabase):
    """MySQL 数据库实现"""

    def __init__(self, host: str, port: int, username: str, password: str, database: str):
        """
        初始化 MySQL 数据库

        Args:
            host: MySQL 主机地址
            port: MySQL 端口
            username: 用户名
            password: 密码
            database: 数据库名称
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database
        self.connection_params = {
            'host': host,
            'port': port,
            'user': username,
            'password': password,
            'database': database,
            'charset': 'utf8mb4',
            'autocommit': True
        }

    def _get_connection(self):
        """获取 MySQL 连接"""
        return pymysql.connect(**self.connection_params)

    def init_db(self) -> None:
        """初始化数据库表结构"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # 创建 mr_review_log 表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mr_review_log (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    project_name VARCHAR(255),
                    author VARCHAR(100),
                    source_branch VARCHAR(255),
                    target_branch VARCHAR(255),
                    updated_at BIGINT,
                    commit_messages TEXT,
                    score INT,
                    url VARCHAR(500),
                    review_result TEXT,
                    additions INT DEFAULT 0,
                    deletions INT DEFAULT 0
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            ''')

            # 创建 push_review_log 表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS push_review_log (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    project_name VARCHAR(255),
                    author VARCHAR(100),
                    branch VARCHAR(255),
                    updated_at BIGINT,
                    commit_messages TEXT,
                    score INT,
                    review_result TEXT,
                    additions INT DEFAULT 0,
                    deletions INT DEFAULT 0
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            ''')

            # 检查并添加缺失的列（向后兼容）
            tables = ["mr_review_log", "push_review_log"]
            columns = ["additions", "deletions"]
            for table in tables:
                cursor.execute(f"SHOW COLUMNS FROM {table}")
                current_columns = [col[0] for col in cursor.fetchall()]
                for column in columns:
                    if column not in current_columns:
                        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} INT DEFAULT 0")

            conn.commit()
            conn.close()
            logger.info(f"MySQL 数据库初始化成功: {self.host}:{self.port}/{self.database}")
        except Exception as e:
            logger.error(f"MySQL database initialization failed: {e}")
            raise

    def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """插入 MR 审查记录"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO mr_review_log
                (project_name, author, source_branch, target_branch, updated_at,
                 commit_messages, score, url, review_result, additions, deletions)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''',
            (entity.project_name, entity.author, entity.source_branch,
             entity.target_branch, entity.updated_at, entity.commit_messages,
             entity.score, entity.url, entity.review_result,
             entity.additions, entity.deletions))
            conn.commit()
            conn.close()
        except Exception as e:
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
            conn = self._get_connection()
            query = """
                SELECT project_name, author, source_branch, target_branch, updated_at,
                       commit_messages, score, url, review_result, additions, deletions
                FROM mr_review_log
                WHERE 1=1
            """
            params = []

            if authors:
                placeholders = ','.join(['%s'] * len(authors))
                query += f" AND author IN ({placeholders})"
                params.extend(authors)

            if project_names:
                placeholders = ','.join(['%s'] * len(project_names))
                query += f" AND project_name IN ({placeholders})"
                params.extend(project_names)

            if updated_at_gte is not None:
                query += " AND updated_at >= %s"
                params.append(updated_at_gte)

            if updated_at_lte is not None:
                query += " AND updated_at <= %s"
                params.append(updated_at_lte)

            query += " ORDER BY updated_at DESC"

            df = pd.read_sql_query(sql=query, con=conn, params=params)
            conn.close()
            return df
        except Exception as e:
            logger.error(f"Error retrieving MR review logs: {e}")
            return pd.DataFrame()

    def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """插入 Push 审查记录"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO push_review_log
                (project_name, author, branch, updated_at, commit_messages,
                 score, review_result, additions, deletions)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''',
            (entity.project_name, entity.author, entity.branch,
             entity.updated_at, entity.commit_messages, entity.score,
             entity.review_result, entity.additions, entity.deletions))
            conn.commit()
            conn.close()
        except Exception as e:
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
            conn = self._get_connection()
            query = """
                SELECT project_name, author, branch, updated_at, commit_messages,
                       score, review_result, additions, deletions
                FROM push_review_log
                WHERE 1=1
            """
            params = []

            if authors:
                placeholders = ','.join(['%s'] * len(authors))
                query += f" AND author IN ({placeholders})"
                params.extend(authors)

            if project_names:
                placeholders = ','.join(['%s'] * len(project_names))
                query += f" AND project_name IN ({placeholders})"
                params.extend(project_names)

            if updated_at_gte is not None:
                query += " AND updated_at >= %s"
                params.append(updated_at_gte)

            if updated_at_lte is not None:
                query += " AND updated_at <= %s"
                params.append(updated_at_lte)

            query += " ORDER BY updated_at DESC"

            df = pd.read_sql_query(sql=query, con=conn, params=params)
            conn.close()
            return df
        except Exception as e:
            logger.error(f"Error retrieving push review logs: {e}")
            return pd.DataFrame()

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"MySQL connection test failed: {e}")
            return False
