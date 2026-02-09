"""
自定义异常类

用于统一管理和处理项目中的各种异常情况
"""

from typing import Any


class BaseAppException(Exception):
    """应用基础异常类"""

    def __init__(self, message: str, details: dict | None = None):
        """
        初始化异常

        Args:
            message: 错误消息
            details: 错误详情（可选）
        """
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            "error": self.__class__.__name__,
            "message": self.message,
            "details": self.details
        }

    def to_api_exception(self):
        """转换为 APIException

        将自定义异常转换为 APIException，以便使用全局异常处理器

        Returns:
            APIException 实例
        """
        from api_exception import APIException

        from src.utils.error_codes import AppErrorCode, InvalidRequest, NotFound, Unauthorized, UnknownError

        # 异常类型到错误码类的映射表
        error_map = {
            RecordNotFoundError: NotFound,
            ValidationError: InvalidRequest,
            AuthenticationError: Unauthorized,
            DatabaseError: AppErrorCode.DATABASE_ERROR,
            DatabaseConnectionError: AppErrorCode.DATABASE_CONNECTION_ERROR,
            DuplicateRecordError: AppErrorCode.DUPLICATE_RECORD,
            LLMError: AppErrorCode.LLM_ERROR,
            LLMTimeoutError: AppErrorCode.LLM_TIMEOUT,
            LLMQuotaExceededError: AppErrorCode.LLM_QUOTA_EXCEEDED,
            ReviewError: AppErrorCode.REVIEW_FAILED,
            ReviewGenerationError: AppErrorCode.REVIEW_GENERATION_FAILED,
            InvalidDiffError: AppErrorCode.INVALID_DIFF_FORMAT,
            WebhookError: AppErrorCode.WEBHOOK_ERROR,
            ConfigurationError: AppErrorCode.CONFIG_ERROR,
            FileOperationError: UnknownError,
        }

        # 根据异常类型获取对应的错误码类
        error_code_class = error_map.get(type(self), UnknownError)

        # 如果是类则实例化，如果已经是 AppErrorCode 则直接使用
        error_code = error_code_class() if isinstance(error_code_class, type) else error_code_class

        return APIException(
            error_code=error_code,
            http_status_code=self._get_http_status()
        )

    def _get_http_status(self) -> int:
        """获取 HTTP 状态码

        根据异常类型返回对应的 HTTP 状态码

        Returns:
            HTTP 状态码
        """
        # 异常类型到 HTTP 状态码的映射表
        status_map = {
            RecordNotFoundError: 404,
            ValidationError: 400,
            AuthenticationError: 401,
            DatabaseError: 500,
            DatabaseConnectionError: 503,
            DuplicateRecordError: 409,
            LLMError: 500,
            LLMTimeoutError: 504,
            LLMQuotaExceededError: 429,
            ReviewError: 500,
            ReviewGenerationError: 500,
            InvalidDiffError: 400,
            WebhookError: 500,
            ConfigurationError: 500,
            FileOperationError: 500,
        }
        return status_map.get(type(self), 500)


# ==================== 数据库相关异常 ====================

class DatabaseError(BaseAppException):
    """数据库操作异常"""
    pass


class DatabaseConnectionError(DatabaseError):
    """数据库连接异常"""
    pass


class RecordNotFoundError(DatabaseError):
    """记录未找到异常"""

    def __init__(self, resource: str, identifier: Any):
        """
        初始化记录未找到异常

        Args:
            resource: 资源类型（如 'User', 'Project'）
            identifier: 资源标识符
        """
        super().__init__(
            message=f"{resource} not found: {identifier}",
            details={"resource": resource, "identifier": str(identifier)}
        )


class DuplicateRecordError(DatabaseError):
    """重复记录异常"""

    def __init__(self, resource: str, field: str, value: Any):
        """
        初始化重复记录异常

        Args:
            resource: 资源类型
            field: 字段名
            value: 字段值
        """
        super().__init__(
            message=f"{resource} with {field}='{value}' already exists",
            details={"resource": resource, "field": field, "value": str(value)}
        )


# ==================== Git 平台相关异常 ====================

class GitPlatformError(BaseAppException):
    """Git 平台操作异常"""
    pass


class WebhookError(GitPlatformError):
    """Webhook 处理异常"""
    pass


class AuthenticationError(GitPlatformError):
    """认证异常"""

    def __init__(self, platform: str, details: str | None = None):
        """
        初始化认证异常

        Args:
            platform: 平台名称（如 'GitLab', 'GitHub'）
            details: 详细信息
        """
        message = f"{platform} authentication failed"
        if details:
            message += f": {details}"
        super().__init__(message=message, details={"platform": platform})


# ==================== LLM 相关异常 ====================

class LLMError(BaseAppException):
    """LLM 调用异常"""
    pass


class LLMTimeoutError(LLMError):
    """LLM 超时异常"""

    def __init__(self, provider: str, timeout: int):
        """
        初始化超时异常

        Args:
            provider: LLM 提供商
            timeout: 超时时间（秒）
        """
        super().__init__(
            message=f"{provider} request timeout after {timeout}s",
            details={"provider": provider, "timeout": timeout}
        )


class LLMQuotaExceededError(LLMError):
    """LLM 配额超限异常"""

    def __init__(self, provider: str):
        super().__init__(
            message=f"{provider} quota exceeded",
            details={"provider": provider}
        )


# ==================== 审查相关异常 ====================

class ReviewError(BaseAppException):
    """代码审查异常"""
    pass


class ReviewGenerationError(ReviewError):
    """审查生成异常"""

    def __init__(self, reason: str, details: dict | None = None):
        super().__init__(
            message=f"Failed to generate review: {reason}",
            details=details or {}
        )


class InvalidDiffError(ReviewError):
    """无效的 Diff 异常"""

    def __init__(self, reason: str = "Invalid diff format"):
        super().__init__(message=reason)


# ==================== 配置相关异常 ====================

class ConfigurationError(BaseAppException):
    """配置异常"""

    def __init__(self, config_key: str, reason: str = ""):
        """
        初始化配置异常

        Args:
            config_key: 配置键
            reason: 原因
        """
        message = f"Invalid configuration: {config_key}"
        if reason:
            message += f" - {reason}"
        super().__init__(
            message=message,
            details={"config_key": config_key}
        )


# ==================== 文件相关异常 ====================

class FileOperationError(BaseAppException):
    """文件操作异常"""

    def __init__(self, operation: str, file_path: str, reason: str = ""):
        """
        初始化文件操作异常

        Args:
            operation: 操作类型（如 'read', 'write'）
            file_path: 文件路径
            reason: 原因
        """
        message = f"Failed to {operation} file: {file_path}"
        if reason:
            message += f" - {reason}"
        super().__init__(
            message=message,
            details={"operation": operation, "file_path": file_path}
        )


# ==================== 验证相关异常 ====================

class ValidationError(BaseAppException):
    """数据验证异常"""

    def __init__(self, field: str, value: Any, reason: str = ""):
        """
        初始化验证异常

        Args:
            field: 字段名
            value: 字段值
            reason: 原因
        """
        message = f"Validation failed for field '{field}'"
        if reason:
            message += f": {reason}"
        super().__init__(
            message=message,
            details={"field": field, "value": str(value)}
        )
