"""
Database abstract base class
数据库抽象基类，定义所有数据库实现的统一接口
"""

from abc import ABC, abstractmethod

import pandas as pd

from src.entity.issue_entity import FalsePositiveRuleEntity, IssueEntity
from src.entity.project_entity import ProjectEntity
from src.entity.report_entity import ReportEntity
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.entity.user_entity import ProjectMemberEntity, UserEntity


class BaseDatabase(ABC):
    """数据库抽象基类"""

    @abstractmethod
    async def init_db(self) -> None:
        """
        初始化数据库表结构
        Initialize database tables
        """
        pass

    @abstractmethod
    async def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """
        插入 MR 审查记录
        Insert merge request review log

        Args:
            entity: MergeRequestReviewEntity 实例
        """
        pass

    @abstractmethod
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
    async def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """
        插入 Push 审查记录
        Insert push review log

        Args:
            entity: PushReviewEntity 实例
        """
        pass

    @abstractmethod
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
    async def test_connection(self) -> bool:
        """
        测试数据库连接
        Test database connection

        Returns:
            bool: 连接成功返回 True，否则返回 False
        """
        pass

    # ==================== 项目相关方法 ====================

    @abstractmethod
    async def insert_project(self, project: ProjectEntity) -> int:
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
    async def get_project(self, project_id: int) -> ProjectEntity | None:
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
    async def get_project_by_name(self, name: str) -> ProjectEntity | None:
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
    async def list_projects(
        self, limit: int = 50, offset: int = 0, search: str | None = None
    ) -> tuple[pd.DataFrame, int]:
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
    async def update_project(self, project: ProjectEntity) -> bool:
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
    async def get_project_stats(self, project_id: int) -> dict:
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
    async def batch_get_project_stats(self, project_ids: list[int]) -> dict[int, dict]:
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
        branch: str | None = None,
        title: str | None = None,
        created_at: int | None = None,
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
    def get_chat_session(self, session_id: str) -> dict | None:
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
        self, project_id: int | None = None, user_id: str | None = None, limit: int = 50
    ) -> list[dict]:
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
    async def update_chat_session(
        self, session_id: str, title: str | None = None, updated_at: int | None = None, tags: str | None = None
    ) -> None:
        """
        更新对话会话
        Update chat session

        Args:
            session_id: 会话 ID
            title: 新标题
            updated_at: 更新时间戳
            tags: 标签 JSON 字符串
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
    def insert_chat_message(self, session_id: str, role: str, content: str, created_at: int | None = None) -> None:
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
    def get_chat_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> list[dict]:
        """
        获取会话的消息列表（支持分页）
        Get chat messages for a session (with pagination)

        Args:
            session_id: 会话 ID
            limit: 最大消息数量
            offset: 偏移量

        Returns:
            List[Dict]: 消息列表
        """
        pass

    @abstractmethod
    def get_latest_session(self, project_id: int, user_id: str) -> dict | None:
        """
        获取用户的最新会话
        Get latest chat session for user

        Args:
            project_id: 项目 ID
            user_id: 用户 ID

        Returns:
            Optional[Dict]: 最新会话信息，不存在返回 None
        """
        pass

    @abstractmethod
    def search_chat_messages(self, session_id: str, keyword: str, limit: int = 20) -> list[dict]:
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
        pass

    @abstractmethod
    def get_message_by_id(self, message_id: int) -> dict | None:
        """
        根据 ID 获取消息
        Get chat message by ID

        Args:
            message_id: 消息 ID

        Returns:
            Optional[Dict]: 消息信息，不存在返回 None
        """
        pass

    @abstractmethod
    def update_chat_message(self, message_id: int, content: str) -> bool:
        """
        更新对话消息（编辑功能）
        Update chat message

        Args:
            message_id: 消息 ID
            content: 新内容

        Returns:
            bool: 是否更新成功
        """
        pass

    @abstractmethod
    def delete_chat_message(self, message_id: int) -> bool:
        """
        删除对话消息（软删除）
        Delete chat message (soft delete)

        Args:
            message_id: 消息 ID

        Returns:
            bool: 是否删除成功
        """
        pass

    # ==================== 文件审查记录相关方法 ====================

    @abstractmethod
    async def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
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
        """
        获取文件审查记录列表（支持分页）
        Get file review logs with pagination

        Args:
            project_id: 项目 ID（可选）
            user_id: 用户 ID（可选）
            branch: 分支名称（可选）
            status: 状态过滤 ('pending', 'processed')
            project_names: 项目名称列表（可选）
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (审查记录列表, 总数)
        """
        pass

    @abstractmethod
    async def update_review_log_status(
        self, review_type: str, log_id: int, status: str, processed_by: str, process_note: str | None = None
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
    def get_user_by_username(self, username: str) -> dict | None:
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
    def get_user_by_id(self, user_id: int) -> dict | None:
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
        self, limit: int = 50, offset: int = 0, include_inactive: bool = False
    ) -> tuple[pd.DataFrame, int]:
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
    def get_user_projects(self, user_id: int) -> list[dict]:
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
    def get_project_members(self, project_id: int) -> list[dict]:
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
    def check_project_membership(self, user_id: int, project_id: int) -> bool:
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
    def update_project_member_access(self, project_id: int, user_id: int, access_level: int) -> bool:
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
    def get_accessible_project_ids(self, user_id: int, role: str) -> list[int]:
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

    # ===== 新增: 问题分类系统 - 问题管理抽象方法 =====

    @abstractmethod
    def insert_review_issues(self, issues: list[IssueEntity]) -> None:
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
        pass

    @abstractmethod
    def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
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
    def get_false_positive_rules(self, project_id: int | None = None, rule_id: str | None = None) -> pd.DataFrame:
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
    def get_report_record(self, report_id: int) -> dict | None:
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
        pass

    @abstractmethod
    async def get_latest_report(self, report_type: str) -> dict | None:
        """
        获取指定类型的最新报告
        Get latest report by type

        Args:
            report_type: 报告类型

        Returns:
            Optional[Dict]: 最新报告记录，不存在返回 None
        """
        pass

    # ==================== 智能策略系统: 自定义审查规则相关方法 ====================

    @abstractmethod
    def save_review_rule(self, rule_data: dict) -> int:
        """
        保存自定义审查规则
        Save custom review rule

        Args:
            rule_data: 规则数据字典
                - name: 规则名称
                - project_id: 项目ID（NULL表示全局规则）
                - rule_type: 规则类型 (security/quality/performance/custom)
                - keywords: 触发关键词（JSON字符串）
                - prompt_template: 自定义提示词模板
                - priority: 优先级（数字越大优先级越高）
                - enabled: 是否启用

        Returns:
            int: 新规则的 ID
        """
        pass

    @abstractmethod
    async def get_review_rules(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """
        获取自定义审查规则列表
        Get custom review rules

        Args:
            project_id: 项目ID过滤（NULL表示获取所有规则包括全局规则）
            enabled: 是否启用过滤

        Returns:
            List[Dict]: 规则列表
        """
        pass

    @abstractmethod
    def save_rule_file_pattern(self, rule_id: int, file_pattern: str) -> int:
        """
        保存规则文件模式关联
        Save rule file pattern association

        Args:
            rule_id: 规则ID
            file_pattern: 文件匹配模式（如 *.py, src/**/*.vue）

        Returns:
            int: 新记录的 ID
        """
        pass

    @abstractmethod
    async def get_rule_file_patterns(self, rule_id: int) -> list[str]:
        """
        获取规则的文件模式列表
        Get rule file patterns

        Args:
            rule_id: 规则ID

        Returns:
            List[str]: 文件模式列表
        """
        pass

    @abstractmethod
    def save_review_strategy(self, strategy_data: dict) -> int:
        """
        保存审查策略
        Save review strategy

        Args:
            strategy_data: 策略数据字典
                - name: 策略名称
                - description: 策略描述
                - trigger_conditions: 触发条件（JSON字符串）
                - review_depth: 审查深度 (quick/standard/thorough)
                - focus_areas: 重点关注领域（JSON字符串）
                - strictness: 严格程度（1-10）
                - project_id: 项目ID（NULL表示全局）
                - branch_pattern: 分支匹配模式
                - developer_level: 开发者级别
                - enabled: 是否启用

        Returns:
            int: 新策略的 ID
        """
        pass

    @abstractmethod
    def get_review_strategies(self, project_id: int | None = None, enabled: bool | None = None) -> list[dict]:
        """
        获取审查策略列表
        Get review strategies

        Args:
            project_id: 项目ID过滤
            enabled: 是否启用过滤

        Returns:
            List[Dict]: 策略列表
        """
        pass
