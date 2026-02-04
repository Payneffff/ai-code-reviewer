import pandas as pd

from src.database.factory import DatabaseFactory
from src.database.base import BaseDatabase
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity


class ReviewService:
    """审查服务 - Review service with database abstraction layer"""

    def __init__(self):
        """
        初始化 ReviewService
        Initialize ReviewService with database instance
        """
        self.db: BaseDatabase = DatabaseFactory.create_database()

    @staticmethod
    def init_db():
        """
        初始化数据库
        Initialize database tables
        """
        db = DatabaseFactory.create_database()
        db.init_db()

    def insert_mr_review_log(self, entity: MergeRequestReviewEntity):
        """
        插入合并请求审核日志
        Insert merge request review log

        Args:
            entity: MergeRequestReviewEntity 实例
        """
        self.db.insert_mr_review_log(entity)

    def get_mr_review_logs(self, authors=None, project_names=None, updated_at_gte=None,
                           updated_at_lte=None) -> pd.DataFrame:
        """
        获取符合条件的合并请求审核日志
        Get merge request review logs with filters

        Args:
            authors: 作者列表
            project_names: 项目名称列表
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于

        Returns:
            pd.DataFrame: 审查日志
        """
        return self.db.get_mr_review_logs(
            authors=authors,
            project_names=project_names,
            updated_at_gte=updated_at_gte,
            updated_at_lte=updated_at_lte
        )

    def insert_push_review_log(self, entity: PushReviewEntity):
        """
        插入推送审核日志
        Insert push review log

        Args:
            entity: PushReviewEntity 实例
        """
        self.db.insert_push_review_log(entity)

    def get_push_review_logs(self, authors=None, project_names=None, updated_at_gte=None,
                             updated_at_lte=None) -> pd.DataFrame:
        """
        获取符合条件的推送审核日志
        Get push review logs with filters

        Args:
            authors: 作者列表
            project_names: 项目名称列表
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于

        Returns:
            pd.DataFrame: 审查日志
        """
        return self.db.get_push_review_logs(
            authors=authors,
            project_names=project_names,
            updated_at_gte=updated_at_gte,
            updated_at_lte=updated_at_lte
        )


# Initialize database on module import
ReviewService.init_db()
