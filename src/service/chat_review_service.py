"""
对话审查服务
Chat Review Service - Manages chat review sessions and messages
"""

import json
import uuid
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timezone

from src.database.factory import DatabaseFactory
from src.database.base import BaseDatabase
from src.utils.log import logger
from src.utils.time_formatter import get_current_timestamp, format_timestamp


class ChatReviewService:
    """对话审查服务 - Manages chat review sessions and messages"""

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

请用专业、友好的语气回复，并在必要时提供代码示例。"""

    def __init__(self):
        """初始化 ChatReviewService"""
        self.db: BaseDatabase = DatabaseFactory.create_database()

    @staticmethod
    def init_db():
        """
        初始化对话审查数据库表
        Initialize chat review database tables
        """
        db = DatabaseFactory.create_database()
        db.init_chat_review_db()

    def create_session(
        self,
        project_id: int,
        user_id: str,
        branch: Optional[str] = None,
        title: Optional[str] = None
    ) -> str:
        """
        创建新的对话会话
        Create a new chat session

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

        self.db.insert_chat_session(
            session_id=session_id,
            project_id=project_id,
            user_id=user_id,
            branch=branch,
            title=title,
            created_at=created_at
        )

        logger.info(f"Created chat session: {session_id} for project: {project_id}")
        return session_id

    def save_message(
        self,
        session_id: str,
        role: str,
        content: str
    ) -> bool:
        """
        保存消息
        Save message to session

        Args:
            session_id: 会话 ID
            role: 角色 ('user' or 'assistant')
            content: 消息内容

        Returns:
            bool: 保存成功返回 True
        """
        try:
            created_at = int(datetime.now(timezone.utc).timestamp())
            self.db.insert_chat_message(
                session_id=session_id,
                role=role,
                content=content,
                created_at=created_at
            )

            # 更新会话的消息数量和更新时间
            self.db.update_chat_session(session_id, updated_at=created_at)
            return True
        except Exception as e:
            logger.error(f"Failed to save message: {e}")
            return False

    def get_session_messages(self, session_id: str, limit: int = 50) -> List[Dict[str, any]]:
        """
        获取会话的所有消息
        Get all messages for a session

        Args:
            session_id: 会话 ID
            limit: 最大消息数量（默认 50）

        Returns:
            List[Dict]: 消息列表
        """
        try:
            messages = self.db.get_chat_messages(session_id, limit=limit)
            return messages
        except Exception as e:
            logger.error(f"Failed to get session messages: {e}")
            return []

    def get_user_sessions(
        self,
        project_id: Optional[int] = None,
        user_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, any]]:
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
            sessions = self.db.get_chat_sessions(
                project_id=project_id,
                user_id=user_id,
                limit=limit
            )
            return sessions
        except Exception as e:
            logger.error(f"Failed to get user sessions: {e}")
            return []

    def get_session(self, session_id: str) -> Optional[Dict[str, any]]:
        """
        获取会话信息
        Get session info

        Args:
            session_id: 会话 ID

        Returns:
            Optional[Dict]: 会话信息，不存在返回 None
        """
        try:
            return self.db.get_chat_session(session_id)
        except Exception as e:
            logger.error(f"Failed to get session: {e}")
            return None

    def build_context(
        self,
        session_id: str,
        project_id: int,
        max_messages: int = 10
    ) -> List[Dict[str, str]]:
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
            project = self.db.get_project(project_id)
            if project:
                # 获取会话信息（包含分支）
                session = self.db.get_chat_session(session_id)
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
            messages = self.get_session_messages(session_id, limit=max_messages)
            for msg in messages:
                context.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        except Exception as e:
            logger.error(f"Failed to load history messages: {e}")

        return context

    def delete_session(self, session_id: str) -> bool:
        """
        删除会话及其所有消息
        Delete session and all its messages

        Args:
            session_id: 会话 ID

        Returns:
            bool: 删除成功返回 True
        """
        try:
            self.db.delete_chat_session(session_id)
            logger.info(f"Deleted chat session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete session: {e}")
            return False
