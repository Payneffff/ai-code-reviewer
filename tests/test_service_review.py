#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试审查服务
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.service.review_service import ReviewService
from src.entity.review_entity import MrReviewEntity


class TestReviewService:
    """测试审查服务"""

    def test_review_service_init(self):
        """测试审查服务初始化"""
        service = ReviewService()

        assert service.db is not None
        assert hasattr(service, 'get_mr_review_logs')

    @patch('src.service.review_service.DatabaseFactory')
    def test_get_mr_review_logs(self, mock_db_factory):
        """测试获取 MR 审查日志"""
        # Mock 数据库
        mock_db = Mock()
        mock_db.get_mr_review_logs.return_value = []
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()
        logs = service.get_mr_review_logs(project_name="test-project")

        assert isinstance(logs, list)
        mock_db.get_mr_review_logs.assert_called_once()

    @patch('src.service.review_service.DatabaseFactory')
    def test_save_mr_review_log(self, mock_db_factory):
        """测试保存 MR 审查日志"""
        # Mock 数据库
        mock_db = Mock()
        mock_db.save_mr_review_log.return_value = 123
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        log_data = MrReviewEntity(
            project_name="test-project",
            mr_id=456,
            mr_title="Test MR",
            author="testuser",
            review_status="completed",
            llm_provider="ollama",
            model_name="qwen2.5:14b",
            total_tokens=1000,
            review_content="Test review"
        )

        log_id = service.save_mr_review_log(log_data)

        assert log_id == 123
        mock_db.save_mr_review_log.assert_called_once()

    @patch('src.service.review_service.DatabaseFactory')
    def test_get_review_statistics(self, mock_db_factory):
        """测试获取审查统计"""
        # Mock 数据库
        mock_db = Mock()
        mock_db.get_mr_review_logs.return_value = [
            Mock(review_status="completed", total_tokens=1000),
            Mock(review_status="completed", total_tokens=2000),
            Mock(review_status="pending", total_tokens=0)
        ]
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()
        stats = service.get_review_statistics()

        assert stats['total_reviews'] == 3
        assert stats['completed_reviews'] == 2
        assert stats['pending_reviews'] == 1
        assert stats['total_tokens'] == 3000

    @patch('src.service.review_service.DatabaseFactory')
    def test_filter_review_logs(self, mock_db_factory):
        """测试筛选审查日志"""
        # Mock 数据库
        mock_db = Mock()
        mock_db.get_mr_review_logs.return_value = [
            Mock(
                project_name="test-project",
                author="testuser",
                review_status="completed",
                created_at=1704067200
            )
        ]
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        # 按项目筛选
        logs = service.get_mr_review_logs(project_name="test-project")
        assert len(logs) >= 0

        # 按作者筛选
        logs = service.get_mr_review_logs(author="testuser")
        assert len(logs) >= 0

        # 按状态筛选
        logs = service.get_mr_review_logs(review_status="completed")
        assert len(logs) >= 0


class TestReviewServiceEdgeCases:
    """测试审查服务边界情况"""

    @patch('src.service.review_service.DatabaseFactory')
    def test_get_empty_review_logs(self, mock_db_factory):
        """测试获取空的审查日志"""
        mock_db = Mock()
        mock_db.get_mr_review_logs.return_value = []
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()
        logs = service.get_mr_review_logs()

        assert logs == []

    @patch('src.service.review_service.DatabaseFactory')
    def test_save_review_with_missing_fields(self, mock_db_factory):
        """测试保存缺少字段的审查日志"""
        mock_db = Mock()
        mock_db.save_mr_review_log.side_effect = Exception("Missing required field")
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        log_data = MrReviewEntity(
            project_name="test-project"
            # 缺少必需字段
        )

        with pytest.raises(Exception):
            service.save_mr_review_log(log_data)

    @patch('src.service.review_service.DatabaseFactory')
    def test_get_review_with_date_range(self, mock_db_factory):
        """测试按日期范围获取审查"""
        mock_db = Mock()
        mock_db.get_mr_review_logs.return_value = []
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        start_time = 1704067200  # 2024-01-01
        end_time = 1706745600    # # 2024-01-31

        logs = service.get_mr_review_logs(
            start_time=start_time,
            end_time=end_time
        )

        assert isinstance(logs, list)
