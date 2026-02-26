"""
Service 层测试
测试审查服务、队列服务、项目服务等业务逻辑
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest

from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.service.chat_review_service import ChatReviewService
from src.service.project_service import ProjectService
from src.service.review_service import ReviewService


class TestReviewService:
    """ReviewService 测试"""

    @patch("src.service.review_service.DatabaseFactory")
    def test_review_service_init(self, mock_db_factory):
        """测试 ReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        assert service is not None
        assert hasattr(service, "db")

    @patch("src.service.review_service.DatabaseFactory")
    async def test_insert_mr_review_log(self, mock_db_factory):
        """测试插入 MR 审查日志"""
        mock_db = Mock()
        mock_db.insert_mr_review_log = AsyncMock()
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        # 创建 MR 实体
        mr_entity = MergeRequestReviewEntity(
            project_name="test-project",
            author="test-user",
            source_branch="feature/test",
            target_branch="main",
            updated_at=1234567890,
            commits=[{"id": "abc", "message": "测试提交"}],
            score=0,
            url="https://example.com/mr/1",
            review_result="",
            url_slug="mr-1",
            webhook_data={},
            additions=100,
            deletions=50,
        )

        # 执行插入
        await service.insert_mr_review_log(mr_entity)

        assert mock_db.insert_mr_review_log.called

    @patch("src.service.review_service.DatabaseFactory")
    async def test_get_mr_review_logs(self, mock_db_factory):
        """测试获取 MR 审查日志"""
        import pandas as pd

        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        # 执行查询
        df, total = await service.get_mr_review_logs(project_names=["test-project"], limit=50)

        assert isinstance(df, pd.DataFrame)
        assert total == 0

    @patch("src.service.review_service.DatabaseFactory")
    async def test_insert_push_review_log(self, mock_db_factory):
        """测试插入 Push 审查日志"""
        mock_db = Mock()
        mock_db.insert_push_review_log = AsyncMock()
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        # 创建 Push 实体
        push_entity = PushReviewEntity(
            project_name="test-project",
            author="test-user",
            branch="main",
            updated_at=1234567890,
            commits=[{"id": "abc", "message": "测试提交"}],
            score=0,
            review_result="",
            url_slug="push-1",
            webhook_data={},
            additions=100,
            deletions=50,
        )

        # 执行插入
        await service.insert_push_review_log(push_entity)

        assert mock_db.insert_push_review_log.called


class TestChatReviewService:
    """ChatReviewService 测试"""

    @patch("src.service.chat_review_service.DatabaseFactory")
    def test_chat_review_service_init(self, mock_db_factory):
        """测试 ChatReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        assert service is not None
        assert hasattr(service, "db")

    @patch("src.service.chat_review_service.DatabaseFactory")
    async def test_create_session(self, mock_db_factory):
        """测试创建会话"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        # 执行创建会话
        session_id = await service.create_session(project_id=1, user_id="test-user", branch="main")

        assert session_id is not None
        assert isinstance(session_id, str)

    @patch("src.service.chat_review_service.DatabaseFactory")
    async def test_save_message(self, mock_db_factory):
        """测试保存消息"""
        mock_db = Mock()
        mock_db.insert_chat_session = AsyncMock()
        mock_db.insert_chat_message = AsyncMock()
        mock_db.update_chat_session = AsyncMock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        # 先创建会话
        session_id = await service.create_session(project_id=1, user_id="test-user")

        # 保存消息
        result = await service.save_message(session_id=session_id, role="user", content="测试消息")

        assert result is True


class TestProjectService:
    """ProjectService 测试"""

    @patch("src.service.project_service.DatabaseFactory")
    def test_project_service_init(self, mock_db_factory):
        """测试 ProjectService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        assert service is not None
        assert hasattr(service, "db")

    @patch("src.service.project_service.DatabaseFactory")
    def test_get_project_detail(self, mock_db_factory):
        """测试获取项目详情"""
        from src.entity.project_entity import ProjectEntity

        mock_db = Mock()
        mock_project = ProjectEntity(
            name="test-project", url="https://example.com/test", created_at=1234567890, updated_at=1234567890
        )
        mock_db.get_project.return_value = mock_project
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project_detail(project_id=1)

        assert project is not None
        assert project["name"] == "test-project"
        mock_db.get_project.assert_called_once_with(1)

    @patch("src.service.project_service.DatabaseFactory")
    def test_list_projects(self, mock_db_factory):
        """测试列出项目"""
        import pandas as pd

        mock_db = Mock()
        df = pd.DataFrame([{"id": 1, "name": "project1"}, {"id": 2, "name": "project2"}])
        mock_db.list_projects.return_value = (df, 2)
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        result = service.list_projects()

        assert "data" in result
        assert len(result["data"]) == 2
        assert result["total"] == 2

    @patch("src.service.project_service.DatabaseFactory")
    def test_get_project_not_found(self, mock_db_factory):
        """测试获取不存在的项目"""
        mock_db = Mock()
        mock_db.get_project.return_value = None
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project_detail(project_id=999)

        assert project is None

    @patch("src.service.project_service.DatabaseFactory")
    def test_get_project_statistics(self, mock_db_factory):
        """测试获取项目统计"""
        mock_db = Mock()
        mock_db.get_project_stats.return_value = {"total_reviews": 100, "total_issues": 50}
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        stats = service.get_project_statistics(project_id=1)

        assert stats["total_reviews"] == 100
        mock_db.get_project_stats.assert_called_once_with(1)


class TestReviewServiceEdgeCases:
    """测试审查服务边界情况"""

    @patch("src.service.review_service.DatabaseFactory")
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

    @patch("src.service.review_service.DatabaseFactory")
    @pytest.mark.asyncio
    async def test_get_review_with_date_range(self, mock_db_factory):
        """测试按日期范围获取审查"""
        import pandas as pd

        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        start_time = 1704067200
        end_time = 1706745600

        df, total = await service.get_mr_review_logs(updated_at_gte=start_time, updated_at_lte=end_time)

        assert isinstance(df, pd.DataFrame)

    @patch("src.service.review_service.DatabaseFactory")
    @pytest.mark.asyncio
    async def test_filter_review_logs(self, mock_db_factory):
        """测试筛选审查日志"""
        import pandas as pd

        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        df, total = await service.get_mr_review_logs(project_names=["test-project"])
        assert isinstance(df, pd.DataFrame)

        df, total = await service.get_mr_review_logs(authors=["testuser"])
        assert isinstance(df, pd.DataFrame)

        df, total = await service.get_mr_review_logs(status="completed")
        assert isinstance(df, pd.DataFrame)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
