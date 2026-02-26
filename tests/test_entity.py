"""
Entity 实体类测试
测试所有数据实体的初始化、转换和属性功能
"""

from src.database import (
    FalsePositiveRuleEntity,
    IssueEntity,
    IssueSeverity,
    IssueType,
    MergeRequestReviewEntity,
    ProjectEntity,
    ProjectMemberEntity,
    PushReviewEntity,
    UserEntity,
)


class TestIssueEntity:
    """IssueEntity 测试"""

    def test_issue_entity_init(self):
        """测试 IssueEntity 初始化"""
        entity = IssueEntity(
            review_log_id=1,
            issue_type="bug",
            severity="high",
            title="空指针异常",
            description="可能存在空指针异常",
            file_path="src/test.py",
            line_number=42,
            suggestion="添加空值检查",
        )

        assert entity.review_log_id == 1
        assert entity.issue_type == "bug"
        assert entity.severity == "high"
        assert entity.title == "空指针异常"
        assert entity.description == "可能存在空指针异常"
        assert entity.file_path == "src/test.py"
        assert entity.line_number == 42
        assert entity.suggestion == "添加空值检查"
        assert entity.confidence is None
        assert entity.is_false_positive is False

    def test_issue_entity_defaults(self):
        """测试 IssueEntity 默认值"""
        entity = IssueEntity(review_log_id=1, issue_type="best_practice", severity="info", title="测试")

        assert entity.description is None
        assert entity.rule_id is None
        assert entity.file_path is None
        assert entity.line_number is None
        assert entity.suggestion is None
        assert entity.confidence is None
        assert entity.is_false_positive is False
        assert entity.created_at > 0
        assert entity.updated_at > 0

    def test_issue_entity_to_dict(self):
        """测试 IssueEntity to_dict 方法"""
        entity = IssueEntity(
            review_log_id=1,
            issue_type="security",
            severity="critical",
            title="SQL注入漏洞",
            description="存在SQL注入风险",
            file_path="src/db.py",
            line_number=100,
            suggestion="使用参数化查询",
            confidence=0.95,
        )

        result = entity.to_dict()

        assert isinstance(result, dict)
        assert result["review_log_id"] == 1
        assert result["issue_type"] == "security"
        assert result["severity"] == "critical"
        assert result["title"] == "SQL注入漏洞"
        assert result["description"] == "存在SQL注入风险"
        assert result["file_path"] == "src/db.py"
        assert result["line_number"] == 100
        assert result["suggestion"] == "使用参数化查询"
        assert result["confidence"] == 0.95
        assert result["is_false_positive"] is False

    def test_issue_severity_enum(self):
        """测试 IssueSeverity 枚举"""
        assert IssueSeverity.CRITICAL.value == "critical"
        assert IssueSeverity.HIGH.value == "high"
        assert IssueSeverity.MEDIUM.value == "medium"
        assert IssueSeverity.LOW.value == "low"
        assert IssueSeverity.INFO.value == "info"

    def test_issue_type_enum(self):
        """测试 IssueType 枚举"""
        assert IssueType.BUG.value == "bug"
        assert IssueType.SECURITY.value == "security"
        assert IssueType.PERFORMANCE.value == "performance"
        assert IssueType.CODE_SMELL.value == "code_smell"
        assert IssueType.BEST_PRACTICE.value == "best_practice"


class TestFalsePositiveRuleEntity:
    """FalsePositiveRuleEntity 测试"""

    def test_false_positive_rule_entity_init(self):
        """测试 FalsePositiveRuleEntity 初始化"""
        entity = FalsePositiveRuleEntity(
            project_id=1,
            rule_id="S1234",
            file_pattern="*.py",
            line_pattern="print\\(",
        )

        assert entity.project_id == 1
        assert entity.rule_id == "S1234"
        assert entity.file_pattern == "*.py"
        assert entity.line_pattern == "print\\("
        assert entity.created_by is None
        assert entity.created_at == 0

    def test_false_positive_rule_entity_with_created_by(self):
        """测试 FalsePositiveRuleEntity 带 created_by"""
        entity = FalsePositiveRuleEntity(
            project_id=1,
            rule_id="S1234",
            file_pattern="test/*.py",
            line_pattern="print\\(",
            created_by=100,
            created_at=1234567890,
        )

        assert entity.project_id == 1
        assert entity.rule_id == "S1234"
        assert entity.file_pattern == "test/*.py"
        assert entity.line_pattern == "print\\("
        assert entity.created_by == 100
        assert entity.created_at == 1234567890


class TestMergeRequestReviewEntity:
    """MergeRequestReviewEntity 测试"""

    def test_merge_request_review_entity_init(self):
        """测试 MergeRequestReviewEntity 初始化"""
        entity = MergeRequestReviewEntity(
            project_name="test-project",
            author="test-user",
            source_branch="feature/test",
            target_branch="main",
            updated_at=1234567890,
            commit_messages="修复bug; 添加测试",
            score=85,
            url="https://example.com/mr/1",
            review_result="代码质量良好",
            additions=100,
            deletions=50,
        )

        assert entity.project_name == "test-project"
        assert entity.author == "test-user"
        assert entity.source_branch == "feature/test"
        assert entity.target_branch == "main"
        assert entity.updated_at == 1234567890
        assert entity.commit_messages == "修复bug; 添加测试"
        assert entity.score == 85
        assert entity.url == "https://example.com/mr/1"
        assert entity.review_result == "代码质量良好"
        assert entity.additions == 100
        assert entity.deletions == 50

    def test_merge_request_review_entity_defaults(self):
        """测试 MergeRequestReviewEntity 默认值"""
        entity = MergeRequestReviewEntity(
            project_name="test",
            author="user",
            source_branch="feature",
            target_branch="main",
            updated_at=0,
        )

        assert entity.commit_messages == ""
        assert entity.score == 0
        assert entity.url == ""
        assert entity.review_result == ""
        assert entity.additions == 0
        assert entity.deletions == 0


