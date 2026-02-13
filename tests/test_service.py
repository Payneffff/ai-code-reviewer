"""
Service 层测试
测试审查服务、队列服务、项目服务等业务逻辑
"""

from unittest.mock import Mock, AsyncMock, patch
import pytest

from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.service.chat_review_service import ChatReviewService
from src.service.project_service import ProjectService
from src.service.review_service import ReviewService


class TestReviewService:
    """ReviewService 测试"""

    @patch('src.service.review_service.DatabaseFactory')
    def test_review_service_init(self, mock_db_factory):
        """测试 ReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        assert service is not None
        assert hasattr(service, 'db')

    @patch('src.service.review_service.DatabaseFactory')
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
            deletions=50
        )

        # 执行插入
        await service.insert_mr_review_log(mr_entity)

        assert mock_db.insert_mr_review_log.called

    @patch('src.service.review_service.DatabaseFactory')
    async def test_get_mr_review_logs(self, mock_db_factory):
        """测试获取 MR 审查日志"""
        import pandas as pd

        mock_db = Mock()
        mock_db.get_mr_review_logs = AsyncMock(return_value=(pd.DataFrame(), 0))
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        # 执行查询
        df, total = await service.get_mr_review_logs(
            project_names=["test-project"],
            limit=50
        )

        assert isinstance(df, pd.DataFrame)
        assert total == 0

    @patch('src.service.review_service.DatabaseFactory')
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
            deletions=50
        )

        # 执行插入
        await service.insert_push_review_log(push_entity)

        assert mock_db.insert_push_review_log.called


class TestChatReviewService:
    """ChatReviewService 测试"""

    @patch('src.service.chat_review_service.DatabaseFactory')
    def test_chat_review_service_init(self, mock_db_factory):
        """测试 ChatReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        assert service is not None
        assert hasattr(service, 'db')

    @patch('src.service.chat_review_service.DatabaseFactory')
    async def test_create_session(self, mock_db_factory):
        """测试创建会话"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        # 执行创建会话
        session_id = await service.create_session(
            project_id=1,
            user_id="test-user",
            branch="main"
        )

        assert session_id is not None
        assert isinstance(session_id, str)

    @patch('src.service.chat_review_service.DatabaseFactory')
    async def test_save_message(self, mock_db_factory):
        """测试保存消息"""
        mock_db = Mock()
        mock_db.insert_chat_session = AsyncMock()
        mock_db.insert_chat_message = AsyncMock()
        mock_db.update_chat_session = AsyncMock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        # 先创建会话
        session_id = await service.create_session(
            project_id=1,
            user_id="test-user"
        )

        # 保存消息
        result = await service.save_message(
            session_id=session_id,
            role="user",
            content="测试消息"
        )

        assert result is True


class TestProjectService:
    """ProjectService 测试"""

    @patch('src.service.project_service.DatabaseFactory')
    def test_project_service_init(self, mock_db_factory):
        """测试 ProjectService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        assert service is not None
        assert hasattr(service, 'db')

    @patch('src.service.project_service.DatabaseFactory')
    def test_get_project_detail(self, mock_db_factory):
        """测试获取项目详情"""
        from src.entity.project_entity import ProjectEntity

        mock_db = Mock()
        mock_project = ProjectEntity(
            name="test-project",
            url="https://example.com/test",
            created_at=1234567890,
            updated_at=1234567890
        )
        mock_db.get_project.return_value = mock_project
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project_detail(project_id=1)

        assert project is not None
        assert project["name"] == "test-project"
        mock_db.get_project.assert_called_once_with(1)

    @patch('src.service.project_service.DatabaseFactory')
    def test_list_projects(self, mock_db_factory):
        """测试列出项目"""
        import pandas as pd

        mock_db = Mock()
        df = pd.DataFrame([
            {"id": 1, "name": "project1"},
            {"id": 2, "name": "project2"}
        ])
        mock_db.list_projects.return_value = (df, 2)
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        result = service.list_projects()

        assert "data" in result
        assert len(result["data"]) == 2
        assert result["total"] == 2

    @patch('src.service.project_service.DatabaseFactory')
    def test_get_project_not_found(self, mock_db_factory):
        """测试获取不存在的项目"""
        mock_db = Mock()
        mock_db.get_project.return_value = None
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project_detail(project_id=999)

        assert project is None

    @patch('src.service.project_service.DatabaseFactory')
    def test_get_project_statistics(self, mock_db_factory):
        """测试获取项目统计"""
        mock_db = Mock()
        mock_db.get_project_stats.return_value = {
            "total_reviews": 100,
            "total_issues": 50
        }
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        stats = service.get_project_statistics(project_id=1)

        assert stats["total_reviews"] == 100
        mock_db.get_project_stats.assert_called_once_with(1)


