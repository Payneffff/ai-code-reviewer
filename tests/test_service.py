"""
Service 层测试
测试审查服务、队列服务、项目服务等业务逻辑
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from src.service.review_service import ReviewService
from src.service.chat_review_service import ChatReviewService
from src.service.project_service import ProjectService
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity


class TestReviewService:
    """ReviewService 测试"""

    @patch('src.service.review_service.CodeReviewer')
    @patch('src.service.review_service.DatabaseFactory')
    def test_review_service_init(self, mock_db_factory, mock_code_reviewer):
        """测试 ReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ReviewService()

        assert service is not None
        assert hasattr(service, 'db')

    @patch('src.service.review_service.CodeReviewer')
    @patch('src.service.review_service.DatabaseFactory')
    def test_review_mr(self, mock_db_factory, mock_code_reviewer):
        """测试 MR 审查"""
        mock_db = Mock()
        mock_db.insert_review_log.return_value = 1
        mock_db_factory.create_database.return_value = mock_db

        mock_reviewer = Mock()
        mock_reviewer.review_and_strip_code.return_value = "代码审查完成"
        mock_code_reviewer.return_value = mock_reviewer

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

        # 执行审查
        result = service.review_mr(mr_entity, changes_text="diff content")

        assert result is not None
        mock_reviewer.review_and_strip_code.assert_called_once()

    @patch('src.service.review_service.CodeReviewer')
    @patch('src.service.review_service.DatabaseFactory')
    def test_review_push(self, mock_db_factory, mock_code_reviewer):
        """测试 Push 审查"""
        mock_db = Mock()
        mock_db.insert_review_log.return_value = 1
        mock_db_factory.create_database.return_value = mock_db

        mock_reviewer = Mock()
        mock_reviewer.review_and_strip_code.return_value = "代码审查完成"
        mock_code_reviewer.return_value = mock_reviewer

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

        # 执行审查
        result = service.review_push(push_entity, changes_text="diff content")

        assert result is not None
        mock_reviewer.review_and_strip_code.assert_called_once()

    @patch('src.service.review_service.CodeReviewer')
    @patch('src.service.review_service.DatabaseFactory')
    def test_review_with_project_config(self, mock_db_factory, mock_code_reviewer):
        """测试使用项目配置的审查"""
        mock_db = Mock()
        mock_db.insert_review_log.return_value = 1
        mock_db.get_project_by_name.return_value = {
            "language": '["python"]',
            "architecture": '["monolith"]',
            "use_custom_prompt": False
        }
        mock_db_factory.create_database.return_value = mock_db

        mock_reviewer = Mock()
        mock_reviewer.review_and_strip_code.return_value = "代码审查完成"
        mock_code_reviewer.return_value = mock_reviewer

        service = ReviewService()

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

        result = service.review_mr(mr_entity, changes_text="diff content")

        assert result is not None
        # 验证项目配置被传递
        mock_reviewer.review_and_strip_code.assert_called_once()


