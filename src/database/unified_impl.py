"""
Unified Database Implementation using databases library
统一数据库实现 - 使用 databases 库提供统一的异步 API
支持 MySQL (aiomysql) 和 SQLite (aiosqlite)
"""

import json
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any

import pandas as pd
from databases import Database
from sqlalchemy import text

from src.database.base import BaseDatabase
from src.entity.issue_entity import FalsePositiveRuleEntity, IssueEntity
from src.entity.project_entity import ProjectEntity
from src.entity.report_entity import ReportEntity
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.entity.user_entity import ProjectMemberEntity, UserEntity
from src.utils.log import logger


class DatabaseType(Enum):
    MYSQL = "mysql"
    SQLITE = "sqlite"


class SQLDialect(ABC):
    """SQL 方言抽象基类"""

    @abstractmethod
    def get_placeholder(self) -> str:
        """获取参数占位符"""
        pass

    @abstractmethod
    def get_primary_key_auto(self) -> str:
        """获取自增主键语法（完整）"""
        pass

    @abstractmethod
    def get_upsert_project(self) -> str:
        """获取项目插入/更新 SQL"""
        pass

    @abstractmethod
    def get_upsert_member(self) -> str:
        """获取成员插入/更新 SQL"""
        pass

    @abstractmethod
    def get_create_table_suffix(self) -> str:
        """获取建表后缀"""
        pass

    @abstractmethod
    def format_query(self, sql: str) -> str:
        """格式化查询语句"""
        pass

    @abstractmethod
    def get_tinyint_type(self) -> str:
        """获取布尔类型"""
        pass


class MySQLDialect(SQLDialect):
    """MySQL 方言"""

    def get_placeholder(self) -> str:
        return "%s"

    def get_primary_key_auto(self) -> str:
        return "INT AUTO_INCREMENT PRIMARY KEY"

    def get_upsert_project(self) -> str:
        return """
            ON DUPLICATE KEY UPDATE
                url = VALUES(url),
                description = VALUES(description),
                avatar_url = VALUES(avatar_url),
                namespace = VALUES(namespace),
                updated_at = VALUES(updated_at),
                last_activity_at = VALUES(last_activity_at),
                repository_url = VALUES(repository_url),
                default_branch = VALUES(default_branch),
                developers = VALUES(developers),
                stats = VALUES(stats),
                language = VALUES(language),
                architecture = VALUES(architecture)
        """

    def get_upsert_member(self) -> str:
        return """
            ON DUPLICATE KEY UPDATE
                access_level = VALUES(access_level),
                source = VALUES(source),
                synced_at = VALUES(synced_at)
        """

    def get_create_table_suffix(self) -> str:
        return "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"

    def format_query(self, sql: str) -> str:
        return sql

    def get_tinyint_type(self) -> str:
        return "TINYINT(1)"


class SQLiteDialect(SQLDialect):
    """SQLite 方言"""

    def get_placeholder(self) -> str:
        return "?"

    def get_primary_key_auto(self) -> str:
        return "INTEGER PRIMARY KEY AUTOINCREMENT"

    def get_upsert_project(self) -> str:
        return """
            ON CONFLICT(name) DO UPDATE SET
                url = excluded.url,
                description = excluded.description,
                avatar_url = excluded.avatar_url,
                namespace = excluded.namespace,
                updated_at = excluded.updated_at,
                last_activity_at = excluded.last_activity_at,
                repository_url = excluded.repository_url,
                default_branch = excluded.default_branch,
                developers = excluded.developers,
                stats = excluded.stats,
                language = excluded.language,
                architecture = excluded.architecture
        """

    def get_upsert_member(self) -> str:
        return ""

    def get_create_table_suffix(self) -> str:
        return ""

    def format_query(self, sql: str) -> str:
        return sql.replace("%s", "?")

    def get_tinyint_type(self) -> str:
        return "BOOLEAN"


