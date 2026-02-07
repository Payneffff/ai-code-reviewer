"""
Database abstract base class
数据库抽象基类，定义所有数据库实现的统一接口
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Tuple, Dict
import pandas as pd
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.entity.project_entity import ProjectEntity
from src.entity.user_entity import UserEntity, ProjectMemberEntity
from src.entity.issue_entity import IssueEntity, FalsePositiveRuleEntity
from src.entity.report_entity import ReportEntity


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

    @abstractmethod
    def batch_get_project_stats(self, project_ids: List[int]) -> Dict[int, dict]:
        """
        批量获取项目统计信息（优化 N+1 查询）
        Batch get project statistics

        Args:
            project_ids: 项目 ID 列表

        Returns:
            Dict[int, dict]: 项目 ID 到统计信息的映射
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

    # ==================== 用户管理相关方法 ====================

    @abstractmethod
    def create_user(self, user: UserEntity) -> int:
        """
        创建用户
        Create a new user

        Args:
            user: UserEntity 实例

        Returns:
            int: 新用户的 ID
        """
        pass

    @abstractmethod
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """
        根据用户名获取用户
        Get user by username

        Args:
            username: 用户名

        Returns:
            Optional[Dict]: 用户信息，不存在返回 None
        """
        pass

    @abstractmethod
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """
        根据 ID 获取用户
        Get user by ID

        Args:
            user_id: 用户 ID

        Returns:
            Optional[Dict]: 用户信息，不存在返回 None
        """
        pass

    @abstractmethod
    def get_all_users(
        self,
        limit: int = 50,
        offset: int = 0,
        include_inactive: bool = False
    ) -> Tuple[pd.DataFrame, int]:
        """
        获取所有用户列表（支持分页）
        Get all users with pagination

        Args:
            limit: 每页数量
            offset: 偏移量
            include_inactive: 是否包含禁用的用户

        Returns:
            Tuple[pd.DataFrame, int]: (用户列表, 总数)
        """
        pass

    @abstractmethod
    def update_user_password(self, user_id: int, password_hash: str) -> bool:
        """
        更新用户密码
        Update user password

        Args:
            user_id: 用户 ID
            password_hash: 新密码的哈希值

        Returns:
            bool: 是否更新成功
        """
        pass

    @abstractmethod
    def update_user_login_time(self, user_id: int) -> bool:
        """
        更新用户最后登录时间
        Update user last login time

        Args:
            user_id: 用户 ID

        Returns:
            bool: 是否更新成功
        """
        pass

    @abstractmethod
    def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """
        切换用户启用状态
        Toggle user active status

        Args:
            user_id: 用户 ID
            is_active: 是否启用

        Returns:
            bool: 是否更新成功
        """
        pass

    # ==================== 项目成员相关方法 ====================

    @abstractmethod
    def add_project_member(self, member: ProjectMemberEntity) -> bool:
        """
        添加项目成员
        Add project member

        Args:
            member: ProjectMemberEntity 实例

        Returns:
            bool: 是否添加成功
        """
        pass

    @abstractmethod
    def get_user_projects(self, user_id: int) -> List[Dict]:
        """
        获取用户关联的项目列表
        Get projects associated with user

        Args:
            user_id: 用户 ID

        Returns:
            List[Dict]: 项目列表
        """
        pass

    @abstractmethod
    def get_project_members(self, project_id: int) -> List[Dict]:
        """
        获取项目的成员列表
        Get project members

        Args:
            project_id: 项目 ID

        Returns:
            List[Dict]: 成员列表
        """
        pass

    @abstractmethod
    def check_project_membership(
        self,
        user_id: int,
        project_id: int
    ) -> bool:
        """
        检查用户是否是项目成员
        Check if user is a member of project

        Args:
            user_id: 用户 ID
            project_id: 项目 ID

        Returns:
            bool: 是否是成员
        """
        pass

    @abstractmethod
    def update_project_member_access(
        self,
        project_id: int,
        user_id: int,
        access_level: int
    ) -> bool:
        """
        更新项目成员权限级别
        Update project member access level

        Args:
            project_id: 项目 ID
            user_id: 用户 ID
            access_level: 权限级别 (10/30/40/50)

        Returns:
            bool: 是否更新成功
        """
        pass

    @abstractmethod
    def get_accessible_project_ids(self, user_id: int, role: str) -> List[int]:
        """
        获取用户可访问的项目 ID 列表
        Get accessible project IDs for user

        Args:
            user_id: 用户 ID
            role: 用户角色 ('admin' or 'user')

        Returns:
            List[int]: 可访问的项目 ID 列表
        """
        pass

    # ===== 新增: Phase 1 - 问题管理抽象方法 =====

    @abstractmethod
    def insert_review_issues(self, issues: List[IssueEntity]) -> None:
        """
        批量插入审查问题
        Insert review issues

        Args:
            issues: IssueEntity 列表
        """
        pass

    @abstractmethod
    def get_review_issues(
        self,
        review_log_id: Optional[int] = None,
        issue_type: Optional[str] = None,
        severity: Optional[str] = None,
        is_false_positive: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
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
        pass

    @abstractmethod
    def mark_false_positive(
        self,
        issue_id: int,
        is_false_positive: bool
    ) -> None:
        """
        标记误报

        Args:
            issue_id: 问题ID
            is_false_positive: 是否误报
        """
        pass

    @abstractmethod
    def insert_false_positive_rule(self, rule: FalsePositiveRuleEntity) -> int:
        """
        插入误报规则

        Args:
            rule: FalsePositiveRuleEntity 实例

        Returns:
            插入的规则ID
        """
        pass

    @abstractmethod
    def get_false_positive_rules(
        self,
        project_id: Optional[int] = None,
        rule_id: Optional[str] = None
    ) -> pd.DataFrame:
        """
        查询误报规则

        Args:
            project_id: 项目ID过滤
            rule_id: 规则ID过滤

        Returns:
            规则列表
        """
        pass

    # ==================== 报告记录相关方法 ====================

    @abstractmethod
    def insert_report_record(self, entity: ReportEntity) -> int:
        """
        插入报告记录
        Insert report record

        Args:
            entity: ReportEntity 实例

        Returns:
            int: 新报告记录的 ID
        """
        pass

    @abstractmethod
    def get_report_record(self, report_id: int) -> Optional[Dict]:
        """
        根据 ID 获取报告记录
        Get report record by ID

        Args:
            report_id: 报告 ID

        Returns:
            Optional[Dict]: 报告记录，不存在返回 None
        """
        pass

    @abstractmethod
    def get_report_records(
        self,
        report_type: Optional[str] = None,
        start_time_gte: Optional[int] = None,
        start_time_lte: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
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
        pass

    @abstractmethod
    def get_latest_report(self, report_type: str) -> Optional[Dict]:
        """
        获取指定类型的最新报告
        Get latest report by type

        Args:
            report_type: 报告类型

        Returns:
            Optional[Dict]: 最新报告记录，不存在返回 None
        """
        pass