class TestPushReviewEntity:
    """PushReviewEntity 测试"""

    def test_push_review_entity_init(self):
        """测试 PushReviewEntity 初始化"""
        entity = PushReviewEntity(
            project_name="test-project",
            author="test-user",
            branch="main",
            updated_at=1234567890,
            commit_messages="初始提交",
            score=95,
            review_result="代码质量优秀",
            additions=200,
            deletions=30,
            url="https://example.com/commit/abc123",
        )

        assert entity.project_name == "test-project"
        assert entity.author == "test-user"
        assert entity.branch == "main"
        assert entity.updated_at == 1234567890
        assert entity.commit_messages == "初始提交"
        assert entity.score == 95
        assert entity.review_result == "代码质量优秀"
        assert entity.additions == 200
        assert entity.deletions == 30
        assert entity.url == "https://example.com/commit/abc123"

    def test_push_review_entity_defaults(self):
        """测试 PushReviewEntity 默认值"""
        entity = PushReviewEntity(
            project_name="test",
            author="user",
            branch="main",
            updated_at=0,
        )

        assert entity.commit_messages == ""
        assert entity.score == 0
        assert entity.review_result == ""
        assert entity.additions == 0
        assert entity.deletions == 0
        assert entity.url == ""


class TestProjectEntity:
    """ProjectEntity 测试"""

    def test_project_entity_init(self):
        """测试 ProjectEntity 初始化"""
        entity = ProjectEntity(
            name="test-project",
            url="https://example.com/test",
            description="测试项目",
            namespace="test-group",
            created_at=1234567890,
            updated_at=1234567890,
            last_activity_at=1234567890,
            repository_url="git@example.com:test.git",
            default_branch="main",
            developers=["user1", "user2"],
            stats={"commits": 100, "branches": 5},
            gitlab_project_id=123,
            language="python",
            architecture="monolith",
        )

        assert entity.name == "test-project"
        assert entity.url == "https://example.com/test"
        assert entity.description == "测试项目"
        assert entity.avatar_url == ""
        assert entity.namespace == "test-group"
        assert entity.created_at == 1234567890
        assert entity.updated_at == 1234567890
        assert entity.last_activity_at == 1234567890
        assert entity.repository_url == "git@example.com:test.git"
        assert entity.default_branch == "main"
        assert entity.developers == ["user1", "user2"]
        assert entity.stats == {"commits": 100, "branches": 5}
        assert entity.gitlab_project_id == 123
        assert entity.language == "python"
        assert entity.architecture == "monolith"

    def test_project_entity_defaults(self):
        """测试 ProjectEntity 默认值"""
        entity = ProjectEntity(name="test")

        assert entity.name == "test"
        assert entity.url == ""
        assert entity.description == ""
        assert entity.avatar_url == ""
        assert entity.namespace == ""
        assert entity.created_at == 0
        assert entity.updated_at == 0
        assert entity.last_activity_at == 0
        assert entity.repository_url == ""
        assert entity.default_branch == "main"
        assert entity.developers == []
        assert entity.stats == {}
        assert entity.gitlab_project_id is None
        assert entity.language == ""
        assert entity.architecture == ""


class TestUserEntity:
    """UserEntity 测试"""

    def test_user_entity_init(self):
        """测试 UserEntity 初始化"""
        entity = UserEntity(
            username="testuser",
            password_hash="$2b$12$hash",
            full_name="Test User",
            email="test@example.com",
            avatar_url="https://example.com/avatar.png",
            role="admin",
            is_active=True,
            created_at=1234567890,
            updated_at=1234567890,
        )

        assert entity.username == "testuser"
        assert entity.password_hash == "$2b$12$hash"
        assert entity.full_name == "Test User"
        assert entity.email == "test@example.com"
        assert entity.avatar_url == "https://example.com/avatar.png"
        assert entity.role == "admin"
        assert entity.is_active is True
        assert entity.created_at == 1234567890
        assert entity.updated_at == 1234567890

    def test_user_entity_defaults(self):
        """测试 UserEntity 默认值"""
        entity = UserEntity(username="testuser", password_hash="hash")

        assert entity.username == "testuser"
        assert entity.password_hash == "hash"
        assert entity.full_name == ""
        assert entity.email == ""
        assert entity.avatar_url == ""
        assert entity.role == "user"
        assert entity.is_active is True
        assert entity.created_at == 0
        assert entity.updated_at == 0


class TestProjectMemberEntity:
    """ProjectMemberEntity 测试"""

    def test_project_member_entity_init(self):
        """测试 ProjectMemberEntity 初始化"""
        entity = ProjectMemberEntity(
            project_id=1,
            user_id=10,
            username="testuser",
            access_level=40,
            source="gitlab",
            synced_at=1234567890,
        )

        assert entity.project_id == 1
        assert entity.user_id == 10
        assert entity.username == "testuser"
        assert entity.access_level == 40
        assert entity.source == "gitlab"
        assert entity.synced_at == 1234567890

    def test_project_member_entity_defaults(self):
        """测试 ProjectMemberEntity 默认值"""
        entity = ProjectMemberEntity(project_id=1, user_id=10, username="testuser")

        assert entity.project_id == 1
        assert entity.user_id == 10
        assert entity.username == "testuser"
        assert entity.access_level == 30
        assert entity.source == "commit"
        assert entity.synced_at is None