class UnifiedDatabase(BaseDatabase):
    """统一数据库实现 - 使用 databases 库"""

    def __init__(self, database_url: str):
        """
        初始化统一数据库

        Args:
            database_url: 数据库 URL
                - MySQL: mysql+aiomysql://user:pass@host:port/db
                - SQLite: sqlite+aiosqlite:///path/to/db.sqlite
        """
        self.database_url = database_url
        self.database = Database(database_url)

        if database_url.startswith("mysql"):
            self.db_type = DatabaseType.MYSQL
            self.dialect = MySQLDialect()
        elif database_url.startswith("sqlite"):
            self.db_type = DatabaseType.SQLITE
            self.dialect = SQLiteDialect()
        else:
            raise ValueError(f"Unsupported database URL: {database_url}")

        logger.info(f"UnifiedDatabase initialized with {self.db_type.value}")

    async def connect(self) -> None:
        """连接数据库"""
        await self.database.connect()
        logger.info(f"Connected to {self.db_type.value} database")

    async def disconnect(self) -> None:
        """断开数据库连接"""
        await self.database.disconnect()
        logger.info(f"Disconnected from {self.db_type.value} database")

    async def init_db(self) -> None:
        """初始化数据库表结构"""
        await self._create_mr_review_log_table()
        await self._create_push_review_log_table()
        await self._create_projects_table()
        await self._create_file_review_log_table()
        await self._create_users_table()
        await self._create_project_members_table()
        await self._create_chat_tables()
        await self._create_review_issues_table()
        await self._create_false_positive_rules_table()
        await self._create_report_records_table()
        await self._create_review_rules_table()
        await self._create_review_strategies_table()
        logger.info(f"Database tables initialized for {self.db_type.value}")

    async def _execute(self, query: str, values: dict | None = None) -> Any:
        """执行 SQL 查询"""
        formatted_query = self.dialect.format_query(query)
        return await self.database.execute(text(formatted_query), values)

    async def _fetch_all(self, query: str, values: dict | None = None) -> list:
        """获取所有结果"""
        formatted_query = self.dialect.format_query(query)
        return await self.database.fetch_all(text(formatted_query), values)

    async def _fetch_one(self, query: str, values: dict | None = None) -> Any:
        """获取单个结果"""
        formatted_query = self.dialect.format_query(query)
        return await self.database.fetch_one(text(formatted_query), values)

    async def _create_mr_review_log_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS mr_review_log (
                id {pk_auto},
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
                deletions INT DEFAULT 0,
                status VARCHAR(50) DEFAULT 'pending',
                processed_by VARCHAR(100),
                processed_at BIGINT,
                process_note TEXT
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_mr_updated ON mr_review_log(updated_at DESC)")

    async def _create_push_review_log_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS push_review_log (
                id {pk_auto},
                project_name VARCHAR(255),
                author VARCHAR(100),
                branch VARCHAR(255),
                updated_at BIGINT,
                commit_messages TEXT,
                score INT,
                review_result TEXT,
                additions INT DEFAULT 0,
                deletions INT DEFAULT 0,
                url VARCHAR(500),
                status VARCHAR(50) DEFAULT 'pending',
                processed_by VARCHAR(100),
                processed_at BIGINT,
                process_note TEXT
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_push_updated ON push_review_log(updated_at DESC)")

    async def _create_projects_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        tinyint_type = self.dialect.get_tinyint_type()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS projects (
                id {pk_auto},
                name VARCHAR(255) NOT NULL UNIQUE,
                url VARCHAR(500),
                description TEXT,
                avatar_url VARCHAR(500),
                namespace VARCHAR(255),
                created_at BIGINT DEFAULT 0,
                updated_at BIGINT DEFAULT 0,
                last_activity_at BIGINT DEFAULT 0,
                repository_url VARCHAR(500),
                default_branch VARCHAR(100),
                developers TEXT,
                stats TEXT,
                gitlab_project_id INT,
                language VARCHAR(100),
                architecture VARCHAR(100),
                custom_system_prompt TEXT,
                custom_user_prompt TEXT,
                use_custom_prompt {tinyint_type} DEFAULT 0
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name)")

    async def _create_file_review_log_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS file_review_log (
                id {pk_auto},
                project_id INT NOT NULL,
                project_name VARCHAR(255) NOT NULL,
                user_id VARCHAR(100) NOT NULL,
                branch VARCHAR(255) NOT NULL,
                file_paths TEXT NOT NULL,
                review_result TEXT,
                score FLOAT,
                file_count INT DEFAULT 1,
                additions INT DEFAULT 0,
                deletions INT DEFAULT 0,
                created_at BIGINT,
                status VARCHAR(50) DEFAULT 'pending',
                processed_by VARCHAR(100),
                processed_at BIGINT,
                process_note TEXT
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_file_review_project ON file_review_log(project_id)")

    async def _create_users_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        tinyint_type = self.dialect.get_tinyint_type()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS users (
                id {pk_auto},
                username VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100),
                email VARCHAR(100),
                avatar_url VARCHAR(500),
                role VARCHAR(20) DEFAULT 'user',
                is_active {tinyint_type} DEFAULT 1,
                created_at BIGINT,
                updated_at BIGINT,
                last_login_at BIGINT
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")

    async def _create_project_members_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS project_members (
                id {pk_auto},
                project_id INT NOT NULL,
                user_id INT NOT NULL,
                username VARCHAR(100) NOT NULL,
                access_level INT DEFAULT 30,
                source VARCHAR(20) DEFAULT 'commit',
                synced_at BIGINT,
                UNIQUE(project_id, user_id)
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_project_members_project ON project_members(project_id)")

    async def _create_chat_tables(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        tinyint_type = self.dialect.get_tinyint_type()
        suffix = self.dialect.get_create_table_suffix()

        await self._execute(f"""
            CREATE TABLE IF NOT EXISTS chat_review_sessions (
                id {pk_auto},
                session_id VARCHAR(255) UNIQUE NOT NULL,
                project_id INT NOT NULL,
                user_id VARCHAR(100) NOT NULL,
                branch VARCHAR(255),
                title VARCHAR(500),
                tags TEXT,
                created_at BIGINT,
                updated_at BIGINT,
                message_count INT DEFAULT 0,
                is_deleted {tinyint_type} DEFAULT 0
            ) {suffix}
        """)

        await self._execute(f"""
            CREATE TABLE IF NOT EXISTS chat_review_messages (
                id {pk_auto},
                session_id VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL,
                content TEXT NOT NULL,
                created_at BIGINT
            ) {suffix}
        """)

        await self._execute("CREATE INDEX IF NOT EXISTS idx_chat_sessions_project ON chat_review_sessions(project_id)")
        await self._execute("CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_review_messages(session_id)")

    async def _create_review_issues_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        tinyint_type = self.dialect.get_tinyint_type()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS review_issues (
                id {pk_auto},
                review_log_id INT NOT NULL,
                issue_type VARCHAR(20) NOT NULL,
                severity VARCHAR(10) NOT NULL,
                rule_id VARCHAR(50),
                title VARCHAR(200),
                description TEXT,
                file_path VARCHAR(500),
                line_number INT,
                suggestion TEXT,
                confidence DECIMAL(3,2),
                is_false_positive {tinyint_type} DEFAULT 0,
                created_at BIGINT,
                updated_at BIGINT
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_review_log ON review_issues(review_log_id)")

    async def _create_false_positive_rules_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS false_positive_rules (
                id {pk_auto},
                project_id INT,
                rule_id VARCHAR(50) NOT NULL,
                file_pattern VARCHAR(200),
                line_pattern VARCHAR(500),
                created_by INT,
                created_at BIGINT
            ) {suffix}
        """
        await self._execute(query)

    async def _create_report_records_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS report_records (
                id {pk_auto},
                report_type VARCHAR(20) NOT NULL,
                report_title VARCHAR(200) NOT NULL,
                report_content TEXT NOT NULL,
                start_time BIGINT NOT NULL,
                end_time BIGINT NOT NULL,
                generated_at BIGINT,
                summary TEXT,
                file_path VARCHAR(500),
                status VARCHAR(20) DEFAULT 'completed'
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_report_type ON report_records(report_type)")

    async def _create_review_rules_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        tinyint_type = self.dialect.get_tinyint_type()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS review_rules (
                id {pk_auto},
                name VARCHAR(255) NOT NULL,
                project_id INT,
                rule_type VARCHAR(20) NOT NULL,
                keywords TEXT,
                prompt_template TEXT NOT NULL,
                priority INT DEFAULT 0,
                enabled {tinyint_type} DEFAULT 1,
                created_at BIGINT
            ) {suffix}
        """
        await self._execute(query)
        await self._execute("CREATE INDEX IF NOT EXISTS idx_review_rules_project ON review_rules(project_id)")

    async def _create_review_strategies_table(self) -> None:
        pk_auto = self.dialect.get_primary_key_auto()
        tinyint_type = self.dialect.get_tinyint_type()
        suffix = self.dialect.get_create_table_suffix()
        query = f"""
            CREATE TABLE IF NOT EXISTS review_strategies (
                id {pk_auto},
                name VARCHAR(255) NOT NULL,
                description TEXT,
                trigger_conditions TEXT,
                review_depth VARCHAR(20) DEFAULT 'standard',
                focus_areas TEXT,
                strictness INT DEFAULT 5,
                project_id INT,
                branch_pattern VARCHAR(255),
                developer_level VARCHAR(20),
                enabled {tinyint_type} DEFAULT 1,
                created_at BIGINT
            ) {suffix}
        """
        await self._execute(query)

    async def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            await self._fetch_one("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False

    async def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """插入 MR 审查记录"""
        query = """
            INSERT INTO mr_review_log
            (project_name, author, source_branch, target_branch, updated_at,
             commit_messages, score, url, review_result, additions, deletions)
            VALUES (:project_name, :author, :source_branch, :target_branch, :updated_at,
                    :commit_messages, :score, :url, :review_result, :additions, :deletions)
        """
        values = {
            "project_name": entity.project_name,
            "author": entity.author,
            "source_branch": entity.source_branch,
            "target_branch": entity.target_branch,
            "updated_at": entity.updated_at,
            "commit_messages": entity.commit_messages,
            "score": entity.score,
            "url": entity.url,
            "review_result": entity.review_result,
            "additions": entity.additions,
            "deletions": entity.deletions,
        }
        await self._execute(query, values)

    async def get_mr_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 MR 审查记录"""
        where_clause = "WHERE 1=1"
        values = {}

        if authors:
            placeholders = ", ".join([f":author_{i}" for i in range(len(authors))])
            where_clause += f" AND author IN ({placeholders})"
            for i, author in enumerate(authors):
                values[f"author_{i}"] = author

        if project_names:
            placeholders = ", ".join([f":project_{i}" for i in range(len(project_names))])
            where_clause += f" AND project_name IN ({placeholders})"
            for i, name in enumerate(project_names):
                values[f"project_{i}"] = name

        if status:
            where_clause += " AND status = :status"
            values["status"] = status

        if updated_at_gte is not None:
            where_clause += " AND updated_at >= :updated_at_gte"
            values["updated_at_gte"] = updated_at_gte

        if updated_at_lte is not None:
            where_clause += " AND updated_at <= :updated_at_lte"
            values["updated_at_lte"] = updated_at_lte

        count_query = f"SELECT COUNT(*) as cnt FROM mr_review_log {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        query = f"""
            SELECT id, project_name, author, source_branch, target_branch, updated_at,
                   commit_messages, score, url, review_result, additions, deletions,
                   status, processed_by, processed_at, process_note
            FROM mr_review_log
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT :limit OFFSET :offset
        """
        values["limit"] = limit
        values["offset"] = offset

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            return df, total
        return pd.DataFrame(), total

    async def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """插入 Push 审查记录"""
        query = """
            INSERT INTO push_review_log
            (project_name, author, branch, updated_at, commit_messages,
             score, review_result, additions, deletions, url)
            VALUES (:project_name, :author, :branch, :updated_at, :commit_messages,
                    :score, :review_result, :additions, :deletions, :url)
        """
        values = {
            "project_name": entity.project_name,
            "author": entity.author,
            "branch": entity.branch,
            "updated_at": entity.updated_at,
            "commit_messages": entity.commit_messages,
            "score": entity.score,
            "review_result": entity.review_result,
            "additions": entity.additions,
            "deletions": entity.deletions,
            "url": entity.url,
        }
        await self._execute(query, values)

    async def get_push_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 Push 审查记录"""
        where_clause = "WHERE 1=1"
        values = {}

        if authors:
            placeholders = ", ".join([f":author_{i}" for i in range(len(authors))])
            where_clause += f" AND author IN ({placeholders})"
            for i, author in enumerate(authors):
                values[f"author_{i}"] = author

        if project_names:
            placeholders = ", ".join([f":project_{i}" for i in range(len(project_names))])
            where_clause += f" AND project_name IN ({placeholders})"
            for i, name in enumerate(project_names):
                values[f"project_{i}"] = name

        if status:
            where_clause += " AND status = :status"
            values["status"] = status

        if updated_at_gte is not None:
            where_clause += " AND updated_at >= :updated_at_gte"
            values["updated_at_gte"] = updated_at_gte

        if updated_at_lte is not None:
            where_clause += " AND updated_at <= :updated_at_lte"
            values["updated_at_lte"] = updated_at_lte

        count_query = f"SELECT COUNT(*) as cnt FROM push_review_log {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        query = f"""
            SELECT id, project_name, author, branch, updated_at, commit_messages,
                   score, url, review_result, additions, deletions,
                   status, processed_by, processed_at, process_note
            FROM push_review_log
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT :limit OFFSET :offset
        """
        values["limit"] = limit
        values["offset"] = offset

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            return df, total
        return pd.DataFrame(), total

    async def insert_project(self, project: ProjectEntity) -> int:
        """插入或更新项目"""
        upsert = self.dialect.get_upsert_project()
        query = f"""
            INSERT INTO projects
            (name, url, description, avatar_url, namespace, created_at, updated_at,
             last_activity_at, repository_url, default_branch, developers, stats, language, architecture)
            VALUES (:name, :url, :description, :avatar_url, :namespace, :created_at, :updated_at,
                    :last_activity_at, :repository_url, :default_branch, :developers, :stats, :language, :architecture)
            {upsert}
        """
        values = {
            "name": project.name,
            "url": project.url,
            "description": project.description,
            "avatar_url": project.avatar_url,
            "namespace": project.namespace,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "last_activity_at": project.last_activity_at,
            "repository_url": project.repository_url,
            "default_branch": project.default_branch,
            "developers": json.dumps(project.developers, ensure_ascii=False),
            "stats": json.dumps(project.stats, ensure_ascii=False),
            "language": project.language,
            "architecture": project.architecture,
        }
        await self._execute(query, values)

        result = await self._fetch_one("SELECT id FROM projects WHERE name = :name", {"name": project.name})
        return result["id"] if result else 0

    async def get_project(self, project_id: int) -> ProjectEntity | None:
        """根据 ID 获取项目"""
        query = """
            SELECT id, name, url, description, avatar_url, namespace,
                   created_at, updated_at, last_activity_at,
                   repository_url, default_branch, developers, stats, language, architecture
            FROM projects WHERE id = :project_id
        """
        row = await self._fetch_one(query, {"project_id": project_id})
        if row:
            return ProjectEntity(
                id=row["id"],
                name=row["name"],
                url=row["url"],
                description=row["description"],
                avatar_url=row["avatar_url"],
                namespace=row["namespace"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                last_activity_at=row["last_activity_at"],
                repository_url=row["repository_url"],
                default_branch=row["default_branch"],
                developers=json.loads(row["developers"]) if row["developers"] else [],
                stats=json.loads(row["stats"]) if row["stats"] else {},
                language=row["language"],
                architecture=row["architecture"],
            )
        return None

    async def get_project_by_name(self, name: str) -> ProjectEntity | None:
        """根据名称获取项目"""
        query = """
            SELECT id, name, url, description, avatar_url, namespace,
                   created_at, updated_at, last_activity_at,
                   repository_url, default_branch, developers, stats, language, architecture
            FROM projects WHERE name = :name
        """
        row = await self._fetch_one(query, {"name": name})
        if row:
            return ProjectEntity(
                id=row["id"],
                name=row["name"],
                url=row["url"],
                description=row["description"],
                avatar_url=row["avatar_url"],
                namespace=row["namespace"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                last_activity_at=row["last_activity_at"],
                repository_url=row["repository_url"],
                default_branch=row["default_branch"],
                developers=json.loads(row["developers"]) if row["developers"] else [],
                stats=json.loads(row["stats"]) if row["stats"] else {},
                language=row["language"],
                architecture=row["architecture"],
            )
        return None

    async def list_projects(
        self, limit: int = 50, offset: int = 0, search: str | None = None
    ) -> tuple[pd.DataFrame, int]:
        """获取项目列表"""
        where_clause = ""
        values = {"limit": limit, "offset": offset}

        if search:
            where_clause = "WHERE name LIKE :search"
            values["search"] = f"%{search}%"

        count_query = f"SELECT COUNT(*) as cnt FROM projects {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        query = f"""
            SELECT id, name, url, description, avatar_url, namespace,
                   created_at, updated_at, last_activity_at,
                   repository_url, default_branch, developers, stats, language, architecture
            FROM projects
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT :limit OFFSET :offset
        """

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            return df, total
        return pd.DataFrame(), total

    async def update_project(self, project: ProjectEntity) -> bool:
        """更新项目信息"""
        query = """
            UPDATE projects
            SET url = :url, description = :description, avatar_url = :avatar_url, namespace = :namespace,
                updated_at = :updated_at, last_activity_at = :last_activity_at, repository_url = :repository_url,
                default_branch = :default_branch, developers = :developers, stats = :stats,
                language = :language, architecture = :architecture
            WHERE id = :id
        """
        values = {
            "id": project.id,
            "url": project.url,
            "description": project.description,
            "avatar_url": project.avatar_url,
            "namespace": project.namespace,
            "updated_at": project.updated_at,
            "last_activity_at": project.last_activity_at,
            "repository_url": project.repository_url,
            "default_branch": project.default_branch,
            "developers": json.dumps(project.developers, ensure_ascii=False),
            "stats": json.dumps(project.stats, ensure_ascii=False),
            "language": project.language,
            "architecture": project.architecture,
        }
        result = await self._execute(query, values)
        return result.rowcount > 0 if hasattr(result, "rowcount") else True

    async def get_project_stats(self, project_id: int) -> dict:
        """获取项目统计信息"""
        project = await self.get_project(project_id)
        if not project:
            return {}

        mr_query = """
            SELECT COUNT(*) as review_count, COALESCE(AVG(score), 0) as average_score,
                   COALESCE(SUM(additions), 0) as total_additions,
                   COALESCE(SUM(deletions), 0) as total_deletions,
                   COUNT(DISTINCT author) as author_count
            FROM mr_review_log WHERE project_name = :project_name
        """
        mr_stats = await self._fetch_one(mr_query, {"project_name": project.name})

        push_query = """
            SELECT COUNT(*) as review_count, COALESCE(AVG(score), 0) as average_score,
                   COALESCE(SUM(additions), 0) as total_additions,
                   COALESCE(SUM(deletions), 0) as total_deletions,
                   COUNT(DISTINCT author) as author_count
            FROM push_review_log WHERE project_name = :project_name
        """
        push_stats = await self._fetch_one(push_query, {"project_name": project.name})

        total_reviews = (mr_stats["review_count"] or 0) + (push_stats["review_count"] or 0)
        weighted_avg = 0
        if total_reviews > 0:
            mr_avg = mr_stats["average_score"] or 0
            push_avg = push_stats["average_score"] or 0
            mr_count = mr_stats["review_count"] or 0
            push_count = push_stats["review_count"] or 0
            weighted_avg = (mr_avg * mr_count + push_avg * push_count) / total_reviews

        return {
            "review_count": total_reviews,
            "average_score": round(weighted_avg, 2) if weighted_avg else 0,
            "total_additions": (mr_stats["total_additions"] or 0) + (push_stats["total_additions"] or 0),
            "total_deletions": (mr_stats["total_deletions"] or 0) + (push_stats["total_deletions"] or 0),
            "total_lines": (mr_stats["total_additions"] or 0)
            + (push_stats["total_additions"] or 0)
            + (mr_stats["total_deletions"] or 0)
            + (push_stats["total_deletions"] or 0),
            "author_count": max(mr_stats["author_count"] or 0, push_stats["author_count"] or 0),
            "mr_review_count": mr_stats["review_count"] or 0,
            "push_review_count": push_stats["review_count"] or 0,
        }

    async def batch_get_project_stats(self, project_ids: list[int]) -> dict[int, dict]:
        """批量获取项目统计信息"""
        if not project_ids:
            return {}

        result = {}
        for project_id in project_ids:
            stats = await self.get_project_stats(project_id)
            result[project_id] = stats
        return result

    def init_chat_review_db(self) -> None:
        """初始化对话审查数据库表 - 已在 init_db 中处理"""
        pass

    async def insert_chat_session(
        self,
        session_id: str,
        project_id: int,
        user_id: str,
        branch: str | None = None,
        title: str | None = None,
        created_at: int | None = None,
    ) -> None:
        """插入对话会话"""
        query = """
            INSERT INTO chat_review_sessions
            (session_id, project_id, user_id, branch, title, created_at)
            VALUES (:session_id, :project_id, :user_id, :branch, :title, :created_at)
        """
        values = {
            "session_id": session_id,
            "project_id": project_id,
            "user_id": user_id,
            "branch": branch,
            "title": title,
            "created_at": created_at or int(time.time()),
        }
        await self._execute(query, values)

    async def get_chat_session(self, session_id: str) -> dict | None:
        """获取对话会话"""
        query = """
            SELECT session_id, project_id, user_id, branch, title,
                   created_at, updated_at, message_count
            FROM chat_review_sessions WHERE session_id = :session_id
        """
        row = await self._fetch_one(query, {"session_id": session_id})
        return dict(row) if row else None

    async def get_chat_sessions(
        self, project_id: int | None = None, user_id: str | None = None, limit: int = 50
    ) -> list[dict]:
        """获取对话会话列表"""
        where_clause = "WHERE 1=1"
        values = {"limit": limit}

        if project_id is not None:
            where_clause += " AND project_id = :project_id"
            values["project_id"] = project_id

        if user_id is not None:
            where_clause += " AND user_id = :user_id"
            values["user_id"] = user_id

        query = f"""
            SELECT session_id, project_id, user_id, branch, title, tags,
                   created_at, updated_at, message_count
            FROM chat_review_sessions
            {where_clause}
            ORDER BY updated_at DESC LIMIT :limit
        """

        rows = await self._fetch_all(query, values)
        sessions = []
        for row in rows:
            session = dict(row)
            if session.get("tags"):
                session["tags"] = json.loads(session["tags"])
            else:
                session["tags"] = []
            sessions.append(session)
        return sessions

    async def update_chat_session(
        self, session_id: str, title: str | None = None, updated_at: int | None = None, tags: str | None = None
    ) -> None:
        """更新对话会话"""
        if updated_at is not None:
            await self._execute(
                "UPDATE chat_review_sessions SET updated_at = :updated_at WHERE session_id = :session_id",
                {"updated_at": updated_at, "session_id": session_id},
            )

        if title is not None:
            await self._execute(
                "UPDATE chat_review_sessions SET title = :title WHERE session_id = :session_id",
                {"title": title, "session_id": session_id},
            )

        if tags is not None:
            await self._execute(
                "UPDATE chat_review_sessions SET tags = :tags WHERE session_id = :session_id",
                {"tags": tags, "session_id": session_id},
            )

        await self._execute(
            """
            UPDATE chat_review_sessions
            SET message_count = (
                SELECT COUNT(*) FROM chat_review_messages WHERE session_id = :session_id
            ) WHERE session_id = :session_id
            """,
            {"session_id": session_id},
        )

    def delete_chat_session(self, session_id: str) -> None:
        """删除对话会话 - 同步方法，需要异步包装"""
        import asyncio

        asyncio.get_event_loop().run_until_complete(self._delete_chat_session_async(session_id))

    async def _delete_chat_session_async(self, session_id: str) -> None:
        """异步删除对话会话"""
        await self._execute(
            "UPDATE chat_review_sessions SET is_deleted = 1 WHERE session_id = :session_id", {"session_id": session_id}
        )

    async def insert_chat_message(
        self, session_id: str, role: str, content: str, created_at: int | None = None
    ) -> None:
        """插入对话消息"""
        query = """
            INSERT INTO chat_review_messages
            (session_id, role, content, created_at)
            VALUES (:session_id, :role, :content, :created_at)
        """
        values = {
            "session_id": session_id,
            "role": role,
            "content": content,
            "created_at": created_at or int(time.time()),
        }
        await self._execute(query, values)

    async def get_chat_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> list[dict]:
        """获取会话的消息列表"""
        query = """
            SELECT role, content, created_at
            FROM chat_review_messages
            WHERE session_id = :session_id
            ORDER BY created_at ASC
            LIMIT :limit OFFSET :offset
        """
        values = {"session_id": session_id, "limit": limit, "offset": offset}
        rows = await self._fetch_all(query, values)
        return [dict(row) for row in rows]

    async def get_latest_session(self, project_id: int, user_id: str) -> dict | None:
        """获取用户的最新会话"""
        query = """
            SELECT session_id, project_id, user_id, branch, title, tags,
                   created_at, updated_at, message_count
            FROM chat_review_sessions
            WHERE project_id = :project_id AND user_id = :user_id AND is_deleted = 0
            ORDER BY updated_at DESC LIMIT 1
        """
        row = await self._fetch_one(query, {"project_id": project_id, "user_id": user_id})
        if row:
            session = dict(row)
            if session.get("tags"):
                session["tags"] = json.loads(session["tags"])
            else:
                session["tags"] = []
            return session
        return None

    async def search_chat_messages(self, session_id: str, keyword: str, limit: int = 20) -> list[dict]:
        """搜索会话中的消息"""
        query = """
            SELECT id, session_id, role, content, created_at
            FROM chat_review_messages
            WHERE session_id = :session_id AND content LIKE :keyword
            ORDER BY created_at DESC LIMIT :limit
        """
        values = {"session_id": session_id, "keyword": f"%{keyword}%", "limit": limit}
        rows = await self._fetch_all(query, values)
        return [dict(row) for row in rows]

    async def get_message_by_id(self, message_id: int) -> dict | None:
        """根据 ID 获取消息"""
        query = """
            SELECT id, session_id, role, content, created_at
            FROM chat_review_messages WHERE id = :message_id
        """
        row = await self._fetch_one(query, {"message_id": message_id})
        return dict(row) if row else None

    async def update_chat_message(self, message_id: int, content: str) -> bool:
        """更新对话消息"""
        await self._execute(
            "UPDATE chat_review_messages SET content = :content WHERE id = :message_id",
            {"content": content, "message_id": message_id},
        )
        await self._execute(
            """
            UPDATE chat_review_sessions
            SET updated_at = :updated_at
            WHERE session_id = (SELECT session_id FROM chat_review_messages WHERE id = :message_id)
            """,
            {"updated_at": int(time.time()), "message_id": message_id},
        )
        return True

    async def delete_chat_message(self, message_id: int) -> bool:
        """删除对话消息"""
        await self._execute("DELETE FROM chat_review_messages WHERE id = :message_id", {"message_id": message_id})
        return True

    async def get_all_tags(self, project_id: int, user_id: str) -> list[str]:
        """获取用户在项目中的所有标签"""
        sessions = await self.get_chat_sessions(project_id=project_id, user_id=user_id, limit=1000)
        all_tags = set()
        for session in sessions:
            tags = session.get("tags", [])
            all_tags.update(tags)
        return sorted(all_tags)

    def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
        """获取审查记录详情"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_review_log_detail_async(review_type, log_id))

    async def _get_review_log_detail_async(self, review_type: str, log_id: int) -> dict | None:
        """异步获取审查记录详情"""
        table_map = {"mr": "mr_review_log", "push": "push_review_log", "file": "file_review_log"}
        table = table_map.get(review_type)
        if not table:
            return None

        query = f"SELECT * FROM {table} WHERE id = :log_id"
        row = await self._fetch_one(query, {"log_id": log_id})
        if not row:
            return None

        detail = dict(row)
        if review_type == "file" and "file_paths" in detail:
            try:
                detail["file_paths"] = json.loads(detail["file_paths"])
            except (json.JSONDecodeError, TypeError):
                detail["file_paths"] = []

        if review_type == "file" and "user_id" in detail:
            detail["author"] = detail["user_id"]

        return detail

    def insert_file_review_log(
        self,
        project_id: int,
        project_name: str,
        user_id: str,
        branch: str,
        file_paths: list[str],
        review_result: str,
        score: float,
        additions: int = 0,
        deletions: int = 0,
        created_at: int | None = None,
    ) -> int:
        """插入文件审查记录"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(
            self._insert_file_review_log_async(
                project_id,
                project_name,
                user_id,
                branch,
                file_paths,
                review_result,
                score,
                additions,
                deletions,
                created_at,
            )
        )

    async def _insert_file_review_log_async(
        self,
        project_id: int,
        project_name: str,
        user_id: str,
        branch: str,
        file_paths: list[str],
        review_result: str,
        score: float,
        additions: int = 0,
        deletions: int = 0,
        created_at: int | None = None,
    ) -> int:
        """异步插入文件审查记录"""
        query = """
            INSERT INTO file_review_log
            (project_id, project_name, user_id, branch, file_paths,
             review_result, score, file_count, additions, deletions, created_at)
            VALUES (:project_id, :project_name, :user_id, :branch, :file_paths,
                    :review_result, :score, :file_count, :additions, :deletions, :created_at)
        """
        values = {
            "project_id": project_id,
            "project_name": project_name,
            "user_id": user_id,
            "branch": branch,
            "file_paths": json.dumps(file_paths),
            "review_result": review_result,
            "score": score,
            "file_count": len(file_paths) if isinstance(file_paths, (list, tuple)) else 0,
            "additions": additions,
            "deletions": deletions,
            "created_at": created_at or int(datetime.now(timezone.utc).timestamp()),
        }
        result = await self._execute(query, values)
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    async def get_file_review_logs(
        self,
        project_id: int | None = None,
        user_id: str | None = None,
        branch: str | None = None,
        status: str | None = None,
        project_names: list[str] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """获取文件审查记录"""
        where_clause = "WHERE 1=1"
        values = {"limit": limit, "offset": offset}

        if project_id is not None:
            where_clause += " AND project_id = :project_id"
            values["project_id"] = project_id

        if user_id:
            where_clause += " AND user_id = :user_id"
            values["user_id"] = user_id

        if branch:
            where_clause += " AND branch = :branch"
            values["branch"] = branch

        if status:
            where_clause += " AND status = :status"
            values["status"] = status

        if project_names:
            placeholders = ", ".join([f":project_{i}" for i in range(len(project_names))])
            where_clause += f" AND project_name IN ({placeholders})"
            for i, name in enumerate(project_names):
                values[f"project_{i}"] = name

        count_query = f"SELECT COUNT(*) as cnt FROM file_review_log {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        query = f"""
            SELECT id, project_id, project_name, user_id AS author, branch, file_paths,
                   review_result, score, file_count, additions, deletions, created_at,
                   status, processed_by, processed_at, process_note
            FROM file_review_log
            {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            if "file_paths" in df.columns:
                df["file_paths"] = df["file_paths"].apply(lambda x: json.loads(x) if x else [])
            return df, total
        return pd.DataFrame(), total

    async def update_review_log_status(
        self, review_type: str, log_id: int, status: str, processed_by: str, process_note: str | None = None
    ) -> bool:
        """更新审查日志的处理状态"""
        table_map = {"mr": "mr_review_log", "push": "push_review_log", "file": "file_review_log"}
        table = table_map.get(review_type)
        if not table:
            return False

        query = f"""
            UPDATE {table}
            SET status = :status, processed_by = :processed_by,
                processed_at = :processed_at, process_note = :process_note
            WHERE id = :log_id
        """
        values = {
            "status": status,
            "processed_by": processed_by,
            "processed_at": int(datetime.now(timezone.utc).timestamp()),
            "process_note": process_note,
            "log_id": log_id,
        }
        await self._execute(query, values)
        return True

    def create_user(self, user: UserEntity) -> int:
        """创建用户"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._create_user_async(user))

    async def _create_user_async(self, user: UserEntity) -> int:
        """异步创建用户"""
        current_time = int(time.time())
        query = """
            INSERT INTO users
            (username, password_hash, full_name, email, avatar_url, role, is_active, created_at, updated_at)
            VALUES (:username, :password_hash, :full_name, :email, :avatar_url, :role, :is_active, :created_at, :updated_at)
        """
        values = {
            "username": user.username,
            "password_hash": user.password_hash,
            "full_name": user.full_name,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "role": user.role,
            "is_active": 1 if user.is_active else 0,
            "created_at": user.created_at or current_time,
            "updated_at": user.updated_at or current_time,
        }
        try:
            result = await self._execute(query, values)
            return result.lastrowid if hasattr(result, "lastrowid") else 0
        except Exception:
            existing = await self._fetch_one(
                "SELECT id FROM users WHERE username = :username", {"username": user.username}
            )
            return existing["id"] if existing else 0

    def get_user_by_username(self, username: str) -> dict | None:
        """根据用户名获取用户"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_user_by_username_async(username))

    async def _get_user_by_username_async(self, username: str) -> dict | None:
        """异步根据用户名获取用户"""
        query = """
            SELECT id, username, password_hash, full_name, email, avatar_url,
                   role, is_active, created_at, updated_at, last_login_at
            FROM users WHERE username = :username
        """
        row = await self._fetch_one(query, {"username": username})
        return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> dict | None:
        """根据 ID 获取用户"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_user_by_id_async(user_id))

    async def _get_user_by_id_async(self, user_id: int) -> dict | None:
        """异步根据 ID 获取用户"""
        query = """
            SELECT id, username, password_hash, full_name, email, avatar_url,
                   role, is_active, created_at, updated_at, last_login_at
            FROM users WHERE id = :user_id
        """
        row = await self._fetch_one(query, {"user_id": user_id})
        return dict(row) if row else None

    def get_all_users(
        self, limit: int = 50, offset: int = 0, include_inactive: bool = False
    ) -> tuple[pd.DataFrame, int]:
        """获取所有用户列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_all_users_async(limit, offset, include_inactive))

    async def _get_all_users_async(self, limit: int, offset: int, include_inactive: bool) -> tuple[pd.DataFrame, int]:
        """异步获取所有用户列表"""
        where_clause = "" if include_inactive else "WHERE is_active = 1"
        values = {"limit": limit, "offset": offset}

        count_query = f"SELECT COUNT(*) as cnt FROM users {where_clause}"
        result = await self._fetch_one(
            count_query, values if not include_inactive else {"limit": limit, "offset": offset}
        )
        total = result["cnt"] if result else 0

        query = f"""
            SELECT id, username, full_name, email, avatar_url, role,
                   is_active, created_at, updated_at, last_login_at
            FROM users
            {where_clause}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """

        rows = await self._fetch_all(query, values)
        if rows:
            return pd.DataFrame([dict(row) for row in rows]), total
        return pd.DataFrame(), total

    def update_user_password(self, user_id: int, password_hash: str) -> bool:
        """更新用户密码"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._update_user_password_async(user_id, password_hash))

    async def _update_user_password_async(self, user_id: int, password_hash: str) -> bool:
        """异步更新用户密码"""
        query = "UPDATE users SET password_hash = :password_hash, updated_at = :updated_at WHERE id = :user_id"
        values = {"password_hash": password_hash, "updated_at": int(time.time()), "user_id": user_id}
        await self._execute(query, values)
        return True

    def update_user_login_time(self, user_id: int) -> bool:
        """更新用户最后登录时间"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._update_user_login_time_async(user_id))

    async def _update_user_login_time_async(self, user_id: int) -> bool:
        """异步更新用户最后登录时间"""
        query = "UPDATE users SET last_login_at = :last_login_at WHERE id = :user_id"
        values = {"last_login_at": int(time.time()), "user_id": user_id}
        await self._execute(query, values)
        return True

    def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """切换用户启用状态"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._toggle_user_active_async(user_id, is_active))

    async def _toggle_user_active_async(self, user_id: int, is_active: bool) -> bool:
        """异步切换用户启用状态"""
        query = "UPDATE users SET is_active = :is_active, updated_at = :updated_at WHERE id = :user_id"
        values = {"is_active": 1 if is_active else 0, "updated_at": int(time.time()), "user_id": user_id}
        await self._execute(query, values)
        return True

    def add_project_member(self, member: ProjectMemberEntity) -> bool:
        """添加项目成员"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._add_project_member_async(member))

    async def _add_project_member_async(self, member: ProjectMemberEntity) -> bool:
        """异步添加项目成员"""
        if self.db_type == DatabaseType.MYSQL:
            query = """
                INSERT INTO project_members
                (project_id, user_id, username, access_level, source, synced_at)
                VALUES (:project_id, :user_id, :username, :access_level, :source, :synced_at)
                ON DUPLICATE KEY UPDATE
                    access_level = VALUES(access_level),
                    source = VALUES(source),
                    synced_at = VALUES(synced_at)
            """
        else:
            query = """
                INSERT OR REPLACE INTO project_members
                (project_id, user_id, username, access_level, source, synced_at)
                VALUES (:project_id, :user_id, :username, :access_level, :source, :synced_at)
            """
        values = {
            "project_id": member.project_id,
            "user_id": member.user_id,
            "username": member.username,
            "access_level": member.access_level,
            "source": member.source,
            "synced_at": member.synced_at or int(time.time()),
        }
        await self._execute(query, values)
        return True

    def get_user_projects(self, user_id: int) -> list[dict]:
        """获取用户关联的项目列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_user_projects_async(user_id))

    async def _get_user_projects_async(self, user_id: int) -> list[dict]:
        """异步获取用户关联的项目列表"""
        query = """
            SELECT p.id, p.name, p.url, p.description, p.avatar_url,
                   p.namespace, p.created_at, p.updated_at,
                   pm.access_level, pm.source as member_source, pm.synced_at as member_synced_at
            FROM projects p
            INNER JOIN project_members pm ON p.id = pm.project_id
            WHERE pm.user_id = :user_id
            ORDER BY p.updated_at DESC
        """
        rows = await self._fetch_all(query, {"user_id": user_id})
        return [dict(row) for row in rows]

    def get_project_members(self, project_id: int) -> list[dict]:
        """获取项目的成员列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_project_members_async(project_id))

    async def _get_project_members_async(self, project_id: int) -> list[dict]:
        """异步获取项目的成员列表"""
        query = """
            SELECT pm.id, pm.project_id, pm.user_id, pm.username,
                   pm.access_level, pm.source, pm.synced_at,
                   u.full_name, u.email, u.avatar_url, u.is_active
            FROM project_members pm
            LEFT JOIN users u ON pm.user_id = u.id
            WHERE pm.project_id = :project_id
            ORDER BY pm.access_level DESC, pm.username
        """
        rows = await self._fetch_all(query, {"project_id": project_id})
        return [dict(row) for row in rows]

    def check_project_membership(self, user_id: int, project_id: int) -> bool:
        """检查用户是否是项目成员"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._check_project_membership_async(user_id, project_id))

    async def _check_project_membership_async(self, user_id: int, project_id: int) -> bool:
        """异步检查用户是否是项目成员"""
        query = "SELECT COUNT(*) as cnt FROM project_members WHERE project_id = :project_id AND user_id = :user_id"
        result = await self._fetch_one(query, {"project_id": project_id, "user_id": user_id})
        return (result["cnt"] if result else 0) > 0

    def update_project_member_access(self, project_id: int, user_id: int, access_level: int) -> bool:
        """更新项目成员权限级别"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(
            self._update_project_member_access_async(project_id, user_id, access_level)
        )

    async def _update_project_member_access_async(self, project_id: int, user_id: int, access_level: int) -> bool:
        """异步更新项目成员权限级别"""
        query = """
            UPDATE project_members
            SET access_level = :access_level, synced_at = :synced_at
            WHERE project_id = :project_id AND user_id = :user_id
        """
        values = {
            "access_level": access_level,
            "synced_at": int(time.time()),
            "project_id": project_id,
            "user_id": user_id,
        }
        await self._execute(query, values)
        return True

    def get_accessible_project_ids(self, user_id: int, role: str) -> list[int]:
        """获取用户可访问的项目 ID 列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_accessible_project_ids_async(user_id, role))

    async def _get_accessible_project_ids_async(self, user_id: int, role: str) -> list[int]:
        """异步获取用户可访问的项目 ID 列表"""
        if role == "admin":
            query = "SELECT id FROM projects"
            rows = await self._fetch_all(query, {})
        else:
            query = "SELECT DISTINCT project_id FROM project_members WHERE user_id = :user_id"
            rows = await self._fetch_all(query, {"user_id": user_id})
        return [row["id"] if "id" in row else row["project_id"] for row in rows]

    def insert_review_issues(self, issues: list[IssueEntity]) -> None:
        """批量插入审查问题"""
        import asyncio

        asyncio.get_event_loop().run_until_complete(self._insert_review_issues_async(issues))

    async def _insert_review_issues_async(self, issues: list[IssueEntity]) -> None:
        """异步批量插入审查问题"""
        query = """
            INSERT INTO review_issues (
                review_log_id, issue_type, severity, rule_id,
                title, description, file_path, line_number,
                suggestion, confidence, is_false_positive,
                created_at, updated_at
            ) VALUES (:review_log_id, :issue_type, :severity, :rule_id,
                      :title, :description, :file_path, :line_number,
                      :suggestion, :confidence, :is_false_positive,
                      :created_at, :updated_at)
        """
        for issue in issues:
            values = {
                "review_log_id": issue.review_log_id,
                "issue_type": issue.issue_type,
                "severity": issue.severity,
                "rule_id": issue.rule_id,
                "title": issue.title,
                "description": issue.description,
                "file_path": issue.file_path,
                "line_number": issue.line_number,
                "suggestion": issue.suggestion,
                "confidence": issue.confidence,
                "is_false_positive": 1 if issue.is_false_positive else 0,
                "created_at": issue.created_at,
                "updated_at": issue.updated_at,
            }
            await self._execute(query, values)

    def get_review_issues(
        self,
        review_log_id: int | None = None,
        issue_type: str | None = None,
        severity: str | None = None,
        is_false_positive: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询审查问题"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(
            self._get_review_issues_async(review_log_id, issue_type, severity, is_false_positive, limit, offset)
        )

    async def _get_review_issues_async(
        self,
        review_log_id: int | None,
        issue_type: str | None,
        severity: str | None,
        is_false_positive: bool | None,
        limit: int,
        offset: int,
    ) -> tuple[pd.DataFrame, int]:
        """异步查询审查问题"""
        where_clause = "WHERE 1=1"
        values = {"limit": limit, "offset": offset}

        if review_log_id is not None:
            where_clause += " AND review_log_id = :review_log_id"
            values["review_log_id"] = review_log_id

        if issue_type is not None:
            where_clause += " AND issue_type = :issue_type"
            values["issue_type"] = issue_type

        if severity is not None:
            where_clause += " AND severity = :severity"
            values["severity"] = severity

        if is_false_positive is not None:
            where_clause += " AND is_false_positive = :is_false_positive"
            values["is_false_positive"] = 1 if is_false_positive else 0

        count_query = f"SELECT COUNT(*) as cnt FROM review_issues {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        query = f"SELECT * FROM review_issues {where_clause} ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
        rows = await self._fetch_all(query, values)
        if rows:
            return pd.DataFrame([dict(row) for row in rows]), total
        return pd.DataFrame(), total

    def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
        """标记误报"""
        import asyncio

        asyncio.get_event_loop().run_until_complete(self._mark_false_positive_async(issue_id, is_false_positive))

    async def _mark_false_positive_async(self, issue_id: int, is_false_positive: bool) -> None:
        """异步标记误报"""
        query = "UPDATE review_issues SET is_false_positive = :is_false_positive, updated_at = :updated_at WHERE id = :issue_id"
        values = {
            "is_false_positive": 1 if is_false_positive else 0,
            "updated_at": int(time.time()),
            "issue_id": issue_id,
        }
        await self._execute(query, values)

    def insert_false_positive_rule(self, rule: FalsePositiveRuleEntity) -> int:
        """插入误报规则"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._insert_false_positive_rule_async(rule))

    async def _insert_false_positive_rule_async(self, rule: FalsePositiveRuleEntity) -> int:
        """异步插入误报规则"""
        query = """
            INSERT INTO false_positive_rules (
                project_id, rule_id, file_pattern, line_pattern, created_by, created_at
            ) VALUES (:project_id, :rule_id, :file_pattern, :line_pattern, :created_by, :created_at)
        """
        values = {
            "project_id": rule.project_id,
            "rule_id": rule.rule_id,
            "file_pattern": rule.file_pattern,
            "line_pattern": rule.line_pattern,
            "created_by": rule.created_by,
            "created_at": rule.created_at,
        }
        result = await self._execute(query, values)
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    def get_false_positive_rules(self, project_id: int | None = None, rule_id: str | None = None) -> pd.DataFrame:
        """查询误报规则"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_false_positive_rules_async(project_id, rule_id))

    async def _get_false_positive_rules_async(self, project_id: int | None, rule_id: str | None) -> pd.DataFrame:
        """异步查询误报规则"""
        where_clause = "WHERE 1=1"
        values = {}

        if project_id is not None:
            where_clause += " AND project_id = :project_id"
            values["project_id"] = project_id

        if rule_id is not None:
            where_clause += " AND rule_id = :rule_id"
            values["rule_id"] = rule_id

        query = f"SELECT * FROM false_positive_rules {where_clause}"
        rows = await self._fetch_all(query, values)
        if rows:
            return pd.DataFrame([dict(row) for row in rows])
        return pd.DataFrame()

    def insert_report_record(self, entity: ReportEntity) -> int:
        """插入报告记录"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._insert_report_record_async(entity))

    async def _insert_report_record_async(self, entity: ReportEntity) -> int:
        """异步插入报告记录"""
        query = """
            INSERT INTO report_records
            (report_type, report_title, report_content, start_time, end_time, generated_at, summary, file_path, status)
            VALUES (:report_type, :report_title, :report_content, :start_time, :end_time, :generated_at, :summary, :file_path, :status)
        """
        values = {
            "report_type": entity.report_type,
            "report_title": entity.report_title,
            "report_content": entity.report_content,
            "start_time": entity.start_time,
            "end_time": entity.end_time,
            "generated_at": entity.generated_at,
            "summary": entity.summary,
            "file_path": entity.file_path,
            "status": entity.status,
        }
        result = await self._execute(query, values)
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    def get_report_record(self, report_id: int) -> dict | None:
        """根据 ID 获取报告记录"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_report_record_async(report_id))

    async def _get_report_record_async(self, report_id: int) -> dict | None:
        """异步根据 ID 获取报告记录"""
        query = "SELECT * FROM report_records WHERE id = :report_id"
        row = await self._fetch_one(query, {"report_id": report_id})
        return dict(row) if row else None

    def get_report_records(
        self,
        report_type: str | None = None,
        start_time_gte: int | None = None,
        start_time_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询报告记录列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(
            self._get_report_records_async(report_type, start_time_gte, start_time_lte, limit, offset)
        )

    async def _get_report_records_async(
        self,
        report_type: str | None,
        start_time_gte: int | None,
        start_time_lte: int | None,
        limit: int,
        offset: int,
    ) -> tuple[pd.DataFrame, int]:
        """异步查询报告记录列表"""
        where_clause = "WHERE 1=1"
        values = {"limit": limit, "offset": offset}

        if report_type:
            where_clause += " AND report_type = :report_type"
            values["report_type"] = report_type

        if start_time_gte:
            where_clause += " AND generated_at >= :start_time_gte"
            values["start_time_gte"] = start_time_gte

        if start_time_lte:
            where_clause += " AND generated_at <= :start_time_lte"
            values["start_time_lte"] = start_time_lte

        count_query = f"SELECT COUNT(*) as cnt FROM report_records {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        query = f"""
            SELECT * FROM report_records
            {where_clause}
            ORDER BY generated_at DESC
            LIMIT :limit OFFSET :offset
        """
        rows = await self._fetch_all(query, values)
        if rows:
            return pd.DataFrame([dict(row) for row in rows]), total
        return pd.DataFrame(), total

    async def get_latest_report(self, report_type: str) -> dict | None:
        """获取指定类型的最新报告"""
        query = """
            SELECT * FROM report_records
            WHERE report_type = :report_type
            ORDER BY generated_at DESC LIMIT 1
        """
        row = await self._fetch_one(query, {"report_type": report_type})
        return dict(row) if row else None

    def save_review_rule(self, rule_data: dict) -> int:
        """保存自定义审查规则"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._save_review_rule_async(rule_data))

    async def _save_review_rule_async(self, rule_data: dict) -> int:
        """异步保存自定义审查规则"""
        query = """
            INSERT INTO review_rules (
                name, project_id, rule_type, keywords, prompt_template, priority, enabled
            ) VALUES (:name, :project_id, :rule_type, :keywords, :prompt_template, :priority, :enabled)
        """
        values = {
            "name": rule_data.get("name"),
            "project_id": rule_data.get("project_id"),
            "rule_type": rule_data.get("rule_type"),
            "keywords": rule_data.get("keywords"),
            "prompt_template": rule_data.get("prompt_template"),
            "priority": rule_data.get("priority", 0),
            "enabled": rule_data.get("enabled", True),
        }
        result = await self._execute(query, values)
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    def get_review_rules(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """获取自定义审查规则列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_review_rules_async(project_id, enabled))

    async def _get_review_rules_async(self, project_id: int | None, enabled: bool | None) -> list[dict]:
        """异步获取自定义审查规则列表"""
        where_clause = "WHERE 1=1"
        values = {}

        if project_id is not None:
            where_clause += " AND (project_id = :project_id OR project_id IS NULL)"
            values["project_id"] = project_id

        if enabled is not None:
            where_clause += " AND enabled = :enabled"
            values["enabled"] = 1 if enabled else 0

        query = f"SELECT * FROM review_rules {where_clause} ORDER BY priority DESC"
        rows = await self._fetch_all(query, values)
        return [dict(row) for row in rows]

    def save_rule_file_pattern(self, rule_id: int, file_pattern: str) -> int:
        """保存规则文件模式关联"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._save_rule_file_pattern_async(rule_id, file_pattern))

    async def _save_rule_file_pattern_async(self, rule_id: int, file_pattern: str) -> int:
        """异步保存规则文件模式关联"""
        query = "INSERT INTO rule_file_patterns (rule_id, file_pattern) VALUES (:rule_id, :file_pattern)"
        result = await self._execute(query, {"rule_id": rule_id, "file_pattern": file_pattern})
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    def get_rule_file_patterns(self, rule_id: int) -> list[str]:
        """获取规则的文件模式列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_rule_file_patterns_async(rule_id))

    async def _get_rule_file_patterns_async(self, rule_id: int) -> list[str]:
        """异步获取规则的文件模式列表"""
        query = "SELECT file_pattern FROM rule_file_patterns WHERE rule_id = :rule_id"
        rows = await self._fetch_all(query, {"rule_id": rule_id})
        return [row["file_pattern"] for row in rows]

    def save_review_strategy(self, strategy_data: dict) -> int:
        """保存审查策略"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._save_review_strategy_async(strategy_data))

    async def _save_review_strategy_async(self, strategy_data: dict) -> int:
        """异步保存审查策略"""
        query = """
            INSERT INTO review_strategies (
                name, description, trigger_conditions, review_depth,
                focus_areas, strictness, project_id, branch_pattern,
                developer_level, enabled
            ) VALUES (:name, :description, :trigger_conditions, :review_depth,
                      :focus_areas, :strictness, :project_id, :branch_pattern,
                      :developer_level, :enabled)
        """
        values = {
            "name": strategy_data.get("name"),
            "description": strategy_data.get("description"),
            "trigger_conditions": strategy_data.get("trigger_conditions"),
            "review_depth": strategy_data.get("review_depth", "standard"),
            "focus_areas": strategy_data.get("focus_areas"),
            "strictness": strategy_data.get("strictness", 5),
            "project_id": strategy_data.get("project_id"),
            "branch_pattern": strategy_data.get("branch_pattern"),
            "developer_level": strategy_data.get("developer_level"),
            "enabled": strategy_data.get("enabled", True),
        }
        result = await self._execute(query, values)
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    def get_review_strategies(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """获取审查策略列表"""
        import asyncio

        return asyncio.get_event_loop().run_until_complete(self._get_review_strategies_async(project_id, enabled))

    async def _get_review_strategies_async(self, project_id: int | None, enabled: bool | None) -> list[dict]:
        """异步获取审查策略列表"""
        where_clause = "WHERE 1=1"
        values = {}

        if project_id is not None:
            where_clause += " AND (project_id = :project_id OR project_id IS NULL)"
            values["project_id"] = project_id

        if enabled is not None:
            where_clause += " AND enabled = :enabled"
            values["enabled"] = 1 if enabled else 0

        query = f"SELECT * FROM review_strategies {where_clause}"
        rows = await self._fetch_all(query, values)
        return [dict(row) for row in rows]
