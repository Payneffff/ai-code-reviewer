"""
Service 层测试
测试审查服务、队列服务、项目服务等业务逻辑
"""

from unittest.mock import Mock, patch

import pytest

from src.database import MergeRequestReviewEntity, ProjectEntity, PushReviewEntity
from src.service.chat_review_service import ChatReviewService
from src.service.project_service import ProjectService
from src.service.review_service import ReviewService


class TestReviewService:
    """ReviewService 测试"""

    @patch("src.service.review_service.DatabaseFactory")
    def test_review_service_init(self, mock_db_factory):
        """测试 ReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.get_instance.return_value = mock_db

        service = ReviewService()

        assert service is not None
        assert hasattr(service, "db")


class TestChatReviewService:
    """ChatReviewService 测试"""

    @patch("src.service.chat_review_service.DatabaseFactory")
    def test_chat_review_service_init(self, mock_db_factory):
        """测试 ChatReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.get_instance.return_value = mock_db

        service = ChatReviewService()

        assert service is not None
        assert hasattr(service, "db")


class TestProjectService:
    """ProjectService 测试"""

    @patch("src.service.project_service.DatabaseFactory")
    def test_project_service_init(self, mock_db_factory):
        """测试 ProjectService 初始化"""
        mock_db = Mock()
        mock_db_factory.get_instance.return_value = mock_db

        service = ProjectService()

        assert service is not None
        assert hasattr(service, "db")


class TestServiceDataValidation:
    """测试服务层数据验证"""

    def test_merge_request_review_entity_creation(self):
        """测试 MergeRequestReviewEntity 创建"""
        entity = MergeRequestReviewEntity(
            project_name="test-project",
            author="test-user",
            source_branch="feature/test",
            target_branch="main",
            updated_at=1234567890,
        )

        assert entity.project_name == "test-project"
        assert entity.author == "test-user"
        assert entity.source_branch == "feature/test"
        assert entity.target_branch == "main"

    def test_push_review_entity_creation(self):
        """测试 PushReviewEntity 创建"""
        entity = PushReviewEntity(
            project_name="test-project",
            author="test-user",
            branch="main",
            updated_at=1234567890,
        )

        assert entity.project_name == "test-project"
        assert entity.author == "test-user"
        assert entity.branch == "main"

    def test_project_entity_creation(self):
        """测试 ProjectEntity 创建"""
        entity = ProjectEntity(
            name="test-project",
            url="https://example.com/test",
            description="测试项目",
        )

        assert entity.name == "test-project"
        assert entity.url == "https://example.com/test"
        assert entity.description == "测试项目"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
