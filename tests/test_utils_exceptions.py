#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试异常类
"""

import pytest
from src.utils.exceptions import (
    BaseAppException,
    DatabaseError,
    RecordNotFoundError,
    ValidationError,
    GitPlatformError,
    LLMError,
    ReviewError,
    ConfigurationError,
    AuthenticationError
)


class TestBaseAppException:
    """测试基础异常类"""

    def test_create_exception_with_message(self):
        """测试创建带消息的异常"""
        exc = BaseAppException("Test error")
        assert exc.message == "Test error"
        assert str(exc) == "Test error"

    def test_create_exception_with_code(self):
        """测试创建带错误码的异常"""
        exc = BaseAppException("Test error", code=400)
        assert exc.code == 400

    def test_exception_inheritance(self):
        """测试异常继承"""
        exc = DatabaseError("DB error")
        assert isinstance(exc, BaseAppException)
        assert isinstance(exc, Exception)


class TestDatabaseExceptions:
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
        assert isinstance(exc, DatabaseError)

    def test_validation_error(self):
        """测试验证错误"""
        exc = ValidationError("Invalid input")
        assert exc.message == "Invalid input"
        assert isinstance(exc, BaseAppException)


class TestLLMExceptions:
    """测试 LLM 相关异常"""

    def test_llm_error(self):
        """测试 LLM 错误"""
        exc = LLMError("API call failed")
        assert exc.message == "API call failed"
        assert isinstance(exc, BaseAppException)

    def test_llm_error_with_provider(self):
        """测试带提供商信息的 LLM 错误"""
        exc = LLMError("Timeout", provider="openai")
        assert "openai" in str(exc)


class TestGitPlatformExceptions:
    """测试 Git 平台相关异常"""

    def test_git_platform_error(self):
        """测试 Git 平台错误"""
        exc = GitPlatformError("Webhook validation failed")
        assert exc.message == "Webhook validation failed"
        assert isinstance(exc, BaseAppException)

    def test_git_platform_error_with_platform(self):
        """测试带平台信息的错误"""
        exc = GitPlatformError("Invalid token", platform="gitlab")
        assert "gitlab" in str(exc)


class TestOtherExceptions:
    """测试其他异常类"""

    def test_review_error(self):
        """测试审查错误"""
        exc = ReviewError("Review generation failed")
        assert exc.message == "Review generation failed"
        assert isinstance(exc, BaseAppException)

    def test_configuration_error(self):
        """测试配置错误"""
        exc = ConfigurationError("Missing API key")
        assert exc.message == "Missing API key"
        assert isinstance(exc, BaseAppException)

    def test_authentication_error(self):
        """测试认证错误"""
        exc = AuthenticationError("Invalid credentials")
        assert exc.message == "Invalid credentials"
        assert isinstance(exc, BaseAppException)


class TestExceptionChaining:
    """测试异常链"""

    def test_exception_from_original(self):
        """测试从原始异常创建"""
        try:
            raise ValueError("Original error")
        except ValueError as e:
            exc = DatabaseError("Database failed", original_error=e)
            assert exc.message == "Database failed"

    def test_raise_and_catch_custom_exception(self):
        """测试抛出和捕获自定义异常"""
        with pytest.raises(DatabaseError) as exc_info:
            raise DatabaseError("Test error")
        assert str(exc_info.value) == "Test error"
