#!/usr/bin/env python
"""
测试异常类（基于实际代码）
"""

import pytest

from src.utils.exceptions import (
    AuthenticationError,
    BaseAppException,
    ConfigurationError,
    DatabaseError,
    GitPlatformError,
    LLMError,
    RecordNotFoundError,
    ReviewError,
    ValidationError,
)


class TestBaseAppException:
    """测试基础异常类"""

    def test_create_exception_with_message(self):
        """测试创建带消息的异常"""
        exc = BaseAppException("Test error")
        assert exc.message == "Test error"
        assert str(exc) == "Test error"

    def test_exception_inheritance(self):
        """测试异常继承"""
        exc = DatabaseError("DB error")
        assert isinstance(exc, BaseAppException)
        assert isinstance(exc, Exception)


class TestSpecificExceptions:
    """测试具体异常类"""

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
        assert isinstance(exc, DatabaseError)

    def test_validation_error(self):
        """测试验证错误"""
        exc = ValidationError("field_name", "invalid_value", "reason")
        assert "field_name" in exc.message
        assert isinstance(exc, BaseAppException)

    def test_git_platform_error(self):
        """测试 Git 平台错误"""
        exc = GitPlatformError("Webhook failed")
        assert exc.message == "Webhook failed"
        assert isinstance(exc, BaseAppException)

    def test_authentication_error(self):
        """测试认证错误"""
        exc = AuthenticationError("GitLab", "Invalid token")
        assert "GitLab" in exc.message
        assert isinstance(exc, GitPlatformError)

    def test_llm_error(self):
        """测试 LLM 错误"""
        exc = LLMError("API timeout")
        assert exc.message == "API timeout"
        assert isinstance(exc, BaseAppException)

    def test_review_error(self):
        """测试审查错误"""
        exc = ReviewError("Generation failed")
        assert exc.message == "Generation failed"
        assert isinstance(exc, BaseAppException)

    def test_configuration_error(self):
        """测试配置错误"""
        exc = ConfigurationError("API_KEY", "Missing configuration")
        assert "API_KEY" in exc.message
        assert isinstance(exc, BaseAppException)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
