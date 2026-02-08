"""
统一异常处理工具

提供标准化的异常处理和 HTTP 响应映射
"""
from typing import Optional
from fastapi import HTTPException, status

from src.utils.exceptions import (
    DatabaseError,
    RecordNotFoundError,
    ValidationError,
    AuthenticationError,
    GitPlatformError,
    LLMError,
    ReviewError,
    ConfigurationError,
    FileOperationError
)
from src.utils.log import logger


def handle_exception(error: Exception, context: str = "") -> HTTPException:
    """
    将自定义异常转换为 HTTPException

    Args:
        error: 捕获的异常
        context: 上下文信息（如操作名称）

    Returns:
        HTTPException: 映射后的 HTTP 异常
    """
    context_msg = f"({context})" if context else ""

    # 数据库相关异常
    if isinstance(error, RecordNotFoundError):
        logger.warning(f"资源未找到{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error.message
        )

    if isinstance(error, ValidationError):
        logger.warning(f"数据验证失败{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error.message
        )

    if isinstance(error, DatabaseError):
        logger.error(f"数据库错误{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"数据库操作失败: {error.message}"
        )

    # 认证相关异常
    if isinstance(error, AuthenticationError):
        logger.warning(f"认证失败{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error.message
        )

    # Git 平台相关异常
    if isinstance(error, GitPlatformError):
        logger.error(f"Git平台错误{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Git平台操作失败: {error.message}"
        )

    # LLM 相关异常
    if isinstance(error, LLMError):
        logger.error(f"LLM错误{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"代码审查失败: {error.message}"
        )

    # 审查相关异常
    if isinstance(error, ReviewError):
        logger.error(f"审查错误{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"代码审查失败: {error.message}"
        )

    # 配置相关异常
    if isinstance(error, ConfigurationError):
        logger.error(f"配置错误{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"系统配置错误: {error.message}"
        )

    # 文件操作异常
    if isinstance(error, FileOperationError):
        logger.error(f"文件操作错误{context_msg}: {error.message}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文件操作失败: {error.message}"
        )

    # 未知异常
    logger.error(f"未知错误{context_msg}: {str(error)}")
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="内部服务错误"
    )


def safe_execute(func, *args, context: str = "", **kwargs):
    """
    安全执行函数，自动处理异常

    Args:
        func: 要执行的函数
        *args: 位置参数
        context: 上下文信息
        **kwargs: 关键字参数

    Returns:
        函数执行结果

    Raises:
        HTTPException: 转换后的 HTTP 异常
    """
    try:
        return func(*args, **kwargs)
    except HTTPException:
        raise
    except Exception as e:
        raise handle_exception(e, context)
