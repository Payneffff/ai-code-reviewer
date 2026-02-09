"""
应用错误码定义

定义项目中所有错误码，与 api_exception 库集成
"""
from api_exception import BaseExceptionCode


class AppErrorCode(BaseExceptionCode):
    """应用错误码基类"""

    def __new__(cls, error_code: str, message: str, description: str = ""):
        """创建错误码实例

        Args:
            error_code: 错误码（唯一标识符）
            message: 用户友好的错误描述
            description: 详细描述（可选）
        """
        return super().__new__(
            cls,
            error_code=error_code,
            message=message,
            description=description
        )


# ==================== 通用错误 (1000-1999) ====================
class UnknownError(AppErrorCode):
    """未知错误"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="UNKNOWN_ERROR",
            message="未知错误",
            description="发生了未预期的错误"
        )


class InvalidRequest(AppErrorCode):
    """请求参数无效"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="INVALID_REQUEST",
            message="请求参数无效",
            description="提供的请求参数不符合要求"
        )


# ==================== 认证错误 (2000-2999) ====================
class Unauthorized(AppErrorCode):
    """未授权"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="UNAUTHORIZED",
            message="未授权，请登录",
            description="用户未登录或 Token 无效"
        )


class InvalidCredentials(AppErrorCode):
    """用户名或密码错误"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="INVALID_CREDENTIALS",
            message="用户名或密码错误",
            description="提供的认证凭据无效"
        )


class TokenExpired(AppErrorCode):
    """Token 已过期"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="TOKEN_EXPIRED",
            message="Token 已过期",
            description="认证令牌已过期，请重新登录"
        )


class TokenInvalid(AppErrorCode):
    """Token 无效"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="TOKEN_INVALID",
            message="Token 无效",
            description="提供的认证令牌无效"
        )


class PermissionDenied(AppErrorCode):
    """权限不足"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="PERMISSION_DENIED",
            message="权限不足",
            description="当前用户没有执行此操作的权限"
        )


# ==================== 资源错误 (3000-3999) ====================
class NotFound(AppErrorCode):
    """资源不存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="NOT_FOUND",
            message="资源不存在",
            description="请求的资源未找到"
        )


class ProjectNotFound(AppErrorCode):
    """项目不存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="PROJECT_NOT_FOUND",
            message="项目不存在",
            description="指定的项目未找到"
        )


class UserNotFound(AppErrorCode):
    """用户不存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="USER_NOT_FOUND",
            message="用户不存在",
            description="指定的用户未找到"
        )


class SessionNotFound(AppErrorCode):
    """会话不存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="SESSION_NOT_FOUND",
            message="会话不存在",
            description="指定的会话未找到或已过期"
        )


class ReviewNotFound(AppErrorCode):
    """审查记录不存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="REVIEW_NOT_FOUND",
            message="审查记录不存在",
            description="指定的审查记录未找到"
        )


class IssueNotFound(AppErrorCode):
    """问题不存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="ISSUE_NOT_FOUND",
            message="问题不存在",
            description="指定的问题未找到"
        )


# ==================== 数据库错误 (4000-4999) ====================
class DatabaseError(AppErrorCode):
    """数据库操作失败"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="DATABASE_ERROR",
            message="数据库操作失败",
            description="数据库操作时发生错误"
        )


class DuplicateRecord(AppErrorCode):
    """记录已存在"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="DUPLICATE_RECORD",
            message="记录已存在",
            description="尝试创建重复的记录"
        )


class DatabaseConnectionError(AppErrorCode):
    """数据库连接失败"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="DATABASE_CONNECTION_ERROR",
            message="数据库连接失败",
            description="无法连接到数据库服务器"
        )


# ==================== 业务逻辑错误 (5000-5999) ====================
class ReviewFailed(AppErrorCode):
    """代码审查失败"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="REVIEW_FAILED",
            message="代码审查失败",
            description="代码审查过程中发生错误"
        )


class LLMError(AppErrorCode):
    """LLM 调用失败"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="LLM_ERROR",
            message="LLM 调用失败",
            description="大语言模型调用时发生错误"
        )


class LLMTimeout(AppErrorCode):
    """LLM 请求超时"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="LLM_TIMEOUT",
            message="LLM 请求超时",
            description="大语言模型响应超时"
        )


class LLMQuotaExceeded(AppErrorCode):
    """LLM 配额已用完"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="LLM_QUOTA_EXCEEDED",
            message="LLM 配额已用完",
            description="大语言模型使用配额已耗尽"
        )


class WebhookError(AppErrorCode):
    """Webhook 处理失败"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="WEBHOOK_ERROR",
            message="Webhook 处理失败",
            description="处理 Webhook 请求时发生错误"
        )


class InvalidDiffFormat(AppErrorCode):
    """无效的 Diff 格式"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="INVALID_DIFF_FORMAT",
            message="无效的 Diff 格式",
            description="提供的代码差异格式不正确"
        )


class ReviewGenerationFailed(AppErrorCode):
    """审查生成失败"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="REVIEW_GENERATION_FAILED",
            message="审查生成失败",
            description="无法生成代码审查结果"
        )


# ==================== 配置错误 (6000-6999) ====================
class ConfigError(AppErrorCode):
    """配置错误"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="CONFIG_ERROR",
            message="配置错误",
            description="系统配置不正确"
        )


class LLMNotConfigured(AppErrorCode):
    """LLM 未配置"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="LLM_NOT_CONFIGURED",
            message="LLM 未配置",
            description="大语言模型未正确配置"
        )


class GitPlatformNotConfigured(AppErrorCode):
    """Git 平台未配置"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="GIT_PLATFORM_NOT_CONFIGURED",
            message="Git 平台未配置",
            description="Git 平台未正确配置"
        )


class MissingRequiredConfig(AppErrorCode):
    """缺少必要的配置项"""
    def __new__(cls):
        return super().__new__(
            cls,
            error_code="MISSING_REQUIRED_CONFIG",
            message="缺少必要的配置项",
            description="缺少必需的配置参数"
        )