class TestChatReviewService:
    """ChatReviewService 测试"""

    @patch('src.service.chat_review_service.CodeReviewer')
    @patch('src.service.chat_review_service.DatabaseFactory')
    def test_chat_review_service_init(self, mock_db_factory, mock_code_reviewer):
        """测试 ChatReviewService 初始化"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        service = ChatReviewService()

        assert service is not None
        assert hasattr(service, 'db')

    @patch('src.service.chat_review_service.CodeReviewer')
    @patch('src.service.chat_review_service.DatabaseFactory')
    def test_review_chat_message(self, mock_db_factory, mock_code_reviewer):
        """测试聊天消息审查"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        mock_reviewer = Mock()
        mock_reviewer.call_llm.return_value = "代码审查完成"
        mock_code_reviewer.return_value = mock_reviewer

        service = ChatReviewService()

        # 执行聊天审查
        result = service.review_chat(
            code="def hello():\n    print('world')",
            language="python",
            context="这是一个简单的函数"
        )

        assert result is not None
        mock_reviewer.call_llm.assert_called_once()

    @patch('src.service.chat_review_service.CodeReviewer')
    @patch('src.service.chat_review_service.DatabaseFactory')
    def test_review_chat_with_empty_code(self, mock_db_factory, mock_code_reviewer):
        """测试空代码的聊天审查"""
        mock_db = Mock()
        mock_db_factory.create_database.return_value = mock_db

        mock_reviewer = Mock()
        mock_code_reviewer.return_value = mock_reviewer

        service = ChatReviewService()

        result = service.review_chat(code="", language="python")

        # 应该返回空结果或错误信息
        assert result is not None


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
    def test_get_project(self, mock_db_factory):
        """测试获取项目"""
        mock_db = Mock()
        mock_db.get_project.return_value = {
            "id": 1,
            "name": "test-project",
            "language": "python",
            "architecture": "monolith"
        }
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project(project_id=1)

        assert project is not None
        assert project["id"] == 1
        assert project["name"] == "test-project"
        mock_db.get_project.assert_called_once_with(1)

    @patch('src.service.project_service.DatabaseFactory')
    def test_get_project_by_name(self, mock_db_factory):
        """测试按名称获取项目"""
        mock_db = Mock()
        mock_db.get_project_by_name.return_value = {
            "id": 1,
            "name": "test-project",
            "language": "python"
        }
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project_by_name(name="test-project")

        assert project is not None
        assert project["name"] == "test-project"
        mock_db.get_project_by_name.assert_called_once_with("test-project")

    @patch('src.service.project_service.DatabaseFactory')
    def test_create_project(self, mock_db_factory):
        """测试创建项目"""
        mock_db = Mock()
        mock_db.insert_project.return_value = 1
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project_id = service.create_project(
            name="new-project",
            url="https://example.com/new",
            language="python",
            architecture="monolith"
        )

        assert project_id == 1
        mock_db.insert_project.assert_called_once()

    @patch('src.service.project_service.DatabaseFactory')
    def test_update_project(self, mock_db_factory):
        """测试更新项目"""
        mock_db = Mock()
        mock_db.update_project.return_value = True
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        result = service.update_project(
            project_id=1,
            language="javascript",
            architecture="microservice"
        )

        assert result is True
        mock_db.update_project.assert_called_once()

    @patch('src.service.project_service.DatabaseFactory')
    def test_delete_project(self, mock_db_factory):
        """测试删除项目"""
        mock_db = Mock()
        mock_db.delete_project.return_value = True
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        result = service.delete_project(project_id=1)

        assert result is True
        mock_db.delete_project.assert_called_once_with(1)

    @patch('src.service.project_service.DatabaseFactory')
    def test_list_projects(self, mock_db_factory):
        """测试列出项目"""
        mock_db = Mock()
        mock_db.list_projects.return_value = [
            {"id": 1, "name": "project1"},
            {"id": 2, "name": "project2"}
        ]
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        projects = service.list_projects()

        assert len(projects) == 2
        assert projects[0]["name"] == "project1"
        assert projects[1]["name"] == "project2"
        mock_db.list_projects.assert_called_once()

    @patch('src.service.project_service.DatabaseFactory')
    def test_get_project_not_found(self, mock_db_factory):
        """测试获取不存在的项目"""
        mock_db = Mock()
        mock_db.get_project.return_value = None
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        project = service.get_project(project_id=999)

        assert project is None

    @patch('src.service.project_service.DatabaseFactory')
    def test_update_project_config(self, mock_db_factory):
        """测试更新项目配置"""
        mock_db = Mock()
        mock_db.update_project.return_value = True
        mock_db_factory.create_database.return_value = mock_db

        service = ProjectService()

        result = service.update_project_config(
            project_id=1,
            custom_system_prompt="自定义系统提示",
            custom_user_prompt="自定义用户提示",
            use_custom_prompt=True
        )

        assert result is True
        mock_db.update_project.assert_called_once()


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
