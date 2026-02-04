"""
Database abstract base class
数据库抽象基类，定义所有数据库实现的统一接口
"""

from abc import ABC, abstractmethod
from typing import Optional, List
import pandas as pd
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity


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
        updated_at_gte: Optional[int] = None,
        updated_at_lte: Optional[int] = None
    ) -> pd.DataFrame:
        """
        查询 MR 审查记录
        Query merge request review logs

        Args:
            authors: 作者列表过滤
            project_names: 项目名称列表过滤
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于

        Returns:
            pd.DataFrame: 查询结果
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
        updated_at_gte: Optional[int] = None,
        updated_at_lte: Optional[int] = None
    ) -> pd.DataFrame:
        """
        查询 Push 审查记录
        Query push review logs

        Args:
            authors: 作者列表过滤
            project_names: 项目名称列表过滤
            updated_at_gte: 更新时间大于等于
            updated_at_lte: 更新时间小于等于

        Returns:
            pd.DataFrame: 查询结果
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
