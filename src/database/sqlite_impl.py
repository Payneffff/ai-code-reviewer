"""
SQLite database implementation
SQLite 数据库实现，封装现有的 SQLite 逻辑
"""

import asyncio
import functools
import json
import os
import sqlite3
import time
from datetime import timezone

import pandas as pd

from src.database.base import BaseDatabase
from src.database.sqlite_user_impl import SQLiteUserMixin
from src.entity.project_entity import ProjectEntity
from src.entity.report_entity import ReportEntity
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.utils.log import logger


def _sync_to_async(func):
    """装饰器：将同步方法转换为异步方法"""

    async def wrapper(self, *args, **kwargs):
        # 在事件循环中运行同步函数
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, functools.partial(func, self, *args, **kwargs))

    return wrapper


class SQLiteDatabase(SQLiteUserMixin, BaseDatabase):
    """SQLite 数据库实现"""

    def __init__(self, db_path: str = "data/data.db"):
        """
        初始化 SQLite 数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        # 确保数据目录存在
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

    async def init_db(self) -> None:
        """初始化数据库表结构（异步包装）"""
        return self._sync_init_db()

    def _sync_init_db(self) -> None:
        """初始化数据库表结构（同步实现）"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                        CREATE TABLE IF NOT EXISTS mr_review_log (
                            id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                            project_name TEXT, -- 项目名称
                            author TEXT, -- 提交者
                            source_branch TEXT, -- 源分支
                            target_branch TEXT, -- 目标分支
                            updated_at INTEGER, -- 更新时间戳（秒）
                            commit_messages TEXT, -- 提交信息
                            score INTEGER, -- 审查分数（0-100）
                            url TEXT, -- MR 链接
                            review_result TEXT, -- 审查结果内容
                            additions INTEGER DEFAULT 0, -- 新增行数
                            deletions INTEGER DEFAULT 0, -- 删除行数
                            status TEXT DEFAULT 'pending', -- 处理状态
                            processed_by TEXT, -- 处理人
                            processed_at INTEGER, -- 处理时间
                            process_note TEXT -- 处理备注
                        )
                        -- MR 审查记录表
                    """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_mr_updated ON mr_review_log(updated_at DESC)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_mr_project ON mr_review_log(project_name)")
                cursor.execute("""
                        CREATE TABLE IF NOT EXISTS push_review_log (
                            id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                            project_name TEXT, -- 项目名称
                            author TEXT, -- 提交者
                            branch TEXT, -- 分支名称
                            updated_at INTEGER, -- 更新时间戳（秒）
                            commit_messages TEXT, -- 提交信息
                            score INTEGER, -- 审查分数（0-100）
                            review_result TEXT, -- 审查结果内容
                            additions INTEGER DEFAULT 0, -- 新增行数
                            deletions INTEGER DEFAULT 0, -- 删除行数
                            url TEXT, -- Push 链接
                            status TEXT DEFAULT 'pending', -- 处理状态
                            processed_by TEXT, -- 处理人
                            processed_at INTEGER, -- 处理时间
                            process_note TEXT -- 处理备注
                        )
                        -- Push 审查记录表
                    """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_updated ON push_review_log(updated_at DESC)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_project ON push_review_log(project_name)")
                cursor.execute("""
                        CREATE TABLE IF NOT EXISTS projects (
                            id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                            name TEXT NOT NULL UNIQUE, -- 项目名称（唯一）
                            url TEXT, -- 项目 URL
                            description TEXT, -- 项目描述
                            avatar_url TEXT, -- 项目头像 URL
                            namespace TEXT, -- 项目命名空间
                            created_at INTEGER DEFAULT 0, -- 创建时间戳（秒）
                            updated_at INTEGER DEFAULT 0, -- 更新时间戳（秒）
                            last_activity_at INTEGER DEFAULT 0, -- 最后活动时间戳（秒）
                            repository_url TEXT, -- 仓库 URL
                            default_branch TEXT, -- 默认分支
                            developers TEXT, -- 开发者列表（JSON）
                            stats TEXT, -- 项目统计信息（JSON）
                            language TEXT, -- 主要编程语言（JSON）
                            architecture TEXT, -- 架构类型（JSON）
                            custom_system_prompt TEXT, -- 项目自定义 System Prompt
                            custom_user_prompt TEXT, -- 项目自定义 User Prompt
                            use_custom_prompt BOOLEAN DEFAULT 0 -- 是否启用自定义提示词
                        )
                        -- 项目信息表
                    """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_projects_namespace ON projects(namespace)")

                # ===== 数据库迁移: 为 projects 表添加新字段 =====
                cursor.execute("PRAGMA table_info(projects)")
                project_columns = [col[1] for col in cursor.fetchall()]
                if "language" not in project_columns:
                    cursor.execute("ALTER TABLE projects ADD COLUMN language TEXT")
                    logger.info("Added language column to projects table")
                if "architecture" not in project_columns:
                    cursor.execute("ALTER TABLE projects ADD COLUMN architecture TEXT")
                    logger.info("Added architecture column to projects table")
                # 新增: 自定义提示词字段
                if "custom_system_prompt" not in project_columns:
                    cursor.execute("ALTER TABLE projects ADD COLUMN custom_system_prompt TEXT")
                    logger.info("Added custom_system_prompt column to projects table")
                if "custom_user_prompt" not in project_columns:
                    cursor.execute("ALTER TABLE projects ADD COLUMN custom_user_prompt TEXT")
                    logger.info("Added custom_user_prompt column to projects table")
                if "use_custom_prompt" not in project_columns:
                    cursor.execute("ALTER TABLE projects ADD COLUMN use_custom_prompt BOOLEAN DEFAULT 0")
                    logger.info("Added use_custom_prompt column to projects table")

                # 确保旧版本的表添加additions、deletions列
                tables = ["mr_review_log", "push_review_log"]
                columns = ["additions", "deletions"]
                for table in tables:
                    cursor.execute(f"PRAGMA table_info({table})")
                    current_columns = [col[1] for col in cursor.fetchall()]
                    for column in columns:
                        if column not in current_columns:
                            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} INTEGER DEFAULT 0")

                # ===== 新增: 为 push_review_log 添加 url 字段 =====
                cursor.execute("PRAGMA table_info(push_review_log)")
                push_columns = [col[1] for col in cursor.fetchall()]
                if "url" not in push_columns:
                    cursor.execute("ALTER TABLE push_review_log ADD COLUMN url TEXT")
                    logger.info("Added url column to push_review_log table")

                # ===== 新增: 创建 file_review_log 表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS file_review_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                        project_id INTEGER NOT NULL, -- 项目 ID
                        project_name TEXT NOT NULL, -- 项目名称
                        user_id TEXT NOT NULL, -- 用户 ID
                        branch TEXT NOT NULL, -- 分支名称
                        file_paths TEXT NOT NULL, -- 文件路径列表（JSON）
                        review_result TEXT, -- 审查结果内容
                        score REAL, -- 审查分数（0-100）
                        file_count INTEGER DEFAULT 1, -- 文件数量
                        additions INTEGER DEFAULT 0, -- 新增行数
                        deletions INTEGER DEFAULT 0, -- 删除行数
                        created_at INTEGER DEFAULT (strftime('%s', 'now')), -- 创建时间戳（秒）
                        status TEXT DEFAULT 'pending', -- 处理状态
                        processed_by TEXT, -- 处理人
                        processed_at INTEGER, -- 处理时间
                        process_note TEXT, -- 处理备注
                        FOREIGN KEY (project_id) REFERENCES projects(id)
                    )
                    -- 文件审查记录表
                """)

                # 为 file_review_log 创建索引
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_review_project ON file_review_log(project_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_review_created ON file_review_log(created_at DESC)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_review_user ON file_review_log(user_id)")

                # ===== 新增: 为审查日志表添加处理状态相关字段 =====
                review_tables = ["mr_review_log", "push_review_log", "file_review_log"]
                process_columns = ["status", "processed_by", "processed_at", "process_note"]
                for table in review_tables:
                    cursor.execute(f"PRAGMA table_info({table})")
                    current_columns = [col[1] for col in cursor.fetchall()]
                    for column in process_columns:
                        if column not in current_columns:
                            if column == "status":
                                cursor.execute(f"ALTER TABLE {table} ADD COLUMN status TEXT DEFAULT 'pending'")
                            elif column == "processed_by":
                                cursor.execute(f"ALTER TABLE {table} ADD COLUMN processed_by TEXT")
                            elif column == "processed_at":
                                cursor.execute(f"ALTER TABLE {table} ADD COLUMN processed_at INTEGER")
                            elif column == "process_note":
                                cursor.execute(f"ALTER TABLE {table} ADD COLUMN process_note TEXT")
                            logger.info(f"Added {column} column to {table} table")
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS file_review_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                        project_id INTEGER NOT NULL, -- 项目 ID
                        project_name TEXT NOT NULL, -- 项目名称
                        user_id TEXT NOT NULL, -- 用户 ID
                        branch TEXT NOT NULL, -- 分支名称
                        file_paths TEXT NOT NULL, -- 文件路径列表（JSON）
                        review_result TEXT, -- 审查结果内容
                        score REAL, -- 审查分数（0-100）
                        file_count INTEGER DEFAULT 1, -- 文件数量
                        additions INTEGER DEFAULT 0, -- 新增行数
                        deletions INTEGER DEFAULT 0, -- 删除行数
                        created_at INTEGER DEFAULT (strftime('%s', 'now')), -- 创建时间戳（秒）
                        status TEXT DEFAULT 'pending', -- 处理状态
                        processed_by TEXT, -- 处理人
                        processed_at INTEGER, -- 处理时间
                        process_note TEXT, -- 处理备注
                        FOREIGN KEY (project_id) REFERENCES projects(id)
                    )
                    -- 文件审查记录表
                """)

                # 为 file_review_log 创建索引
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_review_project ON file_review_log(project_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_review_created ON file_review_log(created_at DESC)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_review_user ON file_review_log(user_id)")

                # ===== 新增: 创建 users 表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                        username TEXT UNIQUE NOT NULL, -- GitLab 用户名（唯一）
                        password_hash TEXT NOT NULL, -- 密码哈希（bcrypt）
                        full_name TEXT, -- 全名
                        email TEXT, -- 邮箱
                        avatar_url TEXT, -- 头像 URL
                        role TEXT DEFAULT 'user', -- 角色：admin/user
                        is_active BOOLEAN DEFAULT 1, -- 是否启用（1=启用，0=禁用）
                        created_at INTEGER DEFAULT (strftime('%s', 'now')), -- 创建时间戳
                        updated_at INTEGER DEFAULT (strftime('%s', 'now')), -- 更新时间戳
                        last_login_at INTEGER -- 最后登录时间
                    )
                    -- 用户表
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at DESC)")

                # ===== 新增: 创建 project_members 表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS project_members (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                        project_id INTEGER NOT NULL, -- 项目 ID
                        user_id INTEGER NOT NULL, -- 用户 ID
                        username TEXT NOT NULL, -- 用户名（冗余，便于查询）
                        access_level INTEGER DEFAULT 30, -- GitLab 权限级别（10/30/40/50）
                        source TEXT DEFAULT 'commit', -- 来源：commit/gitlab/manual
                        synced_at INTEGER DEFAULT (strftime('%s', 'now')), -- 同步时间戳
                        UNIQUE(project_id, user_id), -- 联合唯一索引
                        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                    -- 项目成员关系表
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_project_members_project ON project_members(project_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_project_members_user ON project_members(user_id)")

                # ===== 新增: Phase 1 - 智能问题分类与分级系统 =====
                # 创建 review_issues 表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS review_issues (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        review_log_id INTEGER NOT NULL,
                        issue_type VARCHAR(20) NOT NULL,
                        severity VARCHAR(10) NOT NULL,
                        rule_id VARCHAR(50),
                        title VARCHAR(200),
                        description TEXT,
                        file_path VARCHAR(500),
                        line_number INTEGER,
                        suggestion TEXT,
                        confidence DECIMAL(3,2),
                        is_false_positive BOOLEAN DEFAULT 0,
                        created_at INTEGER DEFAULT 0,
                        updated_at INTEGER DEFAULT 0,
                        -- Phase 2: 反馈相关字段
                        feedback_status VARCHAR(20),
                        feedback_note TEXT,
                        feedback_author VARCHAR(100),
                        feedback_time INTEGER DEFAULT 0,
                        FOREIGN KEY (review_log_id) REFERENCES mr_review_log(id)
                    )
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_review_log ON review_issues(review_log_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_type_severity ON review_issues(issue_type, severity)")

                # 创建 false_positive_rules 表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS false_positive_rules (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id INTEGER,
                        rule_id VARCHAR(50) NOT NULL,
                        file_pattern VARCHAR(200),
                        line_pattern VARCHAR(500),
                        created_by INTEGER,
                        created_at INTEGER DEFAULT 0
                    )
                """)
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_project_rule ON false_positive_rules(project_id, rule_id)"
                )

                # ===== 新增: 报告记录表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS report_records (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        report_type VARCHAR(20) NOT NULL,
                        report_title VARCHAR(200) NOT NULL,
                        report_content TEXT NOT NULL,
                        start_time INTEGER NOT NULL,
                        end_time INTEGER NOT NULL,
                        generated_at INTEGER DEFAULT (strftime('%s', 'now')),
                        summary TEXT,
                        file_path VARCHAR(500),
                        status VARCHAR(20) DEFAULT 'completed'
                    )
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_type ON report_records(report_type)")
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_report_generated_at ON report_records(generated_at DESC)"
                )

                # ===== Phase 2: 自定义审查规则表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS review_rules (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name VARCHAR(255) NOT NULL,
                        project_id INTEGER,
                        rule_type VARCHAR(20) NOT NULL,
                        keywords TEXT,
                        prompt_template TEXT NOT NULL,
                        priority INTEGER DEFAULT 0,
                        enabled BOOLEAN DEFAULT 1,
                        created_at INTEGER DEFAULT (strftime('%s', 'now')),
                        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                    )
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_review_rules_project ON review_rules(project_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_review_rules_type ON review_rules(rule_type)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_review_rules_priority ON review_rules(priority)")

                # ===== Phase 2: 规则文件模式关联表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS rule_file_patterns (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        rule_id INTEGER NOT NULL,
                        file_pattern VARCHAR(255) NOT NULL,
                        FOREIGN KEY (rule_id) REFERENCES review_rules(id) ON DELETE CASCADE
                    )
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_rule_patterns_rule ON rule_file_patterns(rule_id)")

                # ===== Phase 2: 审查策略表 =====
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS review_strategies (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name VARCHAR(255) NOT NULL,
                        description TEXT,
                        trigger_conditions TEXT,
                        review_depth VARCHAR(20) DEFAULT 'standard',
                        focus_areas TEXT,
                        strictness INTEGER DEFAULT 5,
                        project_id INTEGER,
                        branch_pattern VARCHAR(255),
                        developer_level VARCHAR(20),
                        enabled BOOLEAN DEFAULT 1,
                        created_at INTEGER DEFAULT (strftime('%s', 'now')),
                        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                    )
                """)
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_review_strategies_project ON review_strategies(project_id)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_review_strategies_branch ON review_strategies(branch_pattern)"
                )
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_review_strategies_enabled ON review_strategies(enabled)")

                conn.commit()
                logger.info(f"SQLite 数据库初始化成功: {self.db_path}")
        except sqlite3.DatabaseError as e:
            logger.error(f"Database initialization failed: {e}")
            raise

    @_sync_to_async
    def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """插入 MR 审查记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                                INSERT INTO mr_review_log
                                (project_name, author, source_branch, target_branch, updated_at,
                                 commit_messages, score, url, review_result, additions, deletions)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                    (
                        entity.project_name,
                        entity.author,
                        entity.source_branch,
                        entity.target_branch,
                        entity.updated_at,
                        entity.commit_messages,
                        entity.score,
                        entity.url,
                        entity.review_result,
                        entity.additions,
                        entity.deletions,
                    ),
                )
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting MR review log: {e}")
            raise

    @_sync_to_async
    def get_mr_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 MR 审查记录（支持分页）"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if authors:
                    placeholders = ",".join(["?"] * len(authors))
                    where_clause += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ",".join(["?"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if status:
                    where_clause += " AND status = ?"
                    params.append(status)

                if updated_at_gte is not None:
                    where_clause += " AND updated_at >= ?"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    where_clause += " AND updated_at <= ?"
                    params.append(updated_at_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM mr_review_log {where_clause}"
                cursor = conn.cursor()
                cursor.execute(count_query, params)
                total = cursor.fetchone()[0]

                # 查询数据
                query = f"""
                    SELECT project_name, author, source_branch, target_branch, updated_at,
                           commit_messages, score, url, review_result, additions, deletions,
                           status, processed_by, processed_at, process_note
                    FROM mr_review_log
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT ? OFFSET ?
                """
                params.extend([limit, offset])
                df = pd.read_sql_query(sql=query, con=conn, params=params)

            return df, total
        except sqlite3.DatabaseError as e:
            logger.error(f"Error retrieving MR review logs: {e}")
            return pd.DataFrame(), 0

    @_sync_to_async
    def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """插入 Push 审查记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                                INSERT INTO push_review_log
                                (project_name, author, branch, updated_at, commit_messages,
                                 score, review_result, additions, deletions, url)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                    (
                        entity.project_name,
                        entity.author,
                        entity.branch,
                        entity.updated_at,
                        entity.commit_messages,
                        entity.score,
                        entity.review_result,
                        entity.additions,
                        entity.deletions,
                        entity.url,
                    ),
                )  # 新增 url 字段
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting push review log: {e}")
            raise

    @_sync_to_async
    def get_push_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 Push 审查记录（支持分页）"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if authors:
                    placeholders = ",".join(["?"] * len(authors))
                    where_clause += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ",".join(["?"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if status:
                    where_clause += " AND status = ?"
                    params.append(status)

                if updated_at_gte is not None:
                    where_clause += " AND updated_at >= ?"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    where_clause += " AND updated_at <= ?"
                    params.append(updated_at_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM push_review_log {where_clause}"
                cursor = conn.cursor()
                cursor.execute(count_query, params)
                total = cursor.fetchone()[0]

                # 查询数据
                query = f"""
                    SELECT project_name, author, branch, updated_at, commit_messages,
                           score, url, review_result, additions, deletions,
                           status, processed_by, processed_at, process_note
                    FROM push_review_log
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT ? OFFSET ?
                """
                params.extend([limit, offset])
                df = pd.read_sql_query(sql=query, con=conn, params=params)

            return df, total
        except sqlite3.DatabaseError as e:
            logger.error(f"Error retrieving push review logs: {e}")
            return pd.DataFrame(), 0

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

    # ==================== 项目相关方法 ====================

    def insert_project(self, project: ProjectEntity) -> int:
        """插入或更新项目信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO projects
                    (name, url, description, avatar_url, namespace, created_at, updated_at,
                     last_activity_at, repository_url, default_branch, developers, stats, language, architecture)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                """,
                    (
                        project.name,
                        project.url,
                        project.description,
                        project.avatar_url,
                        project.namespace,
                        project.created_at,
                        project.updated_at,
                        project.last_activity_at,
                        project.repository_url,
                        project.default_branch,
                        json.dumps(project.developers, ensure_ascii=False),
                        json.dumps(project.stats, ensure_ascii=False),
                        project.language,
                        project.architecture,
                    ),
                )
                conn.commit()
                # 获取插入/更新的项目 ID
                cursor.execute("SELECT id FROM projects WHERE name = ?", (project.name,))
                result = cursor.fetchone()
                return result[0] if result else 0
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting project: {e}")
            raise

    @_sync_to_async
    def get_project(self, project_id: int) -> ProjectEntity | None:
        """根据 ID 获取项目"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                    WHERE id = ?
                """,
                    (project_id,),
                )
                row = cursor.fetchone()
                if row:
                    return ProjectEntity(
                        id=row[0],
                        name=row[1],
                        url=row[2],
                        description=row[3],
                        avatar_url=row[4],
                        namespace=row[5],
                        created_at=row[6],
                        updated_at=row[7],
                        last_activity_at=row[8],
                        repository_url=row[9],
                        default_branch=row[10],
                        developers=json.loads(row[11]) if row[11] else [],
                        stats=json.loads(row[12]) if row[12] else {},
                        language=row[13],
                        architecture=row[14],
                    )
                return None
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting project: {e}")
            return None

    def get_project_by_name(self, name: str) -> ProjectEntity | None:
        """根据名称获取项目"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                    WHERE name = ?
                """,
                    (name,),
                )
                row = cursor.fetchone()
                if row:
                    return ProjectEntity(
                        id=row[0],
                        name=row[1],
                        url=row[2],
                        description=row[3],
                        avatar_url=row[4],
                        namespace=row[5],
                        created_at=row[6],
                        updated_at=row[7],
                        last_activity_at=row[8],
                        repository_url=row[9],
                        default_branch=row[10],
                        developers=json.loads(row[11]) if row[11] else [],
                        stats=json.loads(row[12]) if row[12] else {},
                        language=row[13],
                        architecture=row[14],
                    )
                return None
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting project by name: {e}")
            return None

    @_sync_to_async
    def list_projects(self, limit: int = 50, offset: int = 0, search: str | None = None) -> tuple[pd.DataFrame, int]:
        """获取项目列表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 查询总数
                count_query = "SELECT COUNT(*) FROM projects"
                count_params = []

                if search:
                    count_query += " WHERE name LIKE ?"
                    count_params.append(f"%{search}%")

                cursor = conn.cursor()
                cursor.execute(count_query, count_params)
                total = cursor.fetchone()[0]

                # 查询数据
                query = """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                """
                params = []

                if search:
                    query += " WHERE name LIKE ?"
                    params.append(f"%{search}%")

                query += " ORDER BY updated_at DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])

                df = pd.read_sql_query(sql=query, con=conn, params=params)
                return df, total
        except sqlite3.DatabaseError as e:
            logger.error(f"Error listing projects: {e}")
            return pd.DataFrame(), 0

    @_sync_to_async
    def update_project(self, project: ProjectEntity) -> bool:
        """更新项目信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE projects
                    SET url = ?, description = ?, avatar_url = ?, namespace = ?,
                        updated_at = ?, last_activity_at = ?, repository_url = ?,
                        default_branch = ?, developers = ?, stats = ?, language = ?, architecture = ?
                    WHERE id = ?
                """,
                    (
                        project.url,
                        project.description,
                        project.avatar_url,
                        project.namespace,
                        project.updated_at,
                        project.last_activity_at,
                        project.repository_url,
                        project.default_branch,
                        json.dumps(project.developers, ensure_ascii=False),
                        json.dumps(project.stats, ensure_ascii=False),
                        project.language,
                        project.architecture,
                        project.id,
                    ),
                )
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.DatabaseError as e:
            logger.error(f"Error updating project: {e}")
            return False

    @_sync_to_async
    def get_project_stats(self, project_id: int) -> dict:
        """获取项目统计信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 获取项目基本信息
                project = self.get_project(project_id)
                if not project:
                    return {}

                # 从 MR 审查记录统计
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM mr_review_log
                    WHERE project_name = ?
                """,
                    (project.name,),
                )
                mr_stats = cursor.fetchone()

                # 从 Push 审查记录统计
                cursor.execute(
                    """
                    SELECT
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM push_review_log
                    WHERE project_name = ?
                """,
                    (project.name,),
                )
                push_stats = cursor.fetchone()

                # 合并统计
                total_reviews = (mr_stats[0] or 0) + (push_stats[0] or 0)
                weighted_avg = 0
                if total_reviews > 0:
                    mr_avg = mr_stats[1] or 0
                    push_avg = push_stats[1] or 0
                    mr_count = mr_stats[0] or 0
                    push_count = push_stats[0] or 0
                    weighted_avg = (mr_avg * mr_count + push_avg * push_count) / total_reviews

                return {
                    "review_count": total_reviews,
                    "average_score": round(weighted_avg, 2) if weighted_avg else 0,
                    "total_additions": (mr_stats[2] or 0) + (push_stats[2] or 0),
                    "total_deletions": (mr_stats[3] or 0) + (push_stats[3] or 0),
                    "total_lines": (mr_stats[2] or 0)
                    + (push_stats[2] or 0)
                    + (mr_stats[3] or 0)
                    + (push_stats[3] or 0),
                    "author_count": max(mr_stats[4] or 0, push_stats[4] or 0),
                    "mr_review_count": mr_stats[0] or 0,
                    "push_review_count": push_stats[0] or 0,
                }
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting project stats: {e}")
            return {}

    @_sync_to_async
    def batch_get_project_stats(self, project_ids: list[int]) -> dict[int, dict]:
        """
        批量获取项目统计信息（优化 N+1 查询）
        Batch get project statistics

        Args:
            project_ids: 项目 ID 列表

        Returns:
            Dict[int, dict]: 项目 ID 到统计信息的映射
        """
        try:
            if not project_ids:
                return {}

            with sqlite3.connect(self.db_path) as conn:
                # 首先获取项目名称映射
                project_name_map = {}
                placeholders = ",".join(["?" for _ in project_ids])
                cursor = conn.cursor()
                cursor.execute(
                    f"""
                    SELECT id, name FROM projects WHERE id IN ({placeholders})
                """,
                    project_ids,
                )

                for row in cursor.fetchall():
                    project_name_map[row[0]] = row[1]

                if not project_name_map:
                    return {}

                # 批量查询 MR 审查统计
                mr_query = f"""
                    SELECT
                        project_name,
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM mr_review_log
                    WHERE project_name IN ({",".join(["?" for _ in project_name_map.values()])})
                    GROUP BY project_name
                """
                cursor.execute(mr_query, list(project_name_map.values()))
                mr_stats_map = {row[0]: row for row in cursor.fetchall()}

                # 批量查询 Push 审查统计
                push_query = f"""
                    SELECT
                        project_name,
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM push_review_log
                    WHERE project_name IN ({",".join(["?" for _ in project_name_map.values()])})
                    GROUP BY project_name
                """
                cursor.execute(push_query, list(project_name_map.values()))
                push_stats_map = {row[0]: row for row in cursor.fetchall()}

                # 组合结果
                result = {}
                for project_id, project_name in project_name_map.items():
                    mr_stats = mr_stats_map.get(project_name, [0, 0, 0, 0, 0, 0])
                    push_stats = push_stats_map.get(project_name, [0, 0, 0, 0, 0, 0])

                    total_reviews = (mr_stats[1] or 0) + (push_stats[1] or 0)
                    weighted_avg = 0
                    if total_reviews > 0:
                        mr_avg = mr_stats[2] or 0
                        push_avg = push_stats[2] or 0
                        mr_count = mr_stats[1] or 0
                        push_count = push_stats[1] or 0
                        weighted_avg = (mr_avg * mr_count + push_avg * push_count) / total_reviews

                    result[project_id] = {
                        "review_count": total_reviews,
                        "average_score": round(weighted_avg, 2) if weighted_avg else 0,
                        "total_additions": (mr_stats[3] or 0) + (push_stats[3] or 0),
                        "total_deletions": (mr_stats[4] or 0) + (push_stats[4] or 0),
                        "total_lines": (mr_stats[3] or 0)
                        + (push_stats[3] or 0)
                        + (mr_stats[4] or 0)
                        + (push_stats[4] or 0),
                        "author_count": max(mr_stats[5] or 0, push_stats[5] or 0),
                        "mr_review_count": mr_stats[1] or 0,
                        "push_review_count": push_stats[1] or 0,
                    }

                return result

        except sqlite3.DatabaseError as e:
            logger.error(f"Error batch getting project stats: {e}")
            return {}

    # ==================== 对话审查相关方法 ====================

    def init_chat_review_db(self) -> None:
        """初始化对话审查数据库表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # 创建会话表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_review_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                        session_id TEXT UNIQUE NOT NULL, -- 会话 ID（唯一）
                        project_id INTEGER NOT NULL, -- 项目 ID
                        user_id TEXT NOT NULL, -- 用户 ID
                        branch TEXT, -- 分支名称
                        title TEXT, -- 会话标题
                        created_at INTEGER DEFAULT (strftime('%s', 'now')), -- 创建时间戳（秒）
                        updated_at INTEGER DEFAULT (strftime('%s', 'now')), -- 更新时间戳（秒）
                        message_count INTEGER DEFAULT 0, -- 消息数量
                        FOREIGN KEY (project_id) REFERENCES projects(id)
                    )
                    -- 对话审查会话表
                """)
                # 创建消息表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_review_messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, -- 自增主键
                        session_id TEXT NOT NULL, -- 会话 ID
                        role TEXT NOT NULL, -- 角色（user/assistant）
                        content TEXT NOT NULL, -- 消息内容
                        created_at INTEGER DEFAULT (strftime('%s', 'now')), -- 创建时间戳（秒）
                        FOREIGN KEY (session_id) REFERENCES chat_review_sessions(session_id)
                    )
                    -- 对话审查消息表
                """)
                # 创建索引
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_chat_sessions_project ON chat_review_sessions(project_id)"
                )
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_sessions_user ON chat_review_sessions(user_id)")
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_review_messages(session_id)"
                )
                conn.commit()
                logger.info("SQLite 对话审查数据库表初始化成功")
        except sqlite3.DatabaseError as e:
            logger.error(f"Chat review database initialization failed: {e}")
            raise

    def insert_chat_session(
        self,
        session_id: str,
        project_id: int,
        user_id: str,
        branch: str | None = None,
        title: str | None = None,
        created_at: int | None = None,
    ) -> None:
        """插入对话会话"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO chat_review_sessions
                    (session_id, project_id, user_id, branch, title, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (session_id, project_id, user_id, branch, title, created_at),
                )
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting chat session: {e}")
            raise

    def get_chat_session(self, session_id: str) -> dict | None:
        """获取对话会话"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT session_id, project_id, user_id, branch, title,
                           created_at, updated_at, message_count
                    FROM chat_review_sessions
                    WHERE session_id = ?
                """,
                    (session_id,),
                )
                row = cursor.fetchone()
                if row:
                    return {
                        "session_id": row[0],
                        "project_id": row[1],
                        "user_id": row[2],
                        "branch": row[3],
                        "title": row[4],
                        "created_at": row[5],
                        "updated_at": row[6],
                        "message_count": row[7],
                    }
                return None
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting chat session: {e}")
            return None

    def get_chat_sessions(
        self, project_id: int | None = None, user_id: str | None = None, limit: int = 50
    ) -> list[dict]:
        """获取对话会话列表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = """
                    SELECT session_id, project_id, user_id, branch, title,
                           created_at, updated_at, message_count
                    FROM chat_review_sessions
                    WHERE 1=1
                """
                params = []

                if project_id is not None:
                    query += " AND project_id = ?"
                    params.append(project_id)

                if user_id is not None:
                    query += " AND user_id = ?"
                    params.append(user_id)

                query += " ORDER BY updated_at DESC LIMIT ?"
                params.append(limit)

                cursor = conn.cursor()
                cursor.execute(query, params)

                sessions = []
                for row in cursor.fetchall():
                    sessions.append(
                        {
                            "session_id": row[0],
                            "project_id": row[1],
                            "user_id": row[2],
                            "branch": row[3],
                            "title": row[4],
                            "created_at": row[5],
                            "updated_at": row[6],
                            "message_count": row[7],
                        }
                    )

                return sessions
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting chat sessions: {e}")
            return []

    @_sync_to_async
    def update_chat_session(
        self, session_id: str, title: str | None = None, updated_at: int | None = None, tags: str | None = None
    ) -> None:
        """更新对话会话"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # 更新时间戳
                if updated_at is not None:
                    cursor.execute(
                        """
                        UPDATE chat_review_sessions
                        SET updated_at = ?
                        WHERE session_id = ?
                    """,
                        (updated_at, session_id),
                    )

                # 更新标题
                if title is not None:
                    cursor.execute(
                        """
                        UPDATE chat_review_sessions
                        SET title = ?
                        WHERE session_id = ?
                    """,
                        (title, session_id),
                    )

                # 更新标签
                if tags is not None:
                    cursor.execute(
                        """
                        UPDATE chat_review_sessions
                        SET tags = ?
                        WHERE session_id = ?
                    """,
                        (tags, session_id),
                    )

                # 更新消息数量
                cursor.execute(
                    """
                    UPDATE chat_review_sessions
                    SET message_count = (
                        SELECT COUNT(*) FROM chat_review_messages
                        WHERE session_id = ?
                    )
                    WHERE session_id = ?
                """,
                    (session_id, session_id),
                )

                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error updating chat session: {e}")
            raise

    def delete_chat_session(self, session_id: str) -> None:
        """删除对话会话及其所有消息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # 先删除消息
                cursor.execute("DELETE FROM chat_review_messages WHERE session_id = ?", (session_id,))
                # 再删除会话
                cursor.execute("DELETE FROM chat_review_sessions WHERE session_id = ?", (session_id,))
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error deleting chat session: {e}")
            raise

    def insert_chat_message(self, session_id: str, role: str, content: str, created_at: int | None = None) -> None:
        """插入对话消息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO chat_review_messages
                    (session_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                """,
                    (session_id, role, content, created_at),
                )
                conn.commit()
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting chat message: {e}")
            raise

    def get_chat_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> list[dict]:
        """获取会话的消息列表（支持分页）"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT role, content, created_at
                    FROM chat_review_messages
                    WHERE session_id = ?
                    ORDER BY created_at ASC
                    LIMIT ? OFFSET ?
                """,
                    (session_id, limit, offset),
                )

                messages = []
                for row in cursor.fetchall():
                    messages.append({"role": row[0], "content": row[1], "created_at": row[2]})

                return messages
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting chat messages: {e}")
            return []

    def get_latest_session(self, project_id: int, user_id: str) -> dict | None:
        """获取用户的最新会话"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT session_id, project_id, user_id, branch, title,
                           created_at, updated_at, message_count
                    FROM chat_review_sessions
                    WHERE project_id = ? AND user_id = ?
                    ORDER BY updated_at DESC
                    LIMIT 1
                """,
                    (project_id, user_id),
                )
                row = cursor.fetchone()
                if row:
                    return {
                        "session_id": row[0],
                        "project_id": row[1],
                        "user_id": row[2],
                        "branch": row[3],
                        "title": row[4],
                        "created_at": row[5],
                        "updated_at": row[6],
                        "message_count": row[7],
                    }
                return None
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting latest session: {e}")
            return None

    def search_chat_messages(self, session_id: str, keyword: str, limit: int = 20) -> list[dict]:
        """搜索会话中的消息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, session_id, role, content, created_at
                    FROM chat_review_messages
                    WHERE session_id = ? AND content LIKE ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """,
                    (session_id, f"%{keyword}%", limit),
                )
                messages = []
                for row in cursor.fetchall():
                    messages.append(
                        {"id": row[0], "session_id": row[1], "role": row[2], "content": row[3], "created_at": row[4]}
                    )
                return messages
        except sqlite3.DatabaseError as e:
            logger.error(f"Error searching chat messages: {e}")
            return []

    def get_message_by_id(self, message_id: int) -> dict | None:
        """根据 ID 获取消息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, session_id, role, content, created_at
                    FROM chat_review_messages
                    WHERE id = ?
                """,
                    (message_id,),
                )
                row = cursor.fetchone()
                if row:
                    return {"id": row[0], "session_id": row[1], "role": row[2], "content": row[3], "created_at": row[4]}
                return None
        except sqlite3.DatabaseError as e:
            logger.error(f"Error getting message by id: {e}")
            return None

    def update_chat_message(self, message_id: int, content: str) -> bool:
        """更新对话消息（编辑功能）"""
        try:
            import time

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE chat_review_messages
                    SET content = ?
                    WHERE id = ?
                """,
                    (content, message_id),
                )
                conn.commit()
                # 更新会话的 updated_at 时间戳
                cursor.execute(
                    """
                    UPDATE chat_review_sessions
                    SET updated_at = ?
                    WHERE session_id = (
                        SELECT session_id FROM chat_review_messages WHERE id = ?
                    )
                """,
                    (int(time.time()), message_id),
                )
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.DatabaseError as e:
            logger.error(f"Error updating chat message: {e}")
            return False

    def delete_chat_message(self, message_id: int) -> bool:
        """删除对话消息（软删除）"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # SQLite 不直接支持软删除，这里使用物理删除
                # 如果需要软删除，需要修改表结构添加 is_deleted 字段
                cursor.execute("DELETE FROM chat_review_messages WHERE id = ?", (message_id,))
                conn.commit()
                # 更新会话的消息数量
                cursor.execute(
                    """
                    UPDATE chat_review_sessions
                    SET message_count = message_count - 1,
                        updated_at = ?
                    WHERE session_id = (
                        SELECT session_id FROM chat_review_messages WHERE id = ?
                    )
                """,
                    (int(time.time()), message_id),
                )
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.DatabaseError as e:
            logger.error(f"Error deleting chat message: {e}")
            return False

    # ==================== 文件审查记录相关方法 ====================

    @_sync_to_async
    def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
        """获取审查记录详情"""
        try:
            import json

            with sqlite3.connect(self.db_path) as conn:
                if review_type == "mr":
                    query = "SELECT * FROM mr_review_log WHERE id = ?"
                elif review_type == "push":
                    query = "SELECT * FROM push_review_log WHERE id = ?"
                elif review_type == "file":
                    query = "SELECT * FROM file_review_log WHERE id = ?"
                else:
                    return None

                cursor = conn.cursor()
                cursor.execute(query, (log_id,))
                row = cursor.fetchone()

                if not row:
                    return None

                # 获取列名
                cursor.execute(f"PRAGMA table_info({review_type}_review_log)")
                columns = [col[1] for col in cursor.fetchall()]
                detail = dict(zip(columns, row))

                # 解析 JSON 字段
                if review_type == "file" and "file_paths" in detail:
                    try:
                        detail["file_paths"] = json.loads(detail["file_paths"])
                    except (json.JSONDecodeError, TypeError, KeyError):
                        detail["file_paths"] = []

                # 对于文件审查，将 user_id 映射为 author（保持与其他类型一致）
                if review_type == "file" and "user_id" in detail:
                    detail["author"] = detail["user_id"]

                return detail

        except Exception as e:
            logger.error(f"Error getting review log detail: {e}")
            return None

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
        try:
            import json

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if created_at is None:
                    from datetime import datetime

                    created_at = int(datetime.now(timezone.utc).timestamp())

                # 调试日志：打印参数类型
                logger.debug(
                    f"insert_file_review_log params: project_id={project_id} (type={type(project_id)}), "
                    f"project_name={project_name} (type={type(project_name)}), "
                    f"user_id={user_id} (type={type(user_id)}), "
                    f"branch={branch} (type={type(branch)}), "
                    f"file_paths={file_paths} (type={type(file_paths)}), "
                    f"score={score} (type={type(score)}), "
                    f"additions={additions} (type={type(additions)}), "
                    f"deletions={deletions} (type={type(deletions)}), "
                    f"created_at={created_at} (type={type(created_at)})"
                )

                # 确保所有参数都是正确的类型
                file_paths_json = json.dumps(file_paths) if isinstance(file_paths, (list, dict)) else str(file_paths)

                cursor.execute(
                    """
                    INSERT INTO file_review_log
                    (project_id, project_name, user_id, branch, file_paths,
                     review_result, score, file_count, additions, deletions, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        project_id,
                        project_name,
                        user_id,
                        branch,
                        file_paths_json,
                        review_result,
                        score,
                        len(file_paths) if isinstance(file_paths, (list, tuple)) else 0,
                        additions,
                        deletions,
                        created_at,
                    ),
                )
                conn.commit()
                return cursor.lastrowid
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting file review log: {e}")
            logger.error(f"Params: project_id={project_id}, user_id={user_id}, file_paths={file_paths}")
            raise

    @_sync_to_async
    def get_file_review_logs(
        self,
        project_id: int | None = None,
        user_id: str | None = None,
        branch: str | None = None,
        status: str | None = None,
        project_names: list[str] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """获取文件审查记录（支持分页）"""
        try:
            import json

            with sqlite3.connect(self.db_path) as conn:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if project_id is not None:
                    where_clause += " AND project_id = ?"
                    params.append(project_id)

                if user_id:
                    where_clause += " AND user_id = ?"
                    params.append(user_id)

                if branch:
                    where_clause += " AND branch = ?"
                    params.append(branch)

                if status:
                    where_clause += " AND status = ?"
                    params.append(status)

                if project_names:
                    placeholders = ",".join(["?" for _ in project_names])
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM file_review_log {where_clause}"
                cursor = conn.cursor()
                cursor.execute(count_query, params)
                total = cursor.fetchone()[0]

                # 查询数据
                query = f"""
                    SELECT id, project_id, project_name, user_id AS author, branch, file_paths,
                           review_result, score, file_count, additions, deletions, created_at,
                           status, processed_by, processed_at, process_note
                    FROM file_review_log
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                """
                params.extend([limit, offset])

                df = pd.read_sql_query(sql=query, con=conn, params=params)

                # 解析 JSON 字段
                if "file_paths" in df.columns:
                    df["file_paths"] = df["file_paths"].apply(lambda x: json.loads(x) if x else [])

            return df, total
        except Exception as e:
            logger.error(f"Error getting file review logs: {e}")
            return pd.DataFrame(), 0

    @_sync_to_async
    def update_review_log_status(
        self, review_type: str, log_id: int, status: str, processed_by: str, process_note: str | None = None
    ) -> bool:
        """更新审查日志的处理状态

        Args:
            review_type: 审查类型 ('mr', 'push', 'file')
            log_id: 记录 ID
            status: 状态 ('pending', 'processed')
            processed_by: 处理人
            process_note: 处理备注

        Returns:
            bool: 是否更新成功
        """
        try:
            from datetime import datetime

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # 确定表名
                if review_type == "mr":
                    table = "mr_review_log"
                elif review_type == "push":
                    table = "push_review_log"
                elif review_type == "file":
                    table = "file_review_log"
                else:
                    logger.error(f"Invalid review type: {review_type}")
                    return False

                # 获取当前时间戳
                processed_at = int(datetime.now(timezone.utc).timestamp())

                # 更新记录
                cursor.execute(
                    f"""
                    UPDATE {table}
                    SET status = ?, processed_by = ?, processed_at = ?, process_note = ?
                    WHERE id = ?
                """,
                    (status, processed_by, processed_at, process_note, log_id),
                )

                conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated {table} record {log_id} status to {status} by {processed_by}")
                    return True
                else:
                    logger.warning(f"No {table} record found with id {log_id}")
                    return False

        except Exception as e:
            logger.error(f"Error updating review log status: {e}")
            return False

    # ===== 新增: Phase 1 - 问题管理方法 =====

    def insert_review_issues(self, issues: list) -> None:
        """
        批量插入审查问题

        Args:
            issues: IssueEntity 列表
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                for issue in issues:
                    cursor.execute(
                        """
                        INSERT INTO review_issues (
                            review_log_id, issue_type, severity, rule_id,
                            title, description, file_path, line_number,
                            suggestion, confidence, is_false_positive,
                            created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            issue.review_log_id,
                            issue.issue_type,
                            issue.severity,
                            issue.rule_id,
                            issue.title,
                            issue.description,
                            issue.file_path,
                            issue.line_number,
                            issue.suggestion,
                            issue.confidence,
                            1 if issue.is_false_positive else 0,
                            issue.created_at,
                            issue.updated_at,
                        ),
                    )

                conn.commit()
                logger.info(f"Inserted {len(issues)} review issues")

        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting review issues: {e}")
            raise

    def get_review_issues(
        self,
        review_log_id: int | None = None,
        issue_type: str | None = None,
        severity: str | None = None,
        is_false_positive: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """
        查询审查问题

        Args:
            review_log_id: 审查记录ID
            issue_type: 问题类型过滤
            severity: 严重程度过滤
            is_false_positive: 是否误报过滤
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (查询结果, 总数)
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM review_issues WHERE 1=1"
                params = []

                if review_log_id is not None:
                    query += " AND review_log_id = ?"
                    params.append(review_log_id)

                if issue_type is not None:
                    query += " AND issue_type = ?"
                    params.append(issue_type)

                if severity is not None:
                    query += " AND severity = ?"
                    params.append(severity)

                if is_false_positive is not None:
                    query += " AND is_false_positive = ?"
                    params.append(1 if is_false_positive else 0)

                # 获取总数
                count_query = query.replace("SELECT *", "SELECT COUNT(*)")
                total_df = pd.read_sql_query(count_query, conn, params=params)
                total = int(total_df.iloc[0, 0])

                # 分页查询
                query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])

                df = pd.read_sql_query(query, conn, params=params)
                return df, total

        except Exception as e:
            logger.error(f"Error getting review issues: {e}")
            return pd.DataFrame(), 0

    def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
        """
        标记误报

        Args:
            issue_id: 问题ID
            is_false_positive: 是否误报
        """
        try:
            import time

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE review_issues
                    SET is_false_positive = ?, updated_at = ?
                    WHERE id = ?
                """,
                    (1 if is_false_positive else 0, int(time.time()), issue_id),
                )
                conn.commit()
                logger.info(f"Marked issue {issue_id} as false_positive={is_false_positive}")

        except sqlite3.DatabaseError as e:
            logger.error(f"Error marking false positive: {e}")
            raise

    def insert_false_positive_rule(self, rule) -> int:
        """
        插入误报规则

        Args:
            rule: FalsePositiveRuleEntity 实例

        Returns:
            插入的规则ID
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO false_positive_rules (
                        project_id, rule_id, file_pattern,
                        line_pattern, created_by, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        rule.project_id,
                        rule.rule_id,
                        rule.file_pattern,
                        rule.line_pattern,
                        rule.created_by,
                        rule.created_at,
                    ),
                )

                conn.commit()
                rule_id = cursor.lastrowid
                logger.info(f"Inserted false positive rule {rule_id}")
                return rule_id

        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting false positive rule: {e}")
            raise

    def get_false_positive_rules(self, project_id: int | None = None, rule_id: str | None = None) -> pd.DataFrame:
        """
        查询误报规则

        Args:
            project_id: 项目ID过滤
            rule_id: 规则ID过滤

        Returns:
            规则列表
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM false_positive_rules WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND project_id = ?"
                    params.append(project_id)

                if rule_id is not None:
                    query += " AND rule_id = ?"
                    params.append(rule_id)

                return pd.read_sql_query(query, conn, params=params)

        except Exception as e:
            logger.error(f"Error getting false positive rules: {e}")
            return pd.DataFrame()

    # ==================== 报告记录相关方法 ====================

    def insert_report_record(self, entity: ReportEntity) -> int:
        """
        插入报告记录
        Insert report record

        Args:
            entity: ReportEntity 实例

        Returns:
            int: 新报告记录的 ID
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO report_records
                    (report_type, report_title, report_content, start_time, end_time, generated_at, summary, file_path, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        entity.report_type,
                        entity.report_title,
                        entity.report_content,
                        entity.start_time,
                        entity.end_time,
                        entity.generated_at,
                        entity.summary,
                        entity.file_path,
                        entity.status,
                    ),
                )
                conn.commit()
                return cursor.lastrowid
        except sqlite3.DatabaseError as e:
            logger.error(f"Error inserting report record: {e}")
            raise

    def get_report_record(self, report_id: int) -> dict | None:
        """
        根据 ID 获取报告记录
        Get report record by ID

        Args:
            report_id: 报告 ID

        Returns:
            Optional[Dict]: 报告记录，不存在返回 None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM report_records WHERE id = ?", (report_id,))
                row = cursor.fetchone()

                if row:
                    columns = [desc[0] for desc in cursor.description]
                    return dict(zip(columns, row))
                return None
        except Exception as e:
            logger.error(f"Error getting report record: {e}")
            return None

    def get_report_records(
        self,
        report_type: str | None = None,
        start_time_gte: int | None = None,
        start_time_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """
        查询报告记录列表（支持分页）
        Get report records with pagination

        Args:
            report_type: 报告类型过滤
            start_time_gte: 生成时间大于等于
            start_time_lte: 生成时间小于等于
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (查询结果, 总数)
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if report_type:
                    where_clause += " AND report_type = ?"
                    params.append(report_type)

                if start_time_gte:
                    where_clause += " AND generated_at >= ?"
                    params.append(start_time_gte)

                if start_time_lte:
                    where_clause += " AND generated_at <= ?"
                    params.append(start_time_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM report_records {where_clause}"
                total = pd.read_sql_query(count_query, conn, params=params).iloc[0, 0]

                # 查询数据
                data_query = f"""
                    SELECT * FROM report_records
                    {where_clause}
                    ORDER BY generated_at DESC
                    LIMIT ? OFFSET ?
                """
                params.extend([limit, offset])
                df = pd.read_sql_query(data_query, conn, params=params)

                return df, int(total)
        except Exception as e:
            logger.error(f"Error getting report records: {e}")
            return pd.DataFrame(), 0

    @_sync_to_async
    def get_latest_report(self, report_type: str) -> dict | None:
        """
        获取指定类型的最新报告
        Get latest report by type

        Args:
            report_type: 报告类型

        Returns:
            Optional[Dict]: 最新报告记录，不存在返回 None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT * FROM report_records
                    WHERE report_type = ?
                    ORDER BY generated_at DESC
                    LIMIT 1
                """,
                    (report_type,),
                )
                row = cursor.fetchone()

                if row:
                    columns = [desc[0] for desc in cursor.description]
                    return dict(zip(columns, row))
                return None
        except Exception as e:
            logger.error(f"Error getting latest report: {e}")
            return None

    # ==================== Phase 2: 自定义审查规则相关方法实现 ====================

    def save_review_rule(self, rule_data: dict) -> int:
        """保存自定义审查规则"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO review_rules (
                        name, project_id, rule_type, keywords, prompt_template,
                        priority, enabled
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rule_data.get("name"),
                        rule_data.get("project_id"),
                        rule_data.get("rule_type"),
                        rule_data.get("keywords"),
                        rule_data.get("prompt_template"),
                        rule_data.get("priority", 0),
                        rule_data.get("enabled", True),
                    ),
                )
                conn.commit()
                rule_id = cursor.lastrowid
                logger.info(f"Saved review rule: {rule_id}")
                return rule_id
        except Exception as e:
            logger.error(f"Error saving review rule: {e}")
            raise

    def get_review_rules(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """获取自定义审查规则列表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                query = "SELECT * FROM review_rules WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND (project_id = ? OR project_id IS NULL)"
                    params.append(project_id)

                if enabled is not None:
                    query += " AND enabled = ?"
                    params.append(1 if enabled else 0)

                query += " ORDER BY priority DESC"

                cursor.execute(query, params)
                rows = cursor.fetchall()

                columns = [desc[0] for desc in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            logger.error(f"Error getting review rules: {e}")
            return []

    def save_rule_file_pattern(self, rule_id: int, file_pattern: str) -> int:
        """保存规则文件模式关联"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO rule_file_patterns (rule_id, file_pattern) VALUES (?, ?)", (rule_id, file_pattern)
                )
                conn.commit()
                pattern_id = cursor.lastrowid
                logger.info(f"Saved rule file pattern: {pattern_id}")
                return pattern_id
        except Exception as e:
            logger.error(f"Error saving rule file pattern: {e}")
            raise

    def get_rule_file_patterns(self, rule_id: int) -> list[str]:
        """获取规则的文件模式列表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT file_pattern FROM rule_file_patterns WHERE rule_id = ?", (rule_id,))
                rows = cursor.fetchall()
                return [row[0] for row in rows]
        except Exception as e:
            logger.error(f"Error getting rule file patterns: {e}")
            return []

    def save_review_strategy(self, strategy_data: dict) -> int:
        """保存审查策略"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO review_strategies (
                        name, description, trigger_conditions, review_depth,
                        focus_areas, strictness, project_id, branch_pattern,
                        developer_level, enabled
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        strategy_data.get("name"),
                        strategy_data.get("description"),
                        strategy_data.get("trigger_conditions"),
                        strategy_data.get("review_depth", "standard"),
                        strategy_data.get("focus_areas"),
                        strategy_data.get("strictness", 5),
                        strategy_data.get("project_id"),
                        strategy_data.get("branch_pattern"),
                        strategy_data.get("developer_level"),
                        strategy_data.get("enabled", True),
                    ),
                )
                conn.commit()
                strategy_id = cursor.lastrowid
                logger.info(f"Saved review strategy: {strategy_id}")
                return strategy_id
        except Exception as e:
            logger.error(f"Error saving review strategy: {e}")
            raise

    def get_review_strategies(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """获取审查策略列表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                query = "SELECT * FROM review_strategies WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND (project_id = ? OR project_id IS NULL)"
                    params.append(project_id)

                if enabled is not None:
                    query += " AND enabled = ?"
                    params.append(1 if enabled else 0)

                cursor.execute(query, params)
                rows = cursor.fetchall()

                columns = [desc[0] for desc in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            logger.error(f"Error getting review strategies: {e}")
            return []
