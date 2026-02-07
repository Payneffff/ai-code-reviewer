"""
自定义异常类

用于统一管理和处理项目中的各种异常情况
"""

from typing import Optional, Any


class BaseAppException(Exception):
    """应用基础异常类"""

    def __init__(self, message: str, details: Optional[dict] = None):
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

    def __init__(self, platform: str, details: Optional[str] = None):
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

    def __init__(self, reason: str, details: Optional[dict] = None):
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