class TestReportService:
    """报告服务测试（已移除 - 这些方法已迁移到其他服务）"""

    @pytest.mark.skip(reason="ReportService 已移除，功能迁移到 ReviewService")
    def test_generate_report(self):
        """此测试已过时"""
        pass


class TestPriorityQueue:
    """优先级队列测试（已移除 - PriorityQueue 服务已重构）"""

    @pytest.mark.skip(reason="PriorityQueue 已重构")
    def test_enqueue_review(self):
        """此测试已过时"""
        pass


class TestPriorityQueue:
    """PriorityQueue 测试"""

    @patch('src.service.priority_queue.DatabaseFactory')
    def test_queue_service_init(self, mock_db_factory):
        """测试队列服务初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        from src.service.priority_queue import PriorityQueue
        queue = PriorityQueue()

        assert queue is not None
        assert hasattr(queue, 'db')

    @patch('src.service.priority_queue.DatabaseFactory')
    def test_enqueue_review(self, mock_db_factory):
        """测试入队"""
        mock_db = Mock()
        mock_db.insert_review_queue.return_value = 1
        mock_db_factory.create_database.return_value = mock_db

        from src.service.priority_queue import PriorityQueue
        queue = PriorityQueue()

        queue_id = queue.enqueue(
            project_id=1,
            review_type="mr",
            priority=10,
            data={"url": "https://example.com/mr/1"}
        )

        assert queue_id == 1
        mock_db.insert_review_queue.assert_called_once()

    @patch('src.service.priority_queue.DatabaseFactory')
    def test_dequeue_review(self, mock_db_factory):
        """测试出队"""
        mock_db = Mock()
        mock_db.get_next_review_queue.return_value = {
            "id": 1,
            "project_id": 1,
            "review_type": "mr",
            "priority": 10,
            "data": {"url": "https://example.com/mr/1"}
        }
        mock_db_factory.create_database.return_value = mock_db

        from src.service.priority_queue import PriorityQueue
        queue = PriorityQueue()

        task = queue.dequeue()

        assert task is not None
        assert task["id"] == 1
        assert task["review_type"] == "mr"
        mock_db.get_next_review_queue.assert_called_once()

    @patch('src.service.priority_queue.DatabaseFactory')
    def test_dequeue_empty_queue(self, mock_db_factory):
        """测试空队列出队"""
        mock_db = Mock()
        mock_db.get_next_review_queue.return_value = None
        mock_db_factory.create_database.return_value = mock_db

        from src.service.priority_queue import PriorityQueue
        queue = PriorityQueue()

        task = queue.dequeue()

        assert task is None


class TestReportService:
    """ReportService 测试"""

    @patch('src.service.report_service.DatabaseFactory')
    def test_report_service_init(self, mock_db_factory):
        """测试报告服务初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        from src.service.report_service import ReportService
        service = ReportService()

        assert service is not None
        assert hasattr(service, 'db')

    @patch('src.service.report_service.DatabaseFactory')
    def test_generate_report(self, mock_db_factory):
        """测试生成报告"""
        mock_db = Mock()
        mock_db.get_review_logs_by_project.return_value = [
            {
                "id": 1,
                "project_name": "test-project",
                "score": 85,
                "created_at": 1234567890
            }
        ]
        mock_db_factory.create_database.return_value = mock_db

        from src.service.report_service import ReportService
        service = ReportService()

        report = service.generate_report(project_id=1)

        assert report is not None
        assert "reviews" in report
        assert len(report["reviews"]) == 1
        mock_db.get_review_logs_by_project.assert_called_once()

    @patch('src.service.report_service.DatabaseFactory')
    def test_get_statistics(self, mock_db_factory):
        """测试获取统计信息"""
        mock_db = Mock()
        mock_db.get_review_statistics.return_value = {
            "total_reviews": 100,
            "avg_score": 82.5,
            "total_issues": 250
        }
        mock_db_factory.create_database.return_value = mock_db

        from src.service.report_service import ReportService
        service = ReportService()

        stats = service.get_statistics(project_id=1)

        assert stats["total_reviews"] == 100
        assert stats["avg_score"] == 82.5
        assert stats["total_issues"] == 250
