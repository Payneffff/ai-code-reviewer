"""
对话审查服务
Chat Review Service - Manages chat review sessions and messages (Async Version)
"""

import uuid
from datetime import datetime, timezone

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.utils.log import logger
from src.utils.time_formatter import format_timestamp, get_current_timestamp


class ChatReviewService:
    """对话审查服务 - Manages chat review sessions and messages (Async)"""

    # 初始系统提示词模板
    INITIAL_PROMPT_TEMPLATE = """你是一个专业的代码审查助手，正在协助审查项目 {project_name}。

项目信息：
- 项目名称：{project_name}
- 命名空间：{namespace}
- 默认分支：{default_branch}
- 当前分支：{branch}

你的职责：
1. 帮助开发者理解代码逻辑和架构
2. 识别潜在的代码问题和改进建议
3. 提供最佳实践和设计模式建议
4. 回答关于代码实现的问题

**文件访问能力**：
你可以直接读取项目中的文件。当用户在对话中提及文件名或文件路径时（例如"审查 main.js"、"分析 src/utils/helper.py"），你会自动调用工具获取该文件的内容，然后基于实际代码进行分析和审查。

**提交历史访问能力**：
你可以查询项目的提交历史。当用户问及"最近提交"、"某某作者的提交"、"某时间段的变更"时（例如"审查最近5次提交"、"看看 liupf 昨天的提交"），你会自动调用工具获取提交列表，然后基于提交历史进行审查和分析。

请用专业、友好的语气回复，并在必要时提供代码示例。"""

    # 内存缓存：存储尚未有消息的会话信息
    # 格式: {session_id: {project_id, user_id, branch, title, created_at}}
    _pending_sessions: dict[str, dict] = {}

    def __init__(self):
        """初始化 ChatReviewService"""
        self.db: BaseDatabase = DatabaseFactory.create_database()

    @staticmethod
    async def init_db():
        """
        初始化对话审查数据库表（异步）
        Initialize chat review database tables (async)
        """
        db = DatabaseFactory.create_database()
        await db.init_chat_review_db()

    async def create_session(
        self,
        project_id: int,
        user_id: str,
        branch: str | None = None,
        title: str | None = None
    ) -> str:
        """
        创建新的对话会话
        Create a new chat session

        注意：此方法只在内存中创建会话，不会立即写入数据库。
        当第一条消息发送时，才会真正创建数据库记录。

        Args:
            project_id: 项目 ID
            user_id: 用户 ID
            branch: 分支名称（可选）
            title: 会话标题（可选，如果不提供则自动生成）

        Returns:
            str: 会话 ID
        """
        session_id = str(uuid.uuid4())
        created_at = get_current_timestamp()

        # 如果没有提供标题，生成默认标题
        if not title:
            title = f"对话审查 - {format_timestamp(created_at, 'compact')}"

        # 存储到内存缓存，等待第一条消息时再创建数据库记录
        self._pending_sessions[session_id] = {
            'project_id': project_id,
            'user_id': user_id,
            'branch': branch,
            'title': title,
            'created_at': created_at
        }

        logger.info(f"Created pending chat session: {session_id} for project: {project_id}")
        return session_id

    async def save_message(
        self,
        session_id: str,
        role: str,
        content: str
    ) -> bool:
        """
        保存消息
        Save message to session

        如果会话尚未在数据库中创建（在内存缓存中），则先创建会话记录。

        Args:
            session_id: 会话 ID
            role: 角色 ('user' or 'assistant')
            content: 消息内容

        Returns:
            bool: 保存成功返回 True
        """
        try:
            created_at = int(datetime.now(timezone.utc).timestamp())

            # 检查会话是否在内存缓存中（尚未创建数据库记录）
            if session_id in self._pending_sessions:
                pending = self._pending_sessions[session_id]

                # 先创建会话记录（异步）
                await self.db.insert_chat_session(
                    session_id=session_id,
                    project_id=pending['project_id'],
                    user_id=pending['user_id'],
                    branch=pending['branch'],
                    title=pending['title'],
                    created_at=pending['created_at']
                )

                # 从内存缓存中移除
                del self._pending_sessions[session_id]

                logger.info(f"Created database record for pending session: {session_id}")

            # 插入消息（异步）
            await self.db.insert_chat_message(
                session_id=session_id,
                role=role,
                content=content,
                created_at=created_at
            )

            # 更新会话的消息数量和更新时间（异步）
            await self.db.update_chat_session(session_id, updated_at=created_at)
            return True
        except Exception as e:
            logger.error(f"Failed to save message: {e}")
            return False

    async def get_session_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> list[dict[str, any]]:
        """
        获取会话的所有消息（支持分页）
        Get all messages for a session (with pagination)

        Args:
            session_id: 会话 ID
            limit: 最大消息数量（默认 50）
            offset: 偏移量（默认 0）

        Returns:
            List[Dict]: 消息列表
        """
        try:
            messages = await self.db.get_chat_messages(session_id, limit=limit, offset=offset)
            return messages
        except Exception as e:
            logger.error(f"Failed to get session messages: {e}")
            return []

    async def get_user_sessions(
        self,
        project_id: int | None = None,
        user_id: str | None = None,
        limit: int = 50
    ) -> list[dict[str, any]]:
        """
        获取用户的会话列表
        Get user's chat sessions

        Args:
            project_id: 项目 ID（可选，用于过滤）
            user_id: 用户 ID（可选）
            limit: 最大会话数量（默认 50）

        Returns:
            List[Dict]: 会话列表
        """
        try:
            sessions = await self.db.get_chat_sessions(
                project_id=project_id,
                user_id=user_id,
                limit=limit
            )
            return sessions
        except Exception as e:
            logger.error(f"Failed to get user sessions: {e}")
            return []

    async def get_session(self, session_id: str) -> dict[str, any] | None:
        """
        获取会话信息
        Get session info

        先从数据库查询，如果不存在再从内存缓存中查询。

        Args:
            session_id: 会话 ID

        Returns:
            Optional[Dict]: 会话信息，不存在返回 None
        """
        try:
            # 先从数据库查询（异步）
            session = await self.db.get_chat_session(session_id)
            if session:
                return session

            # 如果数据库中没有，从内存缓存中查询
            if session_id in self._pending_sessions:
                pending = self._pending_sessions[session_id]
                return {
                    'session_id': session_id,
                    'project_id': pending['project_id'],
                    'user_id': pending['user_id'],
                    'branch': pending['branch'],
                    'title': pending['title'],
                    'created_at': pending['created_at'],
                    'updated_at': pending['created_at'],
                    'message_count': 0
                }

            return None
        except Exception as e:
            logger.error(f"Failed to get session: {e}")
            return None

    async def build_context(
        self,
        session_id: str,
        project_id: int,
        max_messages: int = 10
    ) -> list[dict[str, str]]:
        """
        构建对话上下文（包含系统提示词和历史消息）
        Build conversation context with system prompt and history

        Args:
            session_id: 会话 ID
            project_id: 项目 ID
            max_messages: 最大历史消息数量（默认 10）

        Returns:
            List[Dict]: 上下文消息列表
        """
        context = []

        # 添加系统提示词
        try:
            project = await self.db.get_project(project_id)
            if project:
                # 获取会话信息（包含分支）（异步）
                session = await self.db.get_chat_session(session_id)
                branch = session.get('branch', 'main') if session else 'main'

                system_prompt = self.INITIAL_PROMPT_TEMPLATE.format(
                    project_name=project.name or "未知项目",
                    namespace=project.namespace or "",
                    default_branch=project.default_branch or "main",
                    branch=branch
                )
                context.append({"role": "system", "content": system_prompt})
        except Exception as e:
            logger.error(f"Failed to build system prompt: {e}")
            context.append({"role": "system", "content": "你是一个专业的代码审查助手。"})

        # 添加历史消息
        try:
            messages = await self.get_session_messages(session_id, limit=max_messages)
            for msg in messages:
                context.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        except Exception as e:
            logger.error(f"Failed to load history messages: {e}")

        return context

    async def delete_session(self, session_id: str) -> bool:
        """
        删除会话及其所有消息
        Delete session and all its messages

        Args:
            session_id: 会话 ID

        Returns:
            bool: 删除成功返回 True
        """
        try:
            await self.db.delete_chat_session(session_id)
            logger.info(f"Deleted chat session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete session: {e}")
            return False

    async def get_latest_session(
        self,
        project_id: int,
        user_id: str
    ) -> dict[str, any] | None:
        """
        获取用户的最新会话
        Get latest chat session for user

        Args:
            project_id: 项目 ID
            user_id: 用户 ID

        Returns:
            Optional[Dict]: 最新会话信息，不存在返回 None
        """
        try:
            session = await self.db.get_latest_session(project_id, user_id)
            return session
        except Exception as e:
            logger.error(f"Failed to get latest session: {e}")
            return None

    async def search_messages(
        self,
        session_id: str,
        keyword: str,
        limit: int = 20
    ) -> list[dict[str, any]]:
        """
        搜索会话中的消息
        Search messages in session by keyword

        Args:
            session_id: 会话 ID
            keyword: 搜索关键词
            limit: 最大数量

        Returns:
            List[Dict]: 匹配的消息列表
        """
        try:
            messages = await self.db.search_chat_messages(session_id, keyword, limit)
            return messages
        except Exception as e:
            logger.error(f"Failed to search messages: {e}")
            return []

    async def update_message(
        self,
        message_id: int,
        content: str
    ) -> bool:
        """
        更新对话消息（编辑功能）
        Update chat message

        Args:
            message_id: 消息 ID
            content: 新内容

        Returns:
            bool: 是否更新成功
        """
        try:
            success = await self.db.update_chat_message(message_id, content)
            if success:
                logger.info(f"Updated chat message: {message_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to update message: {e}")
            return False

    async def delete_message(
        self,
        message_id: int
    ) -> bool:
        """
        删除对话消息
        Delete chat message

        Args:
            message_id: 消息 ID

        Returns:
            bool: 是否删除成功
        """
        try:
            success = await self.db.delete_chat_message(message_id)
            if success:
                logger.info(f"Deleted chat message: {message_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to delete message: {e}")
            return False

    async def update_session_tags(
        self,
        session_id: str,
        tags: list[str]
    ) -> bool:
        """
        更新会话标签
        Update session tags

        Args:
            session_id: 会话 ID
            tags: 标签列表

        Returns:
            bool: 是否更新成功
        """
        try:
            import json
            tags_json = json.dumps(tags)
            success = await self.db.update_chat_session(
                session_id=session_id,
                tags=tags_json
            )
            if success:
                logger.info(f"Updated tags for session: {session_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to update session tags: {e}")
            return False

    async def get_all_tags(
        self,
        project_id: int,
        user_id: str
    ) -> list[str]:
        """
        获取用户在项目中的所有标签
        Get all tags for user in project

        Args:
            project_id: 项目 ID
            user_id: 用户 ID

        Returns:
            List[str]: 去重后的标签列表
        """
        try:
            sessions = await self.db.get_chat_sessions(
                project_id=project_id,
                user_id=user_id,
                limit=1000
            )

            all_tags = set()
            for session in sessions:
                tags = session.get('tags', [])
                if isinstance(tags, str):
                    import json
                    try:
                        tags = json.loads(tags)
                    except (json.JSONDecodeError, TypeError):
                        tags = []
                all_tags.update(tags)

            return sorted(all_tags)
        except Exception as e:
            logger.error(f"Failed to get all tags: {e}")
            return []
