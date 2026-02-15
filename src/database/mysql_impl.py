"""
异步MySQL数据库实现 - 使用aiomysql驱动
Async MySQL database implementation using aiomysql driver
提供高性能的异步数据库操作和优化的连接池管理
"""

import json
import time

import aiomysql
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.database.base import BaseDatabase
from src.database.mysql_user_async_impl import AsyncMySQLUserMixin
from src.entity.project_entity import ProjectEntity
from src.utils.log import logger


class AsyncMySQLDatabase(AsyncMySQLUserMixin, BaseDatabase):
    """异步MySQL数据库实现 - 使用连接池和异步IO"""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        database: str,
        pool_size: int = 10,
        max_overflow: int = 20,
        pool_timeout: int = 30,
        pool_recycle: int = 3600,
    ):
        """
        初始化异步MySQL数据库（优化连接池配置）

        Args:
            host: MySQL主机地址
            port: MySQL端口
            username: 用户名
            password: 密码
            database: 数据库名称
            pool_size: 连接池大小（默认10）- 适合300日活用户
            max_overflow: 最大溢出连接数（默认20）- 高峰期使用
            pool_timeout: 连接池超时秒数（默认30）
            pool_recycle: 连接回收时间秒数（默认3600，1小时）
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database

        # ==================== 连接池配置 ====================
        # 计算公式：pool_size + max_overflow = 最大并发连接数
        # 300日活用户 ≈ 25-37次查询/小时，峰值约50-100次/分钟
        # 配置10+20=30个连接足够支撑
        self.pool_config = {
            "host": host,
            "port": port,
            "user": username,
            "password": password,
            "db": database,
            "charset": "utf8mb4",
            "autocommit": False,  # 使用事务管理
            "pool_size": pool_size,  # 常驻连接池大小
            "max_overflow": max_overflow,  # 额外连接数
            "pool_timeout": pool_timeout,  # 获取连接超时
            "pool_recycle": pool_recycle,  # 连接回收时间（避免MySQL超时断开）
            "echo": False,  # 生产环境关闭SQL日志
        }

        # 创建异步引擎（SQLAlchemy 2.0+ 语法）
        database_url = f"mysql+aiomysql://{username}:{password}@{host}:{port}/{database}?charset=utf8mb4"
        self.async_engine = create_async_engine(
            database_url,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            pool_recycle=pool_recycle,
            pool_pre_ping=True,  # 连接前检查有效性
            echo=False,
        )

        # 创建会话工厂
        self.async_session_factory = sessionmaker(bind=self.async_engine, class_=AsyncSession, expire_on_commit=False)

        logger.info(f"异步MySQL连接池已初始化: pool_size={pool_size}, max_overflow={max_overflow}")

    async def _get_connection(self) -> aiomysql.Connection:
        """获取异步MySQL连接"""
        return await aiomysql.connect(**self.pool_config)

    async def init_db(self) -> None:
        """初始化数据库表结构"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            # 创建 mr_review_log 表
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS mr_review_log (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    project_name VARCHAR(255) COMMENT '项目名称',
                    author VARCHAR(100) COMMENT '提交者',
                    source_branch VARCHAR(255) COMMENT '源分支',
                    target_branch VARCHAR(255) COMMENT '目标分支',
                    updated_at BIGINT COMMENT '更新时间戳（秒）',
                    commit_messages TEXT COMMENT '提交信息',
                    score INT COMMENT '审查分数（0-100）',
                    url VARCHAR(500) COMMENT 'MR链接',
                    review_result TEXT COMMENT '审查结果内容',
                    additions INT DEFAULT 0 COMMENT '新增行数',
                    deletions INT DEFAULT 0 COMMENT '删除行数',
                    status VARCHAR(50) DEFAULT 'pending' COMMENT '处理状态',
                    processed_by VARCHAR(100) COMMENT '处理人',
                    processed_at BIGINT COMMENT '处理时间',
                    process_note TEXT COMMENT '处理备注',
                    INDEX idx_mr_updated (updated_at DESC)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='MR审查记录表'
            """)

            # 创建 push_review_log 表
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS push_review_log (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    project_name VARCHAR(255) COMMENT '项目名称',
                    author VARCHAR(100) COMMENT '提交者',
                    branch VARCHAR(255) COMMENT '分支名称',
                    updated_at BIGINT COMMENT '更新时间戳（秒）',
                    commit_messages TEXT COMMENT '提交信息',
                    score INT COMMENT '审查分数（0-100）',
                    review_result TEXT COMMENT '审查结果内容',
                    additions INT DEFAULT 0 COMMENT '新增行数',
                    deletions INT DEFAULT 0 COMMENT '删除行数',
                    url VARCHAR(500) COMMENT 'Push链接',
                    status VARCHAR(50) DEFAULT 'pending' COMMENT '处理状态',
                    processed_by VARCHAR(100) COMMENT '处理人',
                    processed_at BIGINT COMMENT '处理时间',
                    process_note TEXT COMMENT '处理备注',
                    INDEX idx_push_updated (updated_at DESC)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Push审查记录表'
            """)

            # 创建 projects 表
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    name VARCHAR(255) NOT NULL UNIQUE COMMENT '项目名称（唯一）',
                    url VARCHAR(500) COMMENT '项目URL',
                    description TEXT COMMENT '项目描述',
                    avatar_url VARCHAR(500) COMMENT '项目头像URL',
                    namespace VARCHAR(255) COMMENT '项目命名空间',
                    created_at BIGINT DEFAULT 0 COMMENT '创建时间戳（秒）',
                    updated_at BIGINT DEFAULT 0 COMMENT '更新时间戳（秒）',
                    last_activity_at BIGINT DEFAULT 0 COMMENT '最后活动时间戳（秒）',
                    repository_url VARCHAR(500) COMMENT '仓库URL',
                    default_branch VARCHAR(100) COMMENT '默认分支',
                    developers TEXT COMMENT '开发者列表（JSON）',
                    stats TEXT COMMENT '项目统计信息（JSON）',
                    gitlab_project_id INT COMMENT 'GitLab项目ID',
                    language VARCHAR(100) COMMENT '主要编程语言（JSON）',
                    architecture VARCHAR(100) COMMENT '架构类型（JSON）',
                    custom_system_prompt TEXT COMMENT '项目自定义System Prompt',
                    custom_user_prompt TEXT COMMENT '项目自定义User Prompt',
                    use_custom_prompt TINYINT(1) DEFAULT 0 COMMENT '是否启用自定义提示词',
                    INDEX idx_name (name),
                    INDEX idx_namespace (namespace)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目信息表'
            """)

            # 创建 file_review_log 表
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS file_review_log (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    project_id INT NOT NULL COMMENT '项目ID',
                    project_name VARCHAR(255) NOT NULL COMMENT '项目名称',
                    user_id VARCHAR(100) NOT NULL COMMENT '用户ID',
                    branch VARCHAR(255) NOT NULL COMMENT '分支名称',
                    file_paths TEXT NOT NULL COMMENT '文件路径列表（JSON）',
                    review_result TEXT COMMENT '审查结果内容',
                    score FLOAT COMMENT '审查分数（0-100）',
                    file_count INT DEFAULT 1 COMMENT '文件数量',
                    additions INT DEFAULT 0 COMMENT '新增行数',
                    deletions INT DEFAULT 0 COMMENT '删除行数',
                    created_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '创建时间戳（秒）',
                    status VARCHAR(50) DEFAULT 'pending' COMMENT '处理状态',
                    processed_by VARCHAR(100) COMMENT '处理人',
                    processed_at BIGINT COMMENT '处理时间',
                    process_note TEXT COMMENT '处理备注',
                    INDEX idx_project (project_id),
                    INDEX idx_created (created_at DESC),
                    INDEX idx_user (user_id),
                    INDEX idx_project_created (project_id, created_at DESC, user_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文件审查记录表'
            """)

            # 创建对话审查相关表
            await self.init_chat_review_db(cursor)

            # ===== Phase 2: 自定义审查规则表 =====
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS review_rules (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    name VARCHAR(255) NOT NULL COMMENT '规则名称',
                    project_id INT COMMENT '项目ID（NULL表示全局规则）',
                    rule_type VARCHAR(20) NOT NULL COMMENT '规则类型',
                    keywords TEXT COMMENT '触发关键词（JSON数组）',
                    prompt_template TEXT NOT NULL COMMENT '自定义提示词模板（Jinja2格式）',
                    priority INT DEFAULT 0 COMMENT '优先级（数字越大优先级越高）',
                    enabled TINYINT(1) DEFAULT 1 COMMENT '是否启用',
                    created_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '创建时间',
                    INDEX idx_project_id (project_id),
                    INDEX idx_rule_type (rule_type),
                    INDEX idx_priority (priority),
                    INDEX idx_enabled (enabled),
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='自定义审查规则表'
            """)

            # ===== Phase 2: 规则文件模式关联表 =====
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS rule_file_patterns (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    rule_id INT NOT NULL COMMENT '规则ID',
                    file_pattern VARCHAR(255) NOT NULL COMMENT '文件匹配模式（如 *.py, src/**/*.vue）',
                    INDEX idx_rule_id (rule_id),
                    INDEX idx_file_pattern (file_pattern),
                    FOREIGN KEY (rule_id) REFERENCES review_rules(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='规则文件模式关联表'
            """)

            # ===== Phase 2: 审查策略表 =====
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS review_strategies (
                    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                    name VARCHAR(255) NOT NULL COMMENT '策略名称',
                    description TEXT COMMENT '策略描述',
                    trigger_conditions TEXT COMMENT '触发条件（JSON：mr_types, branch_patterns, max_files, max_lines等）',
                    review_depth VARCHAR(20) DEFAULT 'standard' COMMENT '审查深度',
                    focus_areas TEXT COMMENT '重点关注领域（JSON数组）',
                    strictness INT DEFAULT 5 COMMENT '严格程度（1-10）',
                    project_id INT COMMENT '项目ID（NULL表示全局）',
                    branch_pattern VARCHAR(255) COMMENT '分支匹配模式（如 feature/*, hotfix/*）',
                    developer_level VARCHAR(20) COMMENT '开发者级别',
                    enabled TINYINT(1) DEFAULT 1 COMMENT '是否启用',
                    created_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '创建时间',
                    INDEX idx_project_id (project_id),
                    INDEX idx_branch_pattern (branch_pattern),
                    INDEX idx_enabled (enabled),
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='智能审查策略表'
            """)

            await conn.commit()
            await cursor.close()
            await conn.close()
            logger.info(f"异步MySQL数据库初始化成功: {self.host}:{self.port}/{self.database}")
        except Exception as e:
            logger.error(f"异步MySQL数据库初始化失败: {e}")
            raise

    async def init_chat_review_db(self, cursor) -> None:
        """初始化对话审查数据库表"""
        # 创建会话表
        await cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_review_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                session_id VARCHAR(255) UNIQUE NOT NULL COMMENT '会话ID（唯一）',
                project_id INT NOT NULL COMMENT '项目ID',
                user_id VARCHAR(100) NOT NULL COMMENT '用户ID',
                branch VARCHAR(255) COMMENT '分支名称',
                title VARCHAR(500) COMMENT '会话标题',
                tags TEXT COMMENT '标签列表（JSON）',
                created_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '创建时间戳（秒）',
                updated_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '更新时间戳（秒）',
                message_count INT DEFAULT 0 COMMENT '消息数量',
                is_deleted TINYINT(1) DEFAULT 0 COMMENT '软删除标记',
                INDEX idx_session_project (project_id),
                INDEX idx_session_user (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话审查会话表'
        """)

        # 创建消息表
        await cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_review_messages (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                session_id VARCHAR(255) NOT NULL COMMENT '会话ID',
                role VARCHAR(50) NOT NULL COMMENT '角色（user/assistant）',
                content TEXT NOT NULL COMMENT '消息内容',
                created_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '创建时间戳（秒）',
                INDEX idx_message_session (session_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话审查消息表'
        """)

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
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                INSERT INTO chat_review_sessions
                (session_id, project_id, user_id, branch, title, created_at)
                VALUES (%s, %s, %s, %s, %s)
            """,
                (session_id, project_id, user_id, branch, title or created_at),
            )
            await conn.commit()
            await cursor.close()
            await conn.close()
        except Exception as e:
            logger.error(f"异步插入对话会话失败: {e}")
            raise

    async def get_chat_session(self, session_id: str) -> dict | None:
        """获取对话会话"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                SELECT session_id, project_id, user_id, branch, title,
                       created_at, updated_at, message_count
                FROM chat_review_sessions
                WHERE session_id = %s
            """,
                (session_id,),
            )
            row = await cursor.fetchone()
            await cursor.close()
            await conn.close()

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
        except Exception as e:
            logger.error(f"异步获取对话会话失败: {e}")
            return None

    async def get_chat_sessions(
        self, project_id: int | None = None, user_id: str | None = None, limit: int = 50
    ) -> list[dict]:
        """获取对话会话列表"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            query = """
                SELECT session_id, project_id, user_id, branch, title, tags,
                       created_at, updated_at, message_count
                FROM chat_review_sessions
                WHERE 1=1
            """
            params = []

            if project_id is not None:
                query += " AND project_id = %s"
                params.append(project_id)

            if user_id is not None:
                query += " AND user_id = %s"
                params.append(user_id)

            query += " ORDER BY updated_at DESC LIMIT %s"
            params.append(limit)

            await cursor.execute(query, params)

            sessions = []
            async for row in cursor:
                sessions.append(
                    {
                        "session_id": row[0],
                        "project_id": row[1],
                        "user_id": row[2],
                        "branch": row[3],
                        "title": row[4],
                        "tags": json.loads(row[5]) if row[5] else [],
                        "created_at": row[6],
                        "updated_at": row[7],
                        "message_count": row[8],
                    }
                )

            await cursor.close()
            await conn.close()
            return sessions
        except Exception as e:
            logger.error(f"异步获取对话会话列表失败: {e}")
            return []

    async def update_chat_session(
        self, session_id: str, title: str | None = None, updated_at: int | None = None, tags: str | None = None
    ) -> None:
        """更新对话会话"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            if updated_at is not None:
                await cursor.execute(
                    """
                    UPDATE chat_review_sessions
                    SET updated_at = %s
                    WHERE session_id = %s
                """,
                    (updated_at, session_id),
                )

            if title is not None:
                await cursor.execute(
                    """
                    UPDATE chat_review_sessions
                    SET title = %s
                    WHERE session_id = %s
                """,
                    (title, session_id),
                )

            if tags is not None:
                await cursor.execute(
                    """
                    UPDATE chat_review_sessions
                    SET tags = %s
                    WHERE session_id = %s
                """,
                    (tags, session_id),
                )

            # 更新消息数量
            await cursor.execute(
                """
                UPDATE chat_review_sessions
                SET message_count = (
                    SELECT COUNT(*) FROM chat_review_messages
                    WHERE session_id = %s
                )
                WHERE session_id = %s
            """,
                (session_id, session_id),
            )

            await conn.commit()
            await cursor.close()
            await conn.close()
        except Exception as e:
            logger.error(f"异步更新对话会话失败: {e}")
            raise

    async def delete_chat_session(self, session_id: str) -> None:
        """删除对话会话及其所有消息"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            # 软删除：标记为已删除
            await cursor.execute(
                """
                UPDATE chat_review_sessions
                SET is_deleted = 1
                WHERE session_id = %s
            """,
                (session_id,),
            )

            await conn.commit()
            await cursor.close()
            await conn.close()
            logger.info(f"软删除会话: {session_id}")
        except Exception as e:
            logger.error(f"异步删除对话会话失败: {e}")
            raise

    async def insert_chat_message(
        self, session_id: str, role: str, content: str, created_at: int | None = None
    ) -> None:
        """插入对话消息"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                INSERT INTO chat_review_messages
                (session_id, role, content, created_at)
                VALUES (%s, %s, %s, %s)
            """,
                (session_id, role, content, created_at),
            )
            await conn.commit()
            await cursor.close()
            await conn.close()
        except Exception as e:
            logger.error(f"异步插入对话消息失败: {e}")
            raise

    async def get_chat_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> list[dict]:
        """获取会话的消息列表（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                SELECT role, content, created_at
                FROM chat_review_messages
                WHERE session_id = %s
                ORDER BY created_at ASC
                LIMIT %s OFFSET %s
            """,
                (session_id, limit, offset),
            )

            messages = []
            async for row in cursor:
                messages.append({"role": row[0], "content": row[1], "created_at": row[2]})

            await cursor.close()
            await conn.close()
            return messages
        except Exception as e:
            logger.error(f"异步获取对话消息失败: {e}")
            return []

    async def get_latest_session(self, project_id: int, user_id: str) -> dict | None:
        """获取用户的最新会话"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                SELECT session_id, project_id, user_id, branch, title, tags,
                       created_at, updated_at, message_count
                FROM chat_review_sessions
                WHERE project_id = %s AND user_id = %s AND is_deleted = 0
                ORDER BY updated_at DESC
                LIMIT 1
            """,
                (project_id, user_id),
            )
            row = await cursor.fetchone()
            await cursor.close()
            await conn.close()

            if row:
                return {
                    "session_id": row[0],
                    "project_id": row[1],
                    "user_id": row[2],
                    "branch": row[3],
                    "title": row[4],
                    "tags": json.loads(row[5]) if row[5] else [],
                    "created_at": row[6],
                    "updated_at": row[7],
                    "message_count": row[8],
                }
            return None
        except Exception as e:
            logger.error(f"异步获取最新会话失败: {e}")
            return None

    async def search_chat_messages(self, session_id: str, keyword: str, limit: int = 20) -> list[dict]:
        """搜索会话中的消息"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                SELECT id, session_id, role, content, created_at
                FROM chat_review_messages
                WHERE session_id = %s AND content LIKE %s
                ORDER BY created_at DESC
                LIMIT %s
            """,
                (session_id, f"%{keyword}%", limit),
            )

            messages = []
            async for row in cursor:
                messages.append(
                    {"id": row[0], "session_id": row[1], "role": row[2], "content": row[3], "created_at": row[4]}
                )

            await cursor.close()
            await conn.close()
            return messages
        except Exception as e:
            logger.error(f"异步搜索对话消息失败: {e}")
            return []

    async def get_message_by_id(self, message_id: int) -> dict | None:
        """根据ID获取消息"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                SELECT id, session_id, role, content, created_at
                FROM chat_review_messages
                WHERE id = %s
            """,
                (message_id,),
            )
            row = await cursor.fetchone()
            await cursor.close()
            await conn.close()

            if row:
                return {"id": row[0], "session_id": row[1], "role": row[2], "content": row[3], "created_at": row[4]}
            return None
        except Exception as e:
            logger.error(f"异步获取消息失败: {e}")
            return None

    async def update_chat_message(self, message_id: int, content: str) -> bool:
        """更新对话消息（编辑功能）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            await cursor.execute(
                """
                UPDATE chat_review_messages
                SET content = %s
                WHERE id = %s
            """,
                (content, message_id),
            )
            await conn.commit()

            # 更新会话的 updated_at 时间戳
            await cursor.execute(
                """
                UPDATE chat_review_sessions
                SET updated_at = %s
                WHERE session_id = (
                    SELECT session_id FROM chat_review_messages WHERE id = %s
                )
            """,
                (int(time.time()), message_id),
            )
            await conn.commit()

            affected_rows = cursor.rowcount
            await cursor.close()
            await conn.close()
            return affected_rows > 0
        except Exception as e:
            logger.error(f"异步更新对话消息失败: {e}")
            return False

    async def delete_chat_message(self, message_id: int) -> bool:
        """删除对话消息（软删除）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            # 删除消息
            await cursor.execute("DELETE FROM chat_review_messages WHERE id = %s", (message_id,))

            # 更新会话的消息数量和更新时间
            await cursor.execute(
                """
                UPDATE chat_review_sessions
                SET message_count = message_count - 1,
                    updated_at = %s
                WHERE session_id = (
                    SELECT session_id FROM chat_review_messages WHERE id = %s
                )
            """,
                (int(time.time()), message_id),
            )

            await conn.commit()
            affected_rows = cursor.rowcount
            await cursor.close()
            await conn.close()
            return affected_rows > 0
        except Exception as e:
            logger.error(f"异步删除对话消息失败: {e}")
            return False

    async def get_all_tags(self, project_id: int, user_id: str) -> list[str]:
        """获取用户在项目中的所有标签"""
        try:
            sessions = await self.get_chat_sessions(project_id=project_id, user_id=user_id, limit=1000)

            all_tags = set()
            for session in sessions:
                tags = session.get("tags", [])
                all_tags.update(tags)

            return sorted(list(all_tags))
        except Exception as e:
            logger.error(f"异步获取所有标签失败: {e}")
            return []

    # ==================== MR/Push 审查记录方法 ====================

    async def insert_mr_review_log(self, entity) -> None:
        """插入 MR 审查记录"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO mr_review_log
                    (project_name, author, source_branch, target_branch, updated_at,
                     commit_messages, score, url, review_result, additions, deletions)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                await conn.commit()
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting MR review log: {e}")
            raise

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
        """查询 MR 审查记录（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if authors:
                    placeholders = ",".join(["%s"] * len(authors))
                    where_clause += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ",".join(["%s"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if status:
                    where_clause += " AND status = %s"
                    params.append(status)

                if updated_at_gte is not None:
                    where_clause += " AND updated_at >= %s"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    where_clause += " AND updated_at <= %s"
                    params.append(updated_at_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM mr_review_log {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = f"""
                    SELECT project_name, author, source_branch, target_branch, updated_at,
                           commit_messages, score, url, review_result, additions, deletions,
                           status, processed_by, processed_at, process_note
                    FROM mr_review_log
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])
                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error retrieving MR review logs: {e}")
            return pd.DataFrame(), 0

    async def insert_push_review_log(self, entity) -> None:
        """插入 Push 审查记录"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO push_review_log
                    (project_name, author, branch, updated_at, commit_messages,
                     score, review_result, additions, deletions, url)
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                )
                await conn.commit()
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting push review log: {e}")
            raise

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
        """查询 Push 审查记录（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if authors:
                    placeholders = ",".join(["%s"] * len(authors))
                    where_clause += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ",".join(["%s"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if status:
                    where_clause += " AND status = %s"
                    params.append(status)

                if updated_at_gte is not None:
                    where_clause += " AND updated_at >= %s"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    where_clause += " AND updated_at <= %s"
                    params.append(updated_at_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM push_review_log {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = f"""
                    SELECT project_name, author, branch, updated_at, commit_messages,
                           score, url, review_result, additions, deletions,
                           status, processed_by, processed_at, process_note
                    FROM push_review_log
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])
                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error retrieving push review logs: {e}")
            return pd.DataFrame(), 0

    async def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute("SELECT 1")
                await cursor.fetchone()
                return True
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"MySQL connection test failed: {e}")
            return False

    # ==================== 项目管理方法 ====================

    async def insert_project(self, project) -> int:
        """插入或更新项目信息"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO projects
                    (name, url, description, avatar_url, namespace, created_at, updated_at,
                     last_activity_at, repository_url, default_branch, developers, stats, language, architecture)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                await conn.commit()
                # 获取插入/更新的项目 ID
                await cursor.execute("SELECT id FROM projects WHERE name = %s", (project.name,))
                result = await cursor.fetchone()
                return result[0] if result else 0
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting project: {e}")
            raise

    async def get_project(self, project_id: int) -> ProjectEntity | None:
        """根据 ID 获取项目"""
        try:
            from src.entity.project_entity import ProjectEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                    WHERE id = %s
                """,
                    (project_id,),
                )
                row = await cursor.fetchone()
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
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting project: {e}")
            return None

    async def get_project_by_name(self, name: str) -> ProjectEntity | None:
        """根据名称获取项目"""
        try:
            from src.entity.project_entity import ProjectEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                    WHERE name = %s
                """,
                    (name,),
                )
                row = await cursor.fetchone()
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
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting project by name: {e}")
            return None

    async def list_projects(self, limit: int = 50, offset: int = 0, search: str | None = None) -> tuple[pd.DataFrame, int]:
        """获取项目列表"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 查询总数
                count_query = "SELECT COUNT(*) FROM projects"
                count_params = []

                if search:
                    count_query += " WHERE name LIKE %s"
                    count_params.append(f"%{search}%")

                await cursor.execute(count_query, count_params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                """
                params = []

                if search:
                    query += " WHERE name LIKE %s"
                    params.append(f"%{search}%")

                query += " ORDER BY updated_at DESC LIMIT %s OFFSET %s"
                params.extend([limit, offset])

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error listing projects: {e}")
            return pd.DataFrame(), 0

    async def update_project(self, project) -> bool:
        """更新项目信息"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    UPDATE projects
                    SET url = %s, description = %s, avatar_url = %s, namespace = %s,
                        updated_at = %s, last_activity_at = %s, repository_url = %s,
                        default_branch = %s, developers = %s, stats = %s, language = %s, architecture = %s
                    WHERE id = %s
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
                await conn.commit()
                return cursor.rowcount > 0
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error updating project: {e}")
            return False

    async def get_project_stats(self, project_id: int) -> dict:
        """获取项目统计信息"""
        try:
            from src.entity.project_entity import ProjectEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 获取项目基本信息
                project = await self.get_project(project_id)
                if not project:
                    return {}

                # 从 MR 审查记录统计
                await cursor.execute(
                    """
                    SELECT
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM mr_review_log
                    WHERE project_name = %s
                """,
                    (project.name,),
                )
                mr_stats = await cursor.fetchone()

                # 从 Push 审查记录统计
                await cursor.execute(
                    """
                    SELECT
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM push_review_log
                    WHERE project_name = %s
                """,
                    (project.name,),
                )
                push_stats = await cursor.fetchone()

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
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting project stats: {e}")
            return {}

    async def batch_get_project_stats(self, project_ids: list[int]) -> dict[int, dict]:
        """批量获取项目统计信息（优化 N+1 查询）"""
        try:
            if not project_ids:
                return {}

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 首先获取项目名称映射
                project_name_map = {}
                placeholders = ",".join(["%s"] * len(project_ids))
                await cursor.execute(
                    f"""
                    SELECT id, name FROM projects WHERE id IN ({placeholders})
                """,
                    tuple(project_ids),
                )

                for row in await cursor.fetchall():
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
                    WHERE project_name IN ({','.join(['%s'] * len(project_name_map.values()))})
                    GROUP BY project_name
                """
                await cursor.execute(mr_query, list(project_name_map.values()))
                mr_stats_map = {row[0]: row for row in await cursor.fetchall()}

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
                    WHERE project_name IN ({','.join(['%s'] * len(project_name_map.values()))})
                    GROUP BY project_name
                """
                await cursor.execute(push_query, list(project_name_map.values()))
                push_stats_map = {row[0]: row for row in await cursor.fetchall()}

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
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error batch getting project stats: {e}")
            return {}

    # ==================== 文件审查和问题管理方法 ====================

    async def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
        """获取审查记录详情"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                if review_type == "mr":
                    query = "SELECT * FROM mr_review_log WHERE id = %s"
                elif review_type == "push":
                    query = "SELECT * FROM push_review_log WHERE id = %s"
                elif review_type == "file":
                    query = "SELECT * FROM file_review_log WHERE id = %s"
                else:
                    return None

                await cursor.execute(query, (log_id,))
                row = await cursor.fetchone()

                if not row:
                    return None

                # 解析 JSON 字段
                detail = dict(row)
                if review_type == "file" and "file_paths" in detail:
                    try:
                        detail["file_paths"] = json.loads(detail["file_paths"])
                    except (json.JSONDecodeError, TypeError, KeyError):
                        detail["file_paths"] = []

                # 对于文件审查，将 user_id 映射为 author（保持与其他类型一致）
                if review_type == "file" and "user_id" in detail:
                    detail["author"] = detail["user_id"]

                return detail
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting review log detail: {e}")
            return None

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
        try:
            from datetime import datetime, timezone

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                if created_at is None:
                    created_at = int(datetime.now(timezone.utc).timestamp())

                file_paths_json = json.dumps(file_paths) if isinstance(file_paths, (list, dict)) else str(file_paths)

                await cursor.execute(
                    """
                    INSERT INTO file_review_log
                    (project_id, project_name, user_id, branch, file_paths,
                     review_result, score, file_count, additions, deletions, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                await conn.commit()
                return cursor.lastrowid
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting file review log: {e}")
            logger.error(f"Params: project_id={project_id}, user_id={user_id}, file_paths={file_paths}")
            raise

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
        """获取文件审查记录（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if project_id is not None:
                    where_clause += " AND project_id = %s"
                    params.append(project_id)

                if user_id:
                    where_clause += " AND user_id = %s"
                    params.append(user_id)

                if branch:
                    where_clause += " AND branch = %s"
                    params.append(branch)

                if status:
                    where_clause += " AND status = %s"
                    params.append(status)

                if project_names:
                    placeholders = ",".join(["%s"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM file_review_log {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = f"""
                    SELECT id, project_id, project_name, user_id AS author, branch, file_paths,
                           review_result, score, file_count, additions, deletions, created_at,
                           status, processed_by, processed_at, process_note
                    FROM file_review_log
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                # 解析 JSON 字段
                if "file_paths" in df.columns:
                    df["file_paths"] = df["file_paths"].apply(lambda x: json.loads(x) if x else [])

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting file review logs: {e}")
            return pd.DataFrame(), 0

    async def update_review_log_status(
        self, review_type: str, log_id: int, status: str, processed_by: str, process_note: str | None = None
    ) -> bool:
        """更新审查日志的处理状态"""
        try:
            from datetime import datetime, timezone

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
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
                await cursor.execute(
                    f"""
                    UPDATE {table}
                    SET status = %s, processed_by = %s, processed_at = %s, process_note = %s
                    WHERE id = %s
                """,
                    (status, processed_by, processed_at, process_note, log_id),
                )

                await conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated {table} record {log_id} status to {status} by {processed_by}")
                    return True
                else:
                    logger.warning(f"No {table} record found with id {log_id}")
                    return False
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error updating review log status: {e}")
            return False

    async def insert_review_issues(self, issues: list) -> None:
        """批量插入审查问题"""
        try:
            from src.entity.issue_entity import IssueEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                for issue in issues:
                    if not isinstance(issue, IssueEntity):
                        logger.warning(f"Skipping non-IssueEntity object: {type(issue)}")
                        continue

                    await cursor.execute(
                        """
                        INSERT INTO review_issues (
                            review_log_id, issue_type, severity, rule_id,
                            title, description, file_path, line_number,
                            suggestion, confidence, is_false_positive,
                            created_at, updated_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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

                await conn.commit()
                logger.info(f"Inserted {len(issues)} review issues")
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting review issues: {e}")
            raise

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
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                query = "SELECT * FROM review_issues WHERE 1=1"
                params = []

                if review_log_id is not None:
                    query += " AND review_log_id = %s"
                    params.append(review_log_id)

                if issue_type is not None:
                    query += " AND issue_type = %s"
                    params.append(issue_type)

                if severity is not None:
                    query += " AND severity = %s"
                    params.append(severity)

                if is_false_positive is not None:
                    query += " AND is_false_positive = %s"
                    params.append(1 if is_false_positive else 0)

                # 获取总数
                count_query = query.replace("SELECT *", "SELECT COUNT(*)")
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 分页查询
                query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
                params.extend([limit, offset])

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting review issues: {e}")
            return pd.DataFrame(), 0

    async def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
        """标记误报"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    UPDATE review_issues
                    SET is_false_positive = %s, updated_at = %s
                    WHERE id = %s
                """,
                    (1 if is_false_positive else 0, int(time.time()), issue_id),
                )
                await conn.commit()
                logger.info(f"Marked issue {issue_id} as false_positive={is_false_positive}")
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error marking false positive: {e}")
            raise

    async def insert_false_positive_rule(self, rule) -> int:
        """插入误报规则"""
        try:
            from src.entity.issue_entity import FalsePositiveRuleEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO false_positive_rules (
                        project_id, rule_id, file_pattern,
                        line_pattern, created_by, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s)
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

                await conn.commit()
                rule_id = cursor.lastrowid
                logger.info(f"Inserted false positive rule {rule_id}")
                return rule_id
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting false positive rule: {e}")
            raise

    async def get_false_positive_rules(self, project_id: int | None = None, rule_id: str | None = None) -> pd.DataFrame:
        """查询误报规则"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                query = "SELECT * FROM false_positive_rules WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND project_id = %s"
                    params.append(project_id)

                if rule_id is not None:
                    query += " AND rule_id = %s"
                    params.append(rule_id)

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                return pd.DataFrame(rows, columns=columns)
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting false positive rules: {e}")
            return pd.DataFrame()

    # ==================== 报告记录相关方法 ====================

    async def insert_report_record(self, entity) -> int:
        """插入报告记录"""
        try:
            from src.entity.report_entity import ReportEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO report_records
                    (report_type, report_title, report_content, start_time, end_time, generated_at, summary, file_path, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                await conn.commit()
                return cursor.lastrowid
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting report record: {e}")
            raise

    async def get_report_record(self, report_id: int) -> dict | None:
        """根据 ID 获取报告记录"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute("SELECT * FROM report_records WHERE id = %s", (report_id,))
                row = await cursor.fetchone()

                if row:
                    return dict(row)
                return None
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting report record: {e}")
            return None

    async def get_report_records(
        self,
        report_type: str | None = None,
        start_time_gte: int | None = None,
        start_time_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询报告记录列表（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if report_type:
                    where_clause += " AND report_type = %s"
                    params.append(report_type)

                if start_time_gte:
                    where_clause += " AND generated_at >= %s"
                    params.append(start_time_gte)

                if start_time_lte:
                    where_clause += " AND generated_at <= %s"
                    params.append(start_time_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM report_records {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                data_query = f"""
                    SELECT * FROM report_records
                    {where_clause}
                    ORDER BY generated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])

                await cursor.execute(data_query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting report records: {e}")
            return pd.DataFrame(), 0

    async def get_latest_report(self, report_type: str) -> dict | None:
        """获取指定类型的最新报告"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute(
                    """
                    SELECT * FROM report_records
                    WHERE report_type = %s
                    ORDER BY generated_at DESC
                    LIMIT 1
                """,
                    (report_type,),
                )
                row = await cursor.fetchone()

                if row:
                    return dict(row)
                return None
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting latest report: {e}")
            return None

    # ==================== Phase 2: 自定义审查规则相关方法实现 ====================

    async def save_review_rule(self, rule_data: dict) -> int:
        """保存自定义审查规则"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO review_rules (
                        name, project_id, rule_type, keywords, prompt_template,
                        priority, enabled
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        rule_data.get('name'),
                        rule_data.get('project_id'),
                        rule_data.get('rule_type'),
                        rule_data.get('keywords'),
                        rule_data.get('prompt_template'),
                        rule_data.get('priority', 0),
                        rule_data.get('enabled', True)
                    )
                )
                await conn.commit()
                rule_id = cursor.lastrowid
                logger.info(f"Saved review rule: {rule_id}")
                return rule_id
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error saving review rule: {e}")
            raise

    async def get_review_rules(
        self, project_id: int | None = None, enabled: bool | None = None
    ) -> list[dict]:
        """获取自定义审查规则列表"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                query = "SELECT * FROM review_rules WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND (project_id = %s OR project_id IS NULL)"
                    params.append(project_id)

                if enabled is not None:
                    query += " AND enabled = %s"
                    params.append(enabled)

                query += " ORDER BY priority DESC"

                await cursor.execute(query, params)
                rows = await cursor.fetchall()

                return [dict(row) for row in rows]
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting review rules: {e}")
            return []

    async def save_rule_file_pattern(self, rule_id: int, file_pattern: str) -> int:
        """保存规则文件模式关联"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    "INSERT INTO rule_file_patterns (rule_id, file_pattern) VALUES (%s, %s)",
                    (rule_id, file_pattern)
                )
                await conn.commit()
                pattern_id = cursor.lastrowid
                logger.info(f"Saved rule file pattern: {pattern_id}")
                return pattern_id
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error saving rule file pattern: {e}")
            raise

    async def get_rule_file_patterns(self, rule_id: int) -> list[str]:
        """获取规则的文件模式列表"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    "SELECT file_pattern FROM rule_file_patterns WHERE rule_id = %s",
                    (rule_id,)
                )
                rows = await cursor.fetchall()
                return [row[0] for row in rows]
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting rule file patterns: {e}")
            return []

    async def save_review_strategy(self, strategy_data: dict) -> int:
        """保存审查策略"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO review_strategies (
                        name, description, trigger_conditions, review_depth,
                        focus_areas, strictness, project_id, branch_pattern,
                        developer_level, enabled
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        strategy_data.get('name'),
                        strategy_data.get('description'),
                        strategy_data.get('trigger_conditions'),
                        strategy_data.get('review_depth', 'standard'),
                        strategy_data.get('focus_areas'),
                        strategy_data.get('strictness', 5),
                        strategy_data.get('project_id'),
                        strategy_data.get('branch_pattern'),
                        strategy_data.get('developer_level'),
                        strategy_data.get('enabled', True)
                    )
                )
                await conn.commit()
                strategy_id = cursor.lastrowid
                logger.info(f"Saved review strategy: {strategy_id}")
                return strategy_id
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error saving review strategy: {e}")
            raise

    async def get_review_strategies(
        self, project_id: int | None = None, enabled: bool | None = None
    ) -> list[dict]:
        """获取审查策略列表"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                query = "SELECT * FROM review_strategies WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND (project_id = %s OR project_id IS NULL)"
                    params.append(project_id)

                if enabled is not None:
                    query += " AND enabled = %s"
                    params.append(enabled)

                await cursor.execute(query, params)
                rows = await cursor.fetchall()

                return [dict(row) for row in rows]
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting review strategies: {e}")
            return []

    async def get_all_tags(self, project_id: int, user_id: str) -> list[str]:
        """获取用户在项目中的所有标签"""
        try:
            sessions = await self.get_chat_sessions(project_id=project_id, user_id=user_id, limit=1000)

            all_tags = set()
            for session in sessions:
                tags = session.get("tags", [])
                all_tags.update(tags)

            return sorted(list(all_tags))
        except Exception as e:
            logger.error(f"Error getting all tags: {e}")
            return []

    async def close(self) -> None:
        """关闭数据库连接池"""
        try:
            await self.async_engine.dispose()
            logger.info("异步MySQL连接池已关闭")
        except Exception as e:
            logger.error(f"关闭异步MySQL连接池失败: {e}")
