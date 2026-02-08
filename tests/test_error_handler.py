"""
异常处理测试

测试自定义异常类的行为和错误处理器
"""
import pytest

from src.utils.exceptions import (
    BaseAppException,
    DatabaseError,
    RecordNotFoundError,
    ValidationError,
    AuthenticationError,
    GitPlatformError,
    ReviewError,
    ConfigurationError,
    FileOperationError,
    LLMError,
    LLMTimeoutError,
    DuplicateRecordError,
    LLMQuotaExceededError,
    ReviewGenerationError
)


class TestBaseAppException:
    """测试基础异常类"""

    def test_basic_exception_creation(self):
        """测试创建基本异常"""
        exc = BaseAppException("Test error message")
        assert exc.message == "Test error message"
        assert exc.details == {}
        assert str(exc) == "Test error message"

    def test_exception_with_details(self):
        """测试带详情的异常"""
        details = {"field": "username", "value": "test"}
        exc = BaseAppException("Validation failed", details=details)
        assert exc.message == "Validation failed"
        assert exc.details == details

    def test_exception_to_dict(self):
        """测试异常转换为字典"""
        exc = ValidationError("username", "test", "Too short")
        result = exc.to_dict()

        assert result["error"] == "ValidationError"
        assert "message" in result
        assert "details" in result
        assert result["details"]["field"] == "username"


class TestDatabaseErrors:
    """测试数据库相关异常"""

    def test_database_error(self):
        """测试数据库错误"""
        exc = DatabaseError("Connection failed")
        assert exc.message == "Connection failed"
        assert isinstance(exc, BaseAppException)

    def test_record_not_found_error(self):
        """测试记录未找到错误"""
        exc = RecordNotFoundError("User", 123)
        assert "User" in exc.message
        assert "123" in exc.message
        assert exc.details["resource"] == "User"
        assert exc.details["identifier"] == "123"

    def test_duplicate_record_error(self):
        """测试重复记录错误"""
        exc = DuplicateRecordError("Project", "name", "test-project")
        assert "Project" in exc.message
        assert "name" in exc.message
        assert "test-project" in exc.message
        assert exc.details["field"] == "name"


class TestValidationError:
    """测试验证异常"""

    def test_validation_error_basic(self):
        """测试基本验证错误"""
        exc = ValidationError("email", "invalid-email", "Invalid format")
        assert "email" in exc.message
        assert exc.details["field"] == "email"
        assert exc.details["value"] == "invalid-email"

    def test_validation_error_no_reason(self):
        """测试无原因的验证错误"""
        exc = ValidationError("age", 15)
        assert "age" in exc.message
        assert exc.details["value"] == "15"


class TestAuthenticationError:
    """测试认证异常"""

    def test_authentication_error_basic(self):
        """测试基本认证错误"""
        exc = AuthenticationError("GitLab")
        assert "GitLab" in exc.message
        assert "authentication failed" in exc.message.lower()

    def test_authentication_error_with_details(self):
        """测试带详情的认证错误"""
        exc = AuthenticationError("GitHub", "Invalid token")
        assert "GitHub" in exc.message
        assert "Invalid token" in exc.message


class TestLLMErrors:
    """测试 LLM 相关异常"""

    def test_llm_timeout_error(self):
        """测试 LLM 超时错误"""
        exc = LLMTimeoutError("DeepSeek", 60)
        assert "DeepSeek" in exc.message
        assert "60" in exc.message
        assert exc.details["timeout"] == 60

    def test_llm_quota_exceeded_error(self):
        """测试 LLM 配额超限错误"""
        exc = LLMQuotaExceededError("OpenAI")
        assert "OpenAI" in exc.message
        assert "quota exceeded" in exc.message.lower()


class TestReviewError:
    """测试审查异常"""

    def test_review_generation_error(self):
        """测试审查生成错误"""
        exc = ReviewGenerationError("Rate limit exceeded", {"retry_after": 60})
        assert "Failed to generate review" in exc.message
        assert exc.details["retry_after"] == 60


class TestConfigurationError:
    """测试配置异常"""

    def test_configuration_error_basic(self):
        """测试基本配置错误"""
        exc = ConfigurationError("LLM_API_KEY")
        assert "LLM_API_KEY" in exc.message
        assert exc.details["config_key"] == "LLM_API_KEY"

    def test_configuration_error_with_reason(self):
        """测试带原因的配置错误"""
        exc = ConfigurationError("DATABASE_URL", "Invalid format")
        assert "DATABASE_URL" in exc.message
        assert "Invalid format" in exc.message


class TestFileOperationError:
    """测试文件操作异常"""

    def test_file_operation_error(self):
        """测试文件操作错误"""
        exc = FileOperationError("read", "/path/to/file.txt", "Permission denied")
        assert "read" in exc.message
        assert "/path/to/file.txt" in exc.message
        assert "Permission denied" in exc.message
        assert exc.details["operation"] == "read"
        assert exc.details["file_path"] == "/path/to/file.txt"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
