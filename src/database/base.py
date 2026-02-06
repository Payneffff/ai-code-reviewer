"""
Database abstract base class
数据库抽象基类，定义所有数据库实现的统一接口
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Tuple, Dict
import pandas as pd
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.entity.project_entity import ProjectEntity


class BaseDatabase(ABC):
    """数据库抽象基类"""

    @abstractmethod
    def init_db(self) -> None:
        """
        初始化数据库表结构
        Initialize database tables
        """
        pass

    @abstractmethod
    def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """
        插入 MR 审查记录
        Insert merge request review log

        Args:
            entity: MergeRequestReviewEntity 实例
        """
        pass

    @abstractmethod
    def get_mr_review_logs(
        self,
        authors: Optional[List[str]] = None,
        project_names: Optional[List[str]] = None,
        status: Optional[str] = None,
        updated_at_gte: Optional[int] = None,
        updated_at_lte: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
        """
        查询 MR 审查记录（支持分页）
        Query merge request review logs with pagination

        Args:
            authors: 作者列表过滤
            project_names: 项目名称列表过滤
            status: 状态过滤 ('pending', 'processed')
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (查询结果, 总数)
        """
        pass

    @abstractmethod
    def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """
        插入 Push 审查记录
        Insert push review log

        Args:
            entity: PushReviewEntity 实例
        """
        pass

    @abstractmethod
    def get_push_review_logs(
        self,
        authors: Optional[List[str]] = None,
        project_names: Optional[List[str]] = None,
        status: Optional[str] = None,
        updated_at_gte: Optional[int] = None,
        updated_at_lte: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
        """
        查询 Push 审查记录（支持分页）
        Query push review logs with pagination

        Args:
            authors: 作者列表过滤
            project_names: 项目名称列表过滤
            status: 状态过滤 ('pending', 'processed')
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (查询结果, 总数)
        """
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """
        测试数据库连接
        Test database connection

        Returns:
            bool: 连接成功返回 True，否则返回 False
        """
        pass

    # ==================== 项目相关方法 ====================

    @abstractmethod
    def insert_project(self, project: ProjectEntity) -> int:
        """
        插入或更新项目信息
        Insert or update project

        Args:
            project: ProjectEntity 实例

        Returns:
            int: 项目 ID
        """
        pass

    @abstractmethod
    def get_project(self, project_id: int) -> Optional[ProjectEntity]:
        """
        根据 ID 获取项目
        Get project by ID

        Args:
            project_id: 项目 ID

        Returns:
            ProjectEntity: 项目实体，不存在返回 None
        """
        pass

    @abstractmethod
    def get_project_by_name(self, name: str) -> Optional[ProjectEntity]:
        """
        根据名称获取项目
        Get project by name

        Args:
            name: 项目名称

        Returns:
            ProjectEntity: 项目实体，不存在返回 None
        """
        pass

    @abstractmethod
    def list_projects(
        self,
        limit: int = 50,
        offset: int = 0,
        search: Optional[str] = None
    ) -> Tuple[pd.DataFrame, int]:
        """
        获取项目列表
        List projects with pagination

        Args:
            limit: 每页数量
            offset: 偏移量
            search: 搜索关键词（项目名称）

        Returns:
            Tuple[pd.DataFrame, int]: (项目列表 DataFrame, 总数)
        """
        pass

    @abstractmethod
    def update_project(self, project: ProjectEntity) -> bool:
        """
        更新项目信息
        Update project

        Args:
            project: ProjectEntity 实例

        Returns:
            bool: 更新成功返回 True，否则返回 False
        """
        pass

    @abstractmethod
    def get_project_stats(self, project_id: int) -> dict:
        """
        获取项目统计信息
        Get project statistics

        Args:
            project_id: 项目 ID

        Returns:
            dict: 统计信息
        """
        pass

    # ==================== 对话审查相关方法 ====================

    @abstractmethod
    def init_chat_review_db(self) -> None:
        """
        初始化对话审查数据库表
        Initialize chat review database tables
        """
        pass

    @abstractmethod
    def insert_chat_session(
        self,
        session_id: str,
        project_id: int,
        user_id: str,
        branch: Optional[str] = None,
        title: Optional[str] = None,
        created_at: Optional[int] = None
    ) -> None:
        """
        插入对话会话
        Insert chat session

        Args:
            session_id: 会话 ID
            project_id: 项目 ID
            user_id: 用户 ID
            branch: 分支名称
            title: 会话标题
            created_at: 创建时间戳
        """
        pass

    @abstractmethod
    def get_chat_session(self, session_id: str) -> Optional[Dict]:
        """
        获取对话会话
        Get chat session by ID

        Args:
            session_id: 会话 ID

        Returns:
            Optional[Dict]: 会话信息，不存在返回 None
        """
        pass

    @abstractmethod
    def get_chat_sessions(
        self,
        project_id: Optional[int] = None,
        user_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """
        获取对话会话列表
        Get chat sessions with filters

        Args:
            project_id: 项目 ID（可选）
            user_id: 用户 ID（可选）
            limit: 最大数量

        Returns:
            List[Dict]: 会话列表
        """
        pass

    @abstractmethod
    def update_chat_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        updated_at: Optional[int] = None
    ) -> None:
        """
        更新对话会话
        Update chat session

        Args:
            session_id: 会话 ID
            title: 新标题
            updated_at: 更新时间戳
        """
        pass

    @abstractmethod
    def delete_chat_session(self, session_id: str) -> None:
        """
        删除对话会话及其所有消息
        Delete chat session and all messages

        Args:
            session_id: 会话 ID
        """
        pass

    @abstractmethod
    def insert_chat_message(
        self,
        session_id: str,
        role: str,
        content: str,
        created_at: Optional[int] = None
    ) -> None:
        """
        插入对话消息
        Insert chat message

        Args:
            session_id: 会话 ID
            role: 角色 ('user' or 'assistant')
            content: 消息内容
            created_at: 创建时间戳
        """
        pass

    @abstractmethod
    def get_chat_messages(
        self,
        session_id: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        获取会话的消息列表
        Get chat messages for a session

        Args:
            session_id: 会话 ID
            limit: 最大消息数量

        Returns:
            List[Dict]: 消息列表
        """
        pass

    # ==================== 文件审查记录相关方法 ====================

    @abstractmethod
    def get_review_log_detail(
        self,
        review_type: str,
        log_id: int
    ) -> Optional[Dict]:
        """
        获取审查记录详情
        Get review log detail by ID and type

        Args:
            review_type: 审查类型 ('mr', 'push', 'file')
            log_id: 记录 ID

        Returns:
            Optional[Dict]: 详情数据，不存在返回 None
        """
        pass

    @abstractmethod
    def insert_file_review_log(
        self,
        project_id: int,
        project_name: str,
        user_id: str,
        branch: str,
        file_paths: List[str],
        review_result: str,
        score: float,
        additions: int = 0,
        deletions: int = 0,
        created_at: Optional[int] = None
    ) -> int:
        """
        插入文件审查记录
        Insert file review log

        Args:
            project_id: 项目 ID
            project_name: 项目名称
            user_id: 用户 ID
            branch: 分支名称
            file_paths: 文件路径列表
            review_result: 审查结果（Markdown 格式）
            score: 评分
            additions: 新增行数
            deletions: 删除行数
            created_at: 创建时间戳

        Returns:
            int: 记录 ID
        """
        pass

    @abstractmethod
    def get_file_review_logs(
        self,
        project_id: Optional[int] = None,
        user_id: Optional[str] = None,
        branch: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
        """
        获取文件审查记录列表（支持分页）
        Get file review logs with pagination

        Args:
            project_id: 项目 ID（可选）
            user_id: 用户 ID（可选）
            branch: 分支名称（可选）
            status: 状态过滤 ('pending', 'processed')
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (审查记录列表, 总数)
        """
        pass

    @abstractmethod
    def update_review_log_status(
        self,
        review_type: str,
        log_id: int,
        status: str,
        processed_by: str,
        process_note: Optional[str] = None
    ) -> bool:
        """
        更新审查日志的处理状态
        Update review log processing status

        Args:
            review_type: 审查类型 ('mr', 'push', 'file')
            log_id: 记录 ID
            status: 状态 ('pending', 'processed')
            processed_by: 处理人
            process_note: 处理备注

        Returns:
            bool: 是否更新成功
        """
        pass
