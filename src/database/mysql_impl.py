"""
异步MySQL数据库实现 - 使用aiomysql驱动
Async MySQL database implementation using aiomysql driver
提供高性能的异步数据库操作和优化的连接池管理
"""

import json
import time

import aiomysql
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.database.base import BaseDatabase
from src.utils.log import logger


class AsyncMySQLDatabase(BaseDatabase):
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
            await self._init_chat_review_db(cursor)

            await conn.commit()
            await cursor.close()
            await conn.close()
            logger.info(f"异步MySQL数据库初始化成功: {self.host}:{self.port}/{self.database}")
        except Exception as e:
            logger.error(f"异步MySQL数据库初始化失败: {e}")
            raise

    async def _init_chat_review_db(self, cursor) -> None:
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

    async def close(self) -> None:
        """关闭数据库连接池"""
        try:
            await self.async_engine.dispose()
            logger.info("异步MySQL连接池已关闭")
        except Exception as e:
            logger.error(f"关闭异步MySQL连接池失败: {e}")
