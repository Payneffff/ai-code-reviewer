"""
Unified Database Implementation using databases library
统一数据库实现 - 使用 databases 库提供统一的异步 API
支持 MySQL (aiomysql)
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

import pandas as pd
from databases import Database
from pydantic import BaseModel

from src.utils.log import logger


class IssueSeverity(Enum):
    """问题严重程度"""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueType(Enum):
    """问题类型"""

    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    CODE_SMELL = "code_smell"
    BEST_PRACTICE = "best_practice"


class MergeRequestReviewData(BaseModel):
    model_config = {"extra": "allow"}
    project_name: str
    author: str
    source_branch: str
    target_branch: str
    updated_at: int
    commit_messages: str | None = ""
    score: int = 0
    url: str | None = ""
    review_result: str | None = ""
    additions: int = 0
    deletions: int = 0


class PushReviewData(BaseModel):
    model_config = {"extra": "allow"}
    project_name: str
    author: str
    branch: str
    updated_at: int
    commit_messages: str | None = ""
    score: int = 0
    review_result: str | None = ""
    additions: int = 0
    deletions: int = 0
    url: str | None = ""


class ProjectData(BaseModel):
    model_config = {"extra": "allow"}
    id: int | None = None
    name: str
    url: str | None = ""
    description: str | None = ""
    avatar_url: str | None = ""
    namespace: str | None = ""
    created_at: int = 0
    updated_at: int = 0
    last_activity_at: int = 0
    repository_url: str | None = ""
    default_branch: str | None = "main"
    developers: list[str] = []
    stats: dict = {}
    gitlab_project_id: int | None = None
    language: str | None = ""
    architecture: str | None = ""
    custom_system_prompt: str | None = ""
    custom_user_prompt: str | None = ""
    use_custom_prompt: bool = False


class UserData(BaseModel):
    model_config = {"extra": "allow"}
    username: str
    password_hash: str
    full_name: str | None = ""
    email: str | None = ""
    avatar_url: str | None = ""
    role: str = "user"
    is_active: bool = True
    created_at: int = 0
    updated_at: int = 0


class ProjectMemberData(BaseModel):
    model_config = {"extra": "allow"}
    project_id: int
    user_id: int
    username: str
    access_level: int = 30
    source: str = "commit"
    synced_at: int | None = None


class IssueData(BaseModel):
    model_config = {"extra": "allow"}
    review_log_id: int
    review_type: str = "mr"
    project_name: str | None = ""
    branch: str | None = ""
    issue_type: str
    severity: str
    rule_id: str | None = ""
    title: str | None = ""
    description: str | None = ""
    file_path: str | None = ""
    line_number: int | None = None
    suggestion: str | None = ""
    confidence: float = 0.0
    is_false_positive: bool = False
    created_at: int = 0
    updated_at: int = 0


class FalsePositiveRuleData(BaseModel):
    model_config = {"extra": "allow"}
    project_id: int | None = None
    rule_id: str
    file_pattern: str | None = ""
    line_pattern: str | None = ""
    created_by: int | None = None
    created_at: int = 0


class ReportData(BaseModel):
    model_config = {"extra": "allow"}
    report_type: str
    report_title: str
    report_content: str
    start_time: int
    end_time: int
    generated_at: int = 0
    summary: str | None = ""
    file_path: str | None = ""
    status: str = "completed"


class ReportEntity:
    """报告记录实体（用于类型提示）"""

    def __init__(
        self,
        id: int | None,
        report_type: str,
        report_title: str,
        report_content: str,
        start_time: int,
        end_time: int,
        generated_at: int,
        summary: str | None = None,
        file_path: str | None = None,
        status: str = "completed",
    ):
        self.id = id
        self.report_type = report_type
        self.report_title = report_title
        self.report_content = report_content
        self.start_time = start_time
        self.end_time = end_time
        self.generated_at = generated_at
        self.summary = summary
        self.file_path = file_path
        self.status = status

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "report_type": self.report_type,
            "report_title": self.report_title,
            "report_content": self.report_content,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "generated_at": self.generated_at,
            "summary": self.summary,
            "file_path": self.file_path,
            "status": self.status,
        }


class ReportConfig:
    """报告配置类"""

    TYPE_DAILY = "daily"
    TYPE_WEEKLY = "weekly"
    TYPE_MONTHLY = "monthly"

    TYPE_LABELS = {TYPE_DAILY: "日报", TYPE_WEEKLY: "周报", TYPE_MONTHLY: "月报"}

    @classmethod
    def is_valid_type(cls, report_type: str) -> bool:
        """检查报告类型是否有效"""
        return report_type in [cls.TYPE_DAILY, cls.TYPE_WEEKLY, cls.TYPE_MONTHLY]

    @classmethod
    def get_type_label(cls, report_type: str) -> str:
        """获取报告类型的中文名称"""
        return cls.TYPE_LABELS.get(report_type, "未知类型")


class FalsePositiveRuleEntity:
    """误报规则实体（用于类型提示）"""

    def __init__(
        self,
        project_id: int | None = None,
        rule_id: str = "",
        file_pattern: str = "",
        line_pattern: str = "",
        created_by: int | None = None,
        created_at: int = 0,
    ):
        self.project_id = project_id
        self.rule_id = rule_id
        self.file_pattern = file_pattern
        self.line_pattern = line_pattern
        self.created_by = created_by
        self.created_at = created_at


@dataclass
class IssueEntity:
    """问题实体"""

    review_log_id: int
    issue_type: str
    severity: str
    title: str
    review_type: str = "mr"
    project_name: str | None = None
    branch: str | None = None
    description: str | None = None
    rule_id: str | None = None
    file_path: str | None = None
    line_number: int | None = None
    suggestion: str | None = None
    confidence: float | None = None
    is_false_positive: bool = False
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "review_log_id": self.review_log_id,
            "review_type": self.review_type,
            "project_name": self.project_name,
            "branch": self.branch,
            "issue_type": self.issue_type,
            "severity": self.severity,
            "rule_id": self.rule_id,
            "title": self.title,
            "description": self.description,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "suggestion": self.suggestion,
            "confidence": self.confidence,
            "is_false_positive": self.is_false_positive,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class MergeRequestReviewEntity:
    """MR审查记录实体"""

    def __init__(
        self,
        project_name: str,
        author: str,
        source_branch: str,
        target_branch: str,
        updated_at: int,
        commit_messages: str = "",
        score: int = 0,
        url: str = "",
        review_result: str = "",
        additions: int = 0,
        deletions: int = 0,
    ):
        self.project_name = project_name
        self.author = author
        self.source_branch = source_branch
        self.target_branch = target_branch
        self.updated_at = updated_at
        self.commit_messages = commit_messages
        self.score = score
        self.url = url
        self.review_result = review_result
        self.additions = additions
        self.deletions = deletions


class PushReviewEntity:
    """Push审查记录实体"""

    def __init__(
        self,
        project_name: str,
        author: str,
        branch: str,
        updated_at: int,
        commit_messages: str = "",
        score: int = 0,
        review_result: str = "",
        additions: int = 0,
        deletions: int = 0,
        url: str = "",
    ):
        self.project_name = project_name
        self.author = author
        self.branch = branch
        self.updated_at = updated_at
        self.commit_messages = commit_messages
        self.score = score
        self.review_result = review_result
        self.additions = additions
        self.deletions = deletions
        self.url = url


class ProjectEntity:
    """项目实体"""

    def __init__(
        self,
        name: str,
        url: str = "",
        description: str = "",
        avatar_url: str = "",
        namespace: str = "",
        created_at: int = 0,
        updated_at: int = 0,
        last_activity_at: int = 0,
        repository_url: str = "",
        default_branch: str = "main",
        developers: list = None,
        stats: dict = None,
        gitlab_project_id: int | None = None,
        language: str = "",
        architecture: str = "",
    ):
        self.name = name
        self.url = url
        self.description = description
        self.avatar_url = avatar_url
        self.namespace = namespace
        self.created_at = created_at
        self.updated_at = updated_at
        self.last_activity_at = last_activity_at
        self.repository_url = repository_url
        self.default_branch = default_branch
        self.developers = developers or []
        self.stats = stats or {}
        self.gitlab_project_id = gitlab_project_id
        self.language = language
        self.architecture = architecture


class UserEntity:
    """用户实体"""

    def __init__(
        self,
        username: str,
        password_hash: str,
        full_name: str = "",
        email: str = "",
        avatar_url: str = "",
        role: str = "user",
        is_active: bool = True,
        created_at: int = 0,
        updated_at: int = 0,
    ):
        self.username = username
        self.password_hash = password_hash
        self.full_name = full_name
        self.email = email
        self.avatar_url = avatar_url
        self.role = role
        self.is_active = is_active
        self.created_at = created_at
        self.updated_at = updated_at


class ProjectMemberEntity:
    """项目成员实体"""

    def __init__(
        self,
        project_id: int,
        user_id: int,
        username: str,
        access_level: int = 30,
        source: str = "commit",
        synced_at: int | None = None,
    ):
        self.project_id = project_id
        self.user_id = user_id
        self.username = username
        self.access_level = access_level
        self.source = source
        self.synced_at = synced_at


class UnifiedDatabase:
    """统一数据库实现 - 使用 databases 库"""

    def __init__(self, database_url: str):
        """
        初始化统一数据库

        Args:
            database_url: 数据库 URL
                - MySQL: mysql+aiomysql://user:pass@host:port/db
        """
        self.database_url = database_url
        self.database = Database(database_url)
        logger.debug(f"UnifiedDatabase initialized with MySQL")

    async def connect(self) -> None:
        """连接数据库"""
        await self.database.connect()
        logger.debug(f"Connected to MySQL database")

    async def disconnect(self) -> None:
        """断开数据库连接"""
        await self.database.disconnect()
        logger.debug(f"Disconnected from MySQL database")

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
        await self._migrate_review_issues_table()  # 迁移：添加 review_type 字段
        await self._create_false_positive_rules_table()
        await self._create_report_records_table()
        await self._create_review_rules_table()
        await self._create_review_strategies_table()
        logger.debug("Database tables initialized for MySQL")

    async def _ensure_connection(self) -> None:
        """确保数据库连接是活跃的"""
        # 检查连接池是否存在且运行中
        pool = getattr(self.database, "_pool", None)

        # 如果连接池不存在，或者已关闭，尝试重新连接
        if pool is None:
            logger.debug("数据库连接池未初始化，尝试重新连接...")
            await self._reconnect()
            return

        # 检查连接池是否已关闭
        if hasattr(pool, "_is_closed") and pool._is_closed:
            logger.debug("数据库连接池已关闭，尝试重新连接...")
            await self._reconnect()
            return

        # 尝试执行简单查询验证连接是否真正可用
        try:
            # 使用 asyncio.wait_for 添加超时保护，避免长时间卡住
            import asyncio
            await asyncio.wait_for(self.database.fetch_one("SELECT 1"), timeout=5.0)
        except Exception as e:
            logger.warning(f"数据库连接测试失败（超时或异常），尝试重新连接: {e}")
            await self._reconnect()

    async def _reconnect(self) -> None:
        """重新连接数据库"""
        try:
            # 先断开旧连接（如果存在）
            if hasattr(self.database, "_pool") and self.database._pool is not None:
                try:
                    await self.database.disconnect()
                except Exception:
                    pass  # 忽略断开连接时的错误

            # 建立新连接
            await self.connect()
            logger.debug("数据库重新连接成功")
        except Exception as e:
            logger.error(f"数据库重新连接失败: {e}")
            raise

    async def _execute(self, query: str, values: dict | None = None) -> Any:
        """执行 SQL 查询"""
        await self._ensure_connection()
        return await self.database.execute(query=query, values=values or {})

    async def _fetch_all(self, query: str, values: dict | None = None) -> list:
        """获取所有结果"""
        await self._ensure_connection()
        return await self.database.fetch_all(query=query, values=values or {})

    async def _fetch_one(self, query: str, values: dict | None = None) -> Any:
        """获取单个结果"""
        await self._ensure_connection()
        return await self.database.fetch_one(query=query, values=values or {})

    def _safe_pagination(self, limit: int, offset: int) -> tuple[int, int]:
        """安全分页参数处理"""
        return max(1, min(int(limit), 1000)), max(0, int(offset))

    async def _create_index_if_not_exists(self, index_name: str, table_name: str, columns: str) -> None:
        """安全创建索引"""
        check_sql = f"SELECT 1 FROM information_schema.statistics WHERE table_name = '{table_name}' AND index_name = '{index_name}'"
        result = await self._fetch_one(check_sql)
        if result:
            return
        create_sql = f"CREATE INDEX {index_name} ON {table_name}({columns})"
        await self._execute(create_sql)

    async def _create_mr_review_log_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS mr_review_log (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                project_name VARCHAR(255) COMMENT '项目名称',
                author VARCHAR(100) COMMENT '作者',
                source_branch VARCHAR(255) COMMENT '源分支',
                target_branch VARCHAR(255) COMMENT '目标分支',
                updated_at BIGINT COMMENT '更新时间戳',
                commit_messages TEXT COMMENT '提交信息',
                score INT COMMENT '审查分数',
                url VARCHAR(500) COMMENT 'MR链接',
                review_result TEXT COMMENT '审查结果',
                additions INT DEFAULT 0 COMMENT '新增行数',
                deletions INT DEFAULT 0 COMMENT '删除行数',
                status VARCHAR(50) DEFAULT 'pending' COMMENT '状态',
                processed_by VARCHAR(100) COMMENT '处理者',
                processed_at BIGINT COMMENT '处理时间戳',
                process_note TEXT COMMENT '处理备注'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='MR审查日志表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_mr_updated", "mr_review_log", "updated_at DESC")

    async def _create_push_review_log_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS push_review_log (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                project_name VARCHAR(255) COMMENT '项目名称',
                author VARCHAR(100) COMMENT '作者',
                branch VARCHAR(255) COMMENT '分支名称',
                updated_at BIGINT COMMENT '更新时间戳',
                commit_messages TEXT COMMENT '提交信息',
                score INT COMMENT '审查分数',
                review_result TEXT COMMENT '审查结果',
                additions INT DEFAULT 0 COMMENT '新增行数',
                deletions INT DEFAULT 0 COMMENT '删除行数',
                url VARCHAR(500) COMMENT '提交链接',
                status VARCHAR(50) DEFAULT 'pending' COMMENT '状态',
                processed_by VARCHAR(100) COMMENT '处理者',
                processed_at BIGINT COMMENT '处理时间戳',
                process_note TEXT COMMENT '处理备注'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Push审查日志表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_push_updated", "push_review_log", "updated_at DESC")

    async def _create_projects_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS projects (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                name VARCHAR(255) NOT NULL UNIQUE COMMENT '项目名称',
                url VARCHAR(500) COMMENT '项目URL',
                description TEXT COMMENT '项目描述',
                avatar_url VARCHAR(500) COMMENT '项目头像',
                namespace VARCHAR(255) COMMENT '命名空间',
                created_at BIGINT DEFAULT 0 COMMENT '创建时间戳',
                updated_at BIGINT DEFAULT 0 COMMENT '更新时间戳',
                last_activity_at BIGINT DEFAULT 0 COMMENT '最后活动时间',
                repository_url VARCHAR(500) COMMENT '仓库URL',
                default_branch VARCHAR(100) COMMENT '默认分支',
                developers TEXT COMMENT '开发者列表',
                stats TEXT COMMENT '项目统计信息',
                gitlab_project_id INT COMMENT 'GitLab项目ID',
                language VARCHAR(100) COMMENT '主要语言',
                architecture VARCHAR(100) COMMENT '架构框架',
                custom_system_prompt TEXT COMMENT '自定义系统提示词',
                custom_user_prompt TEXT COMMENT '自定义用户提示词',
                use_custom_prompt TINYINT(1) DEFAULT 0 COMMENT '是否使用自定义提示词'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_projects_name", "projects", "name")

    async def _create_file_review_log_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS file_review_log (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                project_id INT NOT NULL COMMENT '项目ID',
                project_name VARCHAR(255) NOT NULL COMMENT '项目名称',
                user_id VARCHAR(100) NOT NULL COMMENT '用户ID',
                branch VARCHAR(255) NOT NULL COMMENT '分支名',
                file_paths TEXT NOT NULL COMMENT '文件路径列表（JSON）',
                review_result TEXT COMMENT '审查结果（JSON）',
                score FLOAT COMMENT '审查评分',
                file_count INT DEFAULT 1 COMMENT '文件数量',
                additions INT DEFAULT 0 COMMENT '新增行数',
                deletions INT DEFAULT 0 COMMENT '删除行数',
                created_at BIGINT COMMENT '创建时间戳',
                status VARCHAR(50) DEFAULT 'pending' COMMENT '处理状态',
                processed_by VARCHAR(100) COMMENT '处理者',
                processed_at BIGINT COMMENT '处理时间戳',
                process_note TEXT COMMENT '处理备注'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文件审查日志表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_file_review_project", "file_review_log", "project_id")

    async def _create_users_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                username VARCHAR(100) UNIQUE NOT NULL COMMENT '用户名',
                password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
                full_name VARCHAR(100) COMMENT '全名',
                email VARCHAR(100) COMMENT '邮箱',
                avatar_url VARCHAR(500) COMMENT '头像URL',
                role VARCHAR(20) DEFAULT 'user' COMMENT '角色',
                is_active TINYINT(1) DEFAULT 1 COMMENT '是否激活',
                created_at BIGINT COMMENT '创建时间戳',
                updated_at BIGINT COMMENT '更新时间戳',
                last_login_at BIGINT COMMENT '最后登录时间戳',
                password_changed_at BIGINT COMMENT '密码修改时间戳'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_users_username", "users", "username")

    async def _create_project_members_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS project_members (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                project_id INT NOT NULL COMMENT '项目ID',
                user_id INT NOT NULL COMMENT '用户ID',
                username VARCHAR(100) NOT NULL COMMENT '用户名',
                access_level INT DEFAULT 30 COMMENT '访问级别',
                source VARCHAR(20) DEFAULT 'commit' COMMENT '来源',
                synced_at BIGINT COMMENT '同步时间戳',
                UNIQUE(project_id, user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目成员表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_project_members_project", "project_members", "project_id")

    async def _create_chat_tables(self) -> None:
        await self._execute("""
            CREATE TABLE IF NOT EXISTS chat_review_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                session_id VARCHAR(255) UNIQUE NOT NULL COMMENT '会话ID',
                project_id INT NOT NULL COMMENT '项目ID',
                user_id VARCHAR(100) NOT NULL COMMENT '用户ID',
                branch VARCHAR(255) COMMENT '分支名',
                title VARCHAR(500) COMMENT '会话标题',
                tags TEXT COMMENT '标签（JSON）',
                created_at BIGINT COMMENT '创建时间戳',
                updated_at BIGINT COMMENT '更新时间戳',
                message_count INT DEFAULT 0 COMMENT '消息数量',
                is_deleted TINYINT(1) DEFAULT 0 COMMENT '是否删除'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话审查会话表'
        """)

        await self._execute("""
            CREATE TABLE IF NOT EXISTS chat_review_messages (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                session_id VARCHAR(255) NOT NULL COMMENT '会话ID',
                role VARCHAR(50) NOT NULL COMMENT '角色（user/assistant）',
                content TEXT NOT NULL COMMENT '消息内容',
                created_at BIGINT COMMENT '创建时间戳'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话审查消息表'
        """)

        await self._create_index_if_not_exists("idx_chat_sessions_project", "chat_review_sessions", "project_id")
        await self._create_index_if_not_exists("idx_chat_messages_session", "chat_review_messages", "session_id")

    async def _create_review_issues_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS review_issues (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                review_log_id INT NOT NULL COMMENT '审查日志ID',
                review_type VARCHAR(20) DEFAULT 'mr' COMMENT '审查类型 (mr/push/file)',
                project_name VARCHAR(255) COMMENT '项目名称',
                branch VARCHAR(255) COMMENT '分支名',
                issue_type VARCHAR(20) NOT NULL COMMENT '问题类型',
                severity VARCHAR(10) NOT NULL COMMENT '严重程度',
                rule_id VARCHAR(50) COMMENT '规则ID',
                title VARCHAR(200) COMMENT '问题标题',
                description TEXT COMMENT '问题描述',
                file_path VARCHAR(500) COMMENT '文件路径',
                line_number INT COMMENT '行号',
                suggestion TEXT COMMENT '修复建议',
                confidence DECIMAL(3,2) COMMENT '置信度',
                is_false_positive TINYINT(1) DEFAULT 0 COMMENT '是否误报',
                feedback_status VARCHAR(20) COMMENT '反馈状态',
                feedback_note TEXT COMMENT '反馈备注',
                feedback_author VARCHAR(100) COMMENT '反馈者',
                feedback_time BIGINT COMMENT '反馈时间戳',
                created_at BIGINT COMMENT '创建时间戳',
                updated_at BIGINT COMMENT '更新时间戳'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审查问题表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_review_log", "review_issues", "review_log_id")

    async def _migrate_review_issues_table(self) -> None:
        """迁移 review_issues 表，添加新字段"""
        try:
            # 检查并添加 review_type 字段
            check_query = """
                SELECT COUNT(*) as count FROM information_schema.columns
                WHERE table_name = 'review_issues' AND column_name = 'review_type'
            """
            result = await self._fetch_one(check_query)
            if result and result["count"] == 0:
                alter_query = """
                    ALTER TABLE review_issues
                    ADD COLUMN review_type VARCHAR(20) DEFAULT 'mr' COMMENT '审查类型 (mr/push/file)'
                """
                await self._execute(alter_query)
                logger.debug("已添加 review_type 字段到 review_issues 表")
            else:
                logger.debug("review_type 字段已存在，跳过迁移")

            # 检查并添加 project_name 字段
            check_query = """
                SELECT COUNT(*) as count FROM information_schema.columns
                WHERE table_name = 'review_issues' AND column_name = 'project_name'
            """
            result = await self._fetch_one(check_query)
            if result and result["count"] == 0:
                alter_query = """
                    ALTER TABLE review_issues
                    ADD COLUMN project_name VARCHAR(255) COMMENT '项目名称' AFTER review_type
                """
                await self._execute(alter_query)
                logger.debug("已添加 project_name 字段到 review_issues 表")
            else:
                logger.debug("project_name 字段已存在，跳过迁移")

            # 检查并添加 branch 字段
            check_query = """
                SELECT COUNT(*) as count FROM information_schema.columns
                WHERE table_name = 'review_issues' AND column_name = 'branch'
            """
            result = await self._fetch_one(check_query)
            if result and result["count"] == 0:
                alter_query = """
                    ALTER TABLE review_issues
                    ADD COLUMN branch VARCHAR(255) COMMENT '分支名' AFTER project_name
                """
                await self._execute(alter_query)
                logger.debug("已添加 branch 字段到 review_issues 表")
            else:
                logger.debug("branch 字段已存在，跳过迁移")
        except Exception as e:
            logger.warning(f"迁移 review_issues 表失败: {e}")

    async def _create_false_positive_rules_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS false_positive_rules (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                project_id INT COMMENT '项目ID',
                rule_id VARCHAR(50) NOT NULL COMMENT '规则ID',
                file_pattern VARCHAR(200) COMMENT '文件模式',
                line_pattern VARCHAR(500) COMMENT '行模式',
                created_by INT COMMENT '创建者ID',
                created_at BIGINT COMMENT '创建时间戳'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='误报规则表'
        """
        await self._execute(query)

    async def _create_report_records_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS report_records (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                report_type VARCHAR(20) NOT NULL COMMENT '报告类型',
                report_title VARCHAR(200) NOT NULL COMMENT '报告标题',
                report_content TEXT NOT NULL COMMENT '报告内容',
                start_time BIGINT NOT NULL COMMENT '开始时间戳',
                end_time BIGINT NOT NULL COMMENT '结束时间戳',
                generated_at BIGINT COMMENT '生成时间戳',
                summary TEXT COMMENT '摘要',
                file_path VARCHAR(500) COMMENT '文件路径',
                status VARCHAR(20) DEFAULT 'completed' COMMENT '状态'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='报告记录表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_report_type", "report_records", "report_type")

    async def _create_review_rules_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS review_rules (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                name VARCHAR(255) NOT NULL COMMENT '规则名称',
                project_id INT COMMENT '项目ID',
                rule_type VARCHAR(20) NOT NULL COMMENT '规则类型',
                keywords TEXT COMMENT '关键词',
                prompt_template TEXT NOT NULL COMMENT '提示词模板',
                priority INT DEFAULT 0 COMMENT '优先级',
                enabled TINYINT(1) DEFAULT 1 COMMENT '是否启用',
                created_at BIGINT COMMENT '创建时间戳'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审查规则表'
        """
        await self._execute(query)
        await self._create_index_if_not_exists("idx_review_rules_project", "review_rules", "project_id")

    async def _create_review_strategies_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS review_strategies (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
                name VARCHAR(255) NOT NULL COMMENT '策略名称',
                description TEXT COMMENT '描述',
                trigger_conditions TEXT COMMENT '触发条件（JSON）',
                review_depth VARCHAR(20) DEFAULT 'standard' COMMENT '审查深度',
                focus_areas TEXT COMMENT '关注领域（JSON）',
                strictness INT DEFAULT 5 COMMENT '严格程度（1-10）',
                project_id INT COMMENT '项目ID',
                branch_pattern VARCHAR(255) COMMENT '分支模式',
                developer_level VARCHAR(20) COMMENT '开发者级别',
                enabled TINYINT(1) DEFAULT 1 COMMENT '是否启用',
                created_at BIGINT COMMENT '创建时间戳'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审查策略表'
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

    async def insert_mr_review_log(self, data: MergeRequestReviewData | dict) -> int:
        """插入 MR 审查记录，返回新插入记录的 ID"""
        if isinstance(data, dict):
            data = MergeRequestReviewData(**data)
        query = """
            INSERT INTO mr_review_log
            (project_name, author, source_branch, target_branch, updated_at,
             commit_messages, score, url, review_result, additions, deletions)
            VALUES (:project_name, :author, :source_branch, :target_branch, :updated_at,
                    :commit_messages, :score, :url, :review_result, :additions, :deletions)
        """
        values = {
            "project_name": data.project_name,
            "author": data.author,
            "source_branch": data.source_branch,
            "target_branch": data.target_branch,
            "updated_at": data.updated_at,
            "commit_messages": data.commit_messages,
            "score": data.score,
            "url": data.url,
            "review_result": data.review_result,
            "additions": data.additions,
            "deletions": data.deletions,
        }
        await self._execute(query, values)

        # 获取最后插入的 ID
        result = await self._fetch_one("SELECT LAST_INSERT_ID() as id")
        if result and result["id"]:
            logger.debug(f"插入 MR 审查记录，ID: {result['id']}")
            return int(result["id"])

        # 备选方案：查询最大的 ID
        result = await self._fetch_one("SELECT MAX(id) as id FROM mr_review_log")
        if result and result["id"]:
            logger.debug(f"插入 MR 审查记录（备选方案），ID: {result['id']}")
            return int(result["id"])

        logger.warning("无法获取新插入记录的 ID")
        return 0

    async def update_mr_review_log(self, log_id: int, updates: dict) -> bool:
        """更新 MR 审查记录"""
        if not updates:
            return False

        set_clauses = []
        values = {"log_id": log_id}

        for key, value in updates.items():
            if key in ["review_result", "score"]:
                set_clauses.append(f"{key} = :{key}")
                values[key] = value

        if not set_clauses:
            return False

        query = f"""
            UPDATE mr_review_log
            SET {", ".join(set_clauses)}
            WHERE id = :log_id
        """
        await self._execute(query, values)
        logger.debug(f"更新 MR 审查记录，ID: {log_id}")
        return True

    async def update_push_review_log(self, log_id: int, updates: dict) -> bool:
        """更新 Push 审查记录"""
        if not updates:
            return False

        set_clauses = []
        values = {"log_id": log_id}

        for key, value in updates.items():
            if key in ["review_result", "score"]:
                set_clauses.append(f"{key} = :{key}")
                values[key] = value

        if not set_clauses:
            return False

        query = f"""
            UPDATE push_review_log
            SET {", ".join(set_clauses)}
            WHERE id = :log_id
        """
        await self._execute(query, values)
        logger.debug(f"更新 Push 审查记录，ID: {log_id}")
        return True

    async def get_mr_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        branch: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 MR 审查记录"""
        where_clause = "WHERE 1=1"
        values = {}

        if branch:
            where_clause += " AND source_branch = :branch"
            values["branch"] = branch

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

        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"""
            SELECT id, project_name, author, source_branch, target_branch, updated_at,
                   commit_messages, score, url, review_result, additions, deletions,
                   status, processed_by, processed_at, process_note
            FROM mr_review_log
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT {safe_limit} OFFSET {safe_offset}
        """

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            return df, total
        return pd.DataFrame(), total

    async def insert_push_review_log(self, data: PushReviewData | dict) -> int:
        """插入 Push 审查记录，返回新插入记录的 ID"""
        if isinstance(data, dict):
            data = PushReviewData(**data)
        query = """
            INSERT INTO push_review_log
            (project_name, author, branch, updated_at, commit_messages,
             score, review_result, additions, deletions, url)
            VALUES (:project_name, :author, :branch, :updated_at, :commit_messages,
                    :score, :review_result, :additions, :deletions, :url)
        """
        values = {
            "project_name": data.project_name,
            "author": data.author,
            "branch": data.branch,
            "updated_at": data.updated_at,
            "commit_messages": data.commit_messages,
            "score": data.score,
            "review_result": data.review_result,
            "additions": data.additions,
            "deletions": data.deletions,
            "url": data.url,
        }
        await self._execute(query, values)

        # 获取最后插入的 ID
        result = await self._fetch_one("SELECT LAST_INSERT_ID() as id")
        if result and result["id"]:
            logger.debug(f"插入 Push 审查记录，ID: {result['id']}")
            return int(result["id"])

        # 备选方案：查询最大的 ID
        result = await self._fetch_one("SELECT MAX(id) as id FROM push_review_log")
        if result and result["id"]:
            logger.debug(f"插入 Push 审查记录（备选方案），ID: {result['id']}")
            return int(result["id"])

        logger.warning("无法获取新插入记录的 ID")
        return 0

    async def get_push_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        branch: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 Push 审查记录"""
        where_clause = "WHERE 1=1"
        values = {}

        if branch:
            where_clause += " AND branch = :branch"
            values["branch"] = branch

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

        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"""
            SELECT id, project_name, author, branch, updated_at, commit_messages,
                   score, url, review_result, additions, deletions,
                   status, processed_by, processed_at, process_note
            FROM push_review_log
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT {safe_limit} OFFSET {safe_offset}
        """

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            return df, total
        return pd.DataFrame(), total

    async def insert_project(self, project: ProjectData | dict) -> int:
        """插入或更新项目"""
        if isinstance(project, dict):
            project = ProjectData(**project)
        query = """
            INSERT INTO projects
            (name, url, description, avatar_url, namespace, created_at, updated_at,
             last_activity_at, repository_url, default_branch, developers, stats, language, architecture)
            VALUES (:name, :url, :description, :avatar_url, :namespace, :created_at, :updated_at,
                    :last_activity_at, :repository_url, :default_branch, :developers, :stats, :language, :architecture)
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

    async def get_project(self, project_id: int) -> ProjectData | None:
        """根据 ID 获取项目"""
        query = """
            SELECT id, name, url, description, avatar_url, namespace,
                   created_at, updated_at, last_activity_at,
                   repository_url, default_branch, developers, stats, language, architecture,
                   custom_system_prompt, custom_user_prompt, use_custom_prompt
            FROM projects WHERE id = :project_id
        """
        row = await self._fetch_one(query, {"project_id": project_id})
        if row:
            return ProjectData(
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
                custom_system_prompt=row["custom_system_prompt"] if "custom_system_prompt" in row else None,
                custom_user_prompt=row["custom_user_prompt"] if "custom_user_prompt" in row else None,
                use_custom_prompt=bool(row["use_custom_prompt"] if "use_custom_prompt" in row else 0),
            )
        return None

    async def get_project_by_name(self, name: str) -> ProjectData | None:
        """根据名称获取项目"""
        query = """
            SELECT id, name, url, description, avatar_url, namespace,
                   created_at, updated_at, last_activity_at,
                   repository_url, default_branch, developers, stats, language, architecture
            FROM projects WHERE name = :name
        """
        row = await self._fetch_one(query, {"name": name})
        if row:
            return ProjectData(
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
        values = {}

        if search:
            where_clause = "WHERE name LIKE :search"
            values["search"] = f"%{search}%"

        count_query = f"SELECT COUNT(*) as cnt FROM projects {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        safe_limit = max(1, min(int(limit), 1000))
        safe_offset = max(0, int(offset))
        query = f"""
            SELECT id, name, url, description, avatar_url, namespace,
                   created_at, updated_at, last_activity_at,
                   repository_url, default_branch, developers, stats, language, architecture
            FROM projects
            {where_clause}
            ORDER BY updated_at DESC
            LIMIT {safe_limit} OFFSET {safe_offset}
        """

        rows = await self._fetch_all(query, values)
        if rows:
            df = pd.DataFrame([dict(row) for row in rows])
            return df, total
        return pd.DataFrame(), total

    async def update_project(self, project: ProjectData | dict) -> bool:
        """更新项目信息"""
        if isinstance(project, dict):
            project = ProjectData(**project)
        query = """
            UPDATE projects
            SET url = :url, description = :description, avatar_url = :avatar_url, namespace = :namespace,
                updated_at = :updated_at, last_activity_at = :last_activity_at, repository_url = :repository_url,
                default_branch = :default_branch, developers = :developers, stats = :stats,
                language = :language, architecture = :architecture,
                custom_system_prompt = :custom_system_prompt, custom_user_prompt = :custom_user_prompt,
                use_custom_prompt = :use_custom_prompt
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
            "custom_system_prompt": project.custom_system_prompt,
            "custom_user_prompt": project.custom_user_prompt,
            "use_custom_prompt": 1 if project.use_custom_prompt else 0,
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
        values = {}

        if project_id is not None:
            where_clause += " AND project_id = :project_id"
            values["project_id"] = project_id

        if user_id is not None:
            where_clause += " AND user_id = :user_id"
            values["user_id"] = user_id

        safe_limit, _ = self._safe_pagination(limit, 0)
        query = f"""
            SELECT session_id, project_id, user_id, branch, title, tags,
                   created_at, updated_at, message_count
            FROM chat_review_sessions
            {where_clause}
            ORDER BY updated_at DESC LIMIT {safe_limit}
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

    async def delete_chat_session(self, session_id: str) -> None:
        """删除对话会话"""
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
        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"""
            SELECT role, content, created_at
            FROM chat_review_messages
            WHERE session_id = :session_id
            ORDER BY created_at ASC
            LIMIT {safe_limit} OFFSET {safe_offset}
        """
        values = {"session_id": session_id}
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
        safe_limit, _ = self._safe_pagination(limit, 0)
        query = f"""
            SELECT id, session_id, role, content, created_at
            FROM chat_review_messages
            WHERE session_id = :session_id AND content LIKE :keyword
            ORDER BY created_at DESC LIMIT {safe_limit}
        """
        values = {"session_id": session_id, "keyword": f"%{keyword}%"}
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

    async def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
        """获取审查记录详情"""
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

    async def insert_file_review_log(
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
        # 使用 fetch_one 执行 INSERT 并获取插入的 ID
        # 对于 MySQL，我们需要使用 LAST_INSERT_ID()，但要确保在同一个连接中执行
        async with self.database.connection() as connection:
            # 执行 INSERT
            result = await connection.execute(query=query, values=values)
            logger.debug(f"插入文件审查日志结果: {type(result)}, result={result}")

            # 获取最后插入的 ID
            row = await connection.fetch_one("SELECT LAST_INSERT_ID() as id")
            logger.debug(f"LAST_INSERT_ID() 查询结果: {type(row)}, row={row}")

            if row:
                # Record 对象可以像字典一样通过索引访问
                try:
                    lastrowid = row[0]  # 通过索引访问
                    logger.debug(f"通过 row[0] 获取到 ID: {lastrowid}")
                    if lastrowid:
                        return lastrowid
                except Exception as e:
                    logger.warning(f"通过 row[0] 获取失败: {e}")

                # 尝试通过属性访问
                if hasattr(row, "id"):
                    logger.debug(f"通过 row.id 获取到 ID: {row.id}")
                    return row.id

                # 尝试转换为字典
                try:
                    row_dict = dict(row)
                    if "id" in row_dict:
                        logger.debug(f"通过 dict(row)['id'] 获取到 ID: {row_dict['id']}")
                        return row_dict["id"]
                except Exception as e:
                    logger.warning(f"转换为字典失败: {e}")

            logger.error(f"无法获取插入的 ID: {row}")
            return 0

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
        values = {}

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

        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"""
            SELECT id, project_id, project_name, user_id AS author, branch, file_paths,
                   review_result, score, file_count, additions, deletions, created_at,
                   status, processed_by, processed_at, process_note
            FROM file_review_log
            {where_clause}
            ORDER BY created_at DESC
            LIMIT {safe_limit} OFFSET {safe_offset}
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

    async def create_user(self, user: UserData | dict) -> int:
        """创建用户"""
        if isinstance(user, dict):
            user = UserData(**user)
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

    async def get_user_by_username(self, username: str) -> dict | None:
        """根据用户名获取用户"""
        query = """
            SELECT id, username, password_hash, full_name, email, avatar_url,
                   role, is_active, created_at, updated_at, last_login_at, password_changed_at
            FROM users WHERE username = :username
        """
        row = await self._fetch_one(query, {"username": username})
        return dict(row) if row else None

    async def get_user_by_id(self, user_id: int) -> dict | None:
        """根据 ID 获取用户"""
        query = """
            SELECT id, username, password_hash, full_name, email, avatar_url,
                   role, is_active, created_at, updated_at, last_login_at
            FROM users WHERE id = :user_id
        """
        row = await self._fetch_one(query, {"user_id": user_id})
        return dict(row) if row else None

    async def get_all_users(
        self, limit: int = 50, offset: int = 0, include_inactive: bool = False
    ) -> tuple[pd.DataFrame, int]:
        """获取所有用户列表"""
        where_clause = "" if include_inactive else "WHERE is_active = 1"
        values = {}

        count_query = f"SELECT COUNT(*) as cnt FROM users {where_clause}"
        result = await self._fetch_one(count_query, values)
        total = result["cnt"] if result else 0

        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"""
            SELECT id, username, full_name, email, avatar_url, role,
                   is_active, created_at, updated_at, last_login_at
            FROM users
            {where_clause}
            ORDER BY created_at DESC
            LIMIT {safe_limit} OFFSET {safe_offset}
        """

        rows = await self._fetch_all(query, values)
        if rows:
            return pd.DataFrame([dict(row) for row in rows]), total
        return pd.DataFrame(), total

    async def update_user_password(self, user_id: int, password_hash: str, set_password_changed: bool = False) -> bool:
        """更新用户密码"""
        current_time = int(time.time())
        if set_password_changed:
            query = "UPDATE users SET password_hash = :password_hash, updated_at = :updated_at, password_changed_at = :password_changed_at WHERE id = :user_id"
            values = {
                "password_hash": password_hash,
                "updated_at": current_time,
                "password_changed_at": current_time,
                "user_id": user_id,
            }
        else:
            query = "UPDATE users SET password_hash = :password_hash, updated_at = :updated_at WHERE id = :user_id"
            values = {"password_hash": password_hash, "updated_at": current_time, "user_id": user_id}
        await self._execute(query, values)
        return True

    async def update_user_login_time(self, user_id: int) -> bool:
        """更新用户最后登录时间"""
        query = "UPDATE users SET last_login_at = :last_login_at WHERE id = :user_id"
        values = {"last_login_at": int(time.time()), "user_id": user_id}
        await self._execute(query, values)
        return True

    async def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """切换用户启用状态"""
        query = "UPDATE users SET is_active = :is_active, updated_at = :updated_at WHERE id = :user_id"
        values = {"is_active": 1 if is_active else 0, "updated_at": int(time.time()), "user_id": user_id}
        await self._execute(query, values)
        return True

    async def add_project_member(self, member: ProjectMemberData | dict) -> bool:
        """添加项目成员"""
        if isinstance(member, dict):
            member = ProjectMemberData(**member)
        query = """
            INSERT INTO project_members
            (project_id, user_id, username, access_level, source, synced_at)
            VALUES (:project_id, :user_id, :username, :access_level, :source, :synced_at)
            ON DUPLICATE KEY UPDATE
                access_level = VALUES(access_level),
                source = VALUES(source),
                synced_at = VALUES(synced_at)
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

    async def get_user_projects(self, user_id: int) -> list[dict]:
        """获取用户关联的项目列表"""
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

    async def get_project_members(self, project_id: int) -> list[dict]:
        """获取项目的成员列表"""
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

    async def check_project_membership(self, user_id: int, project_id: int) -> bool:
        """检查用户是否是项目成员"""
        query = "SELECT COUNT(*) as cnt FROM project_members WHERE project_id = :project_id AND user_id = :user_id"
        result = await self._fetch_one(query, {"project_id": project_id, "user_id": user_id})
        return (result["cnt"] if result else 0) > 0

    async def update_project_member_access(self, project_id: int, user_id: int, access_level: int) -> bool:
        """更新项目成员权限级别"""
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

    async def get_accessible_project_ids(self, user_id: int, role: str) -> list[int]:
        """获取用户可访问的项目 ID 列表"""
        if role == "admin":
            query = "SELECT id FROM projects"
            rows = await self._fetch_all(query, {})
        else:
            query = "SELECT DISTINCT project_id FROM project_members WHERE user_id = :user_id"
            rows = await self._fetch_all(query, {"user_id": user_id})
        return [row["id"] if "id" in row else row["project_id"] for row in rows]

    async def insert_review_issues(self, issues: list[IssueData | dict]) -> None:
        """批量插入审查问题

        使用 executemany 进行批量插入，提高性能
        """
        if not issues:
            return

        query = """
            INSERT INTO review_issues (
                review_log_id, review_type, project_name, branch, issue_type, severity, rule_id,
                title, description, file_path, line_number,
                suggestion, confidence, is_false_positive,
                created_at, updated_at
            ) VALUES (:review_log_id, :review_type, :project_name, :branch, :issue_type, :severity, :rule_id,
                      :title, :description, :file_path, :line_number,
                      :suggestion, :confidence, :is_false_positive,
                      :created_at, :updated_at)
        """

        # 将所有问题转换为参数列表
        values_list = []
        for issue in issues:
            if isinstance(issue, dict):
                issue = IssueData(**issue)
            values = {
                "review_log_id": issue.review_log_id,
                "review_type": issue.review_type,
                "project_name": issue.project_name,
                "branch": issue.branch,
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
            values_list.append(values)

        # 使用批量插入提高性能
        try:
            await self._ensure_connection()
            async with self.database.connection() as connection:
                await connection.execute_many(query, values_list)
            logger.debug(f"批量插入 {len(values_list)} 条问题记录成功")
        except Exception as e:
            logger.error(f"批量插入问题记录失败: {e}")
            # 如果批量插入失败，回退到逐条插入
            logger.warning("回退到逐条插入模式")
            for values in values_list:
                try:
                    await self._execute(query, values)
                except Exception as e2:
                    logger.error(f"逐条插入失败: {e2}, values={values}")

    async def get_review_issues(
        self,
        review_log_id: int | None = None,
        issue_type: str | None = None,
        severity: str | None = None,
        is_false_positive: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询审查问题"""
        where_clause = "WHERE 1=1"
        values = {}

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

        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"SELECT * FROM review_issues {where_clause} ORDER BY created_at DESC LIMIT {safe_limit} OFFSET {safe_offset}"
        rows = await self._fetch_all(query, values)
        if rows:
            return pd.DataFrame([dict(row) for row in rows]), total
        return pd.DataFrame(), total

    async def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
        """标记误报"""
        query = "UPDATE review_issues SET is_false_positive = :is_false_positive, updated_at = :updated_at WHERE id = :issue_id"
        values = {
            "is_false_positive": 1 if is_false_positive else 0,
            "updated_at": int(time.time()),
            "issue_id": issue_id,
        }
        await self._execute(query, values)

    async def insert_false_positive_rule(self, rule: FalsePositiveRuleData | dict) -> int:
        """插入误报规则"""
        if isinstance(rule, dict):
            rule = FalsePositiveRuleData(**rule)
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

    async def get_false_positive_rules(self, project_id: int | None = None, rule_id: str | None = None) -> pd.DataFrame:
        """查询误报规则"""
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

    async def insert_report_record(self, data: ReportData | dict) -> int:
        """插入报告记录"""
        if isinstance(data, dict):
            data = ReportData(**data)
        query = """
            INSERT INTO report_records
            (report_type, report_title, report_content, start_time, end_time, generated_at, summary, file_path, status)
            VALUES (:report_type, :report_title, :report_content, :start_time, :end_time, :generated_at, :summary, :file_path, :status)
        """
        values = {
            "report_type": data.report_type,
            "report_title": data.report_title,
            "report_content": data.report_content,
            "start_time": data.start_time,
            "end_time": data.end_time,
            "generated_at": data.generated_at,
            "summary": data.summary,
            "file_path": data.file_path,
            "status": data.status,
        }
        result = await self._execute(query, values)
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    async def get_report_record(self, report_id: int) -> dict | None:
        """根据 ID 获取报告记录"""
        query = "SELECT * FROM report_records WHERE id = :report_id"
        row = await self._fetch_one(query, {"report_id": report_id})
        return dict(row) if row else None

    async def get_report_records(
        self,
        report_type: str | None = None,
        start_time_gte: int | None = None,
        start_time_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询报告记录列表"""
        where_clause = "WHERE 1=1"
        values = {}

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

        safe_limit, safe_offset = self._safe_pagination(limit, offset)
        query = f"""
            SELECT * FROM report_records
            {where_clause}
            ORDER BY generated_at DESC
            LIMIT {safe_limit} OFFSET {safe_offset}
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

    async def save_review_rule(self, rule_data: dict) -> int:
        """保存自定义审查规则"""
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

    async def get_review_rules(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """获取自定义审查规则列表"""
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

    async def save_rule_file_pattern(self, rule_id: int, file_pattern: str) -> int:
        """保存规则文件模式关联"""
        query = "INSERT INTO rule_file_patterns (rule_id, file_pattern) VALUES (:rule_id, :file_pattern)"
        result = await self._execute(query, {"rule_id": rule_id, "file_pattern": file_pattern})
        return result.lastrowid if hasattr(result, "lastrowid") else 0

    async def get_rule_file_patterns(self, rule_id: int) -> list[str]:
        """获取规则的文件模式列表"""
        query = "SELECT file_pattern FROM rule_file_patterns WHERE rule_id = :rule_id"
        rows = await self._fetch_all(query, {"rule_id": rule_id})
        return [row["file_pattern"] for row in rows]

    async def save_review_strategy(self, strategy_data: dict) -> int:
        """保存审查策略"""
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

    async def get_review_strategies(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """获取审查策略列表"""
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
