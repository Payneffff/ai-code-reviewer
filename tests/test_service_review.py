#!/usr/bin/env python
"""
测试审查服务
"""

from unittest.mock import Mock, AsyncMock, patch

import pytest

from src.entity.review_entity import MergeRequestReviewEntity
from src.service.review_service import ReviewService


class TestReviewService:
    """测试审查服务"""

    @patch('src.service.review_service.DatabaseFactory')
    def test_review_service_init(self, mock_db_factory):
        """测试审查服务初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        assert service.db is not None
        assert hasattr(service, 'get_mr_review_logs')

    @patch('src.service.review_service.DatabaseFactory')
    @pytest.mark.asyncio
    async def test_get_mr_review_logs(self, mock_db_factory):
        """测试获取 MR 审查日志"""
        import pandas as pd

        # Mock 数据库
        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()
        df, total = await service.get_mr_review_logs(project_names=["test-project"])

        assert isinstance(df, pd.DataFrame)
        assert total == 0
        mock_db.get_mr_review_logs.assert_called_once()

    @patch('src.service.review_service.DatabaseFactory')
    @pytest.mark.asyncio
    async def test_save_mr_review_log(self, mock_db_factory):
        """测试保存 MR 审查日志"""
        # Mock 数据库
        mock_db = Mock()
        mock_db.insert_mr_review_log = AsyncMock(return_value=123)
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        log_data = MergeRequestReviewEntity(
            project_name="test-project",
            author="testuser",
            source_branch="feature/test",
            target_branch="main",
            updated_at=1704067200,
            commits=[{"id": "abc", "message": "test"}],
            score=0,
            url="https://example.com/mr/1",
            review_result="",
            url_slug="mr-1",
            webhook_data={},
            additions=100,
            deletions=50
        )

        await service.insert_mr_review_log(log_data)

        mock_db.insert_mr_review_log.assert_called_once()

    @patch('src.service.review_service.DatabaseFactory')
    @pytest.mark.asyncio
    async def test_filter_review_logs(self, mock_db_factory):
        """测试筛选审查日志"""
        import pandas as pd

        # Mock 数据库
        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        # 按项目筛选
        df, total = await service.get_mr_review_logs(project_names=["test-project"])
        assert isinstance(df, pd.DataFrame)

        # 按作者筛选
        df, total = await service.get_mr_review_logs(authors=["testuser"])
        assert isinstance(df, pd.DataFrame)

        # 按状态筛选
        df, total = await service.get_mr_review_logs(status="completed")
        assert isinstance(df, pd.DataFrame)


class TestReviewServiceEdgeCases:
    """测试审查服务边界情况"""

    @patch('src.service.review_service.DatabaseFactory')
    @pytest.mark.asyncio
    async def test_get_empty_review_logs(self, mock_db_factory):
        """测试获取空的审查日志"""
        import pandas as pd

        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()
        df, total = await service.get_mr_review_logs()

        assert len(df) == 0
        assert total == 0

    @patch('src.service.review_service.DatabaseFactory')
    @pytest.mark.asyncio
    async def test_get_review_with_date_range(self, mock_db_factory):
        """测试按日期范围获取审查"""
        import pandas as pd

        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        start_time = 1704067200  # 2024-01-01
        end_time = 1706745600    # 2024-01-31

        df, total = await service.get_mr_review_logs(
            updated_at_gte=start_time,
            updated_at_lte=end_time
        )

        assert isinstance(df, pd.DataFrame)
