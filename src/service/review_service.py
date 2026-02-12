from datetime import datetime, timezone

import pandas as pd

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity


class ReviewService:
    """审查服务 - Review service with database abstraction layer (Async)"""

    def __init__(self):
        """
        初始化 ReviewService
        Initialize ReviewService with database instance
        """
        self.db: BaseDatabase = DatabaseFactory.create_database()

    @staticmethod
    async def init_db():
        """
        初始化数据库（异步）
        Initialize database tables (async)
        """
        db = DatabaseFactory.create_database()
        await db.init_db()

    async def insert_mr_review_log(self, entity: MergeRequestReviewEntity):
        """
        插入合并请求审核日志
        Insert merge request review log

        Args:
            entity: MergeRequestReviewEntity 实例
        """
        await self.db.insert_mr_review_log(entity)

    async def get_mr_review_logs(self, authors=None, project_names=None, status=None,
                           updated_at_gte=None, updated_at_lte=None,
                           limit=50, offset=0) -> tuple[pd.DataFrame, int]:
        """
        获取符合条件的合并请求审核日志（支持分页）
        Get merge request review logs with filters

        Args:
            authors: 作者列表
            project_names: 项目名称列表
            status: 状态 ('pending', 'processed')
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (审查日志, 总数)
        """
        return await self.db.get_mr_review_logs(
            authors=authors,
            project_names=project_names,
            status=status,
            updated_at_gte=updated_at_gte,
            updated_at_lte=updated_at_lte,
            limit=limit,
            offset=offset
        )

    async def insert_push_review_log(self, entity: PushReviewEntity):
        """
        插入推送审核日志
        Insert push review log

        Args:
            entity: PushReviewEntity 实例
        """
        await self.db.insert_push_review_log(entity)

    async def get_push_review_logs(self, authors=None, project_names=None, status=None,
                             updated_at_gte=None, updated_at_lte=None,
                             limit=50, offset=0) -> tuple[pd.DataFrame, int]:
        """
        获取符合条件的推送审核日志（支持分页）
        Get push review logs with filters

        Args:
            authors: 作者列表
            project_names: 项目名称列表
            status: 状态 ('pending', 'processed')
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (审查日志, 总数)
        """
        return await self.db.get_push_review_logs(
            authors=authors,
            project_names=project_names,
            status=status,
            updated_at_gte=updated_at_gte,
            updated_at_lte=updated_at_lte,
            limit=limit,
            offset=offset
        )

    # ==================== 文件审查记录管理方法 ====================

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
        deletions: int = 0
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

        Returns:
            int: 记录 ID
        """
        created_at = int(datetime.now(timezone.utc).timestamp())
        return await self.db.insert_file_review_log(
            project_id=project_id,
            project_name=project_name,
            user_id=user_id,
            branch=branch,
            file_paths=file_paths,
            review_result=review_result,
            score=score,
            additions=additions,
            deletions=deletions,
            created_at=created_at
        )

    async def get_file_review_logs(
        self,
        project_id: int | None = None,
        user_id: str | None = None,
        branch: str | None = None,
        status: str | None = None,
        project_names: list[str] | None = None,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[pd.DataFrame, int]:
        """
        获取文件审查记录（支持分页）
        Get file review logs with filters

        Args:
            project_id: 项目 ID（可选）
            user_id: 用户 ID（可选）
            branch: 分支名称（可选）
            status: 状态 ('pending', 'processed')
            project_names: 项目名称列表（可选）
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (审查记录列表, 总数)
        """
        return await self.db.get_file_review_logs(
            project_id=project_id,
            user_id=user_id,
            branch=branch,
            status=status,
            project_names=project_names,
            limit=limit,
            offset=offset
        )

    async def get_review_log_detail(
        self,
        review_type: str,
        log_id: int
    ) -> dict | None:
        """
        获取审查记录详情
        Get review log detail

        Args:
            review_type: 审查类型 ('mr', 'push', 'file')
            log_id: 记录 ID

        Returns:
            Optional[Dict]: 详情数据
        """
        return await self.db.get_review_log_detail(review_type, log_id)

    async def update_review_log_status(
        self,
        review_type: str,
        log_id: int,
        status: str,
        processed_by: str,
        process_note: str | None = None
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
        return await self.db.update_review_log_status(
            review_type=review_type,
            log_id=log_id,
            status=status,
            processed_by=processed_by,
            process_note=process_note
        )


# Initialize database on module import
ReviewService.init_db()
