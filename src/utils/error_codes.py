"""
应用错误码定义

定义项目中所有错误码，与 api_exception 库集成
"""

from api_exception import BaseExceptionCode


class AppErrorCode:
    """应用错误码聚合类"""

    DATABASE_ERROR = ("DATABASE_ERROR", "数据库操作失败", "数据库操作时发生错误", "", "")
    DATABASE_CONNECTION_ERROR = ("DATABASE_CONNECTION_ERROR", "数据库连接失败", "无法连接到数据库服务器", "", "")
    DUPLICATE_RECORD = ("DUPLICATE_RECORD", "记录已存在", "尝试创建重复的记录", "", "")
    LLM_ERROR = ("LLM_ERROR", "LLM 调用失败", "大语言模型调用时发生错误", "", "")
    LLM_TIMEOUT = ("LLM_TIMEOUT", "LLM 请求超时", "大语言模型响应超时", "", "")
    LLM_QUOTA_EXCEEDED = ("LLM_QUOTA_EXCEEDED", "LLM 配额已用完", "大语言模型使用配额已耗尽", "", "")
    REVIEW_FAILED = ("REVIEW_FAILED", "代码审查失败", "代码审查过程中发生错误", "", "")
    REVIEW_GENERATION_FAILED = ("REVIEW_GENERATION_FAILED", "审查生成失败", "无法生成代码审查结果", "", "")
    INVALID_DIFF_FORMAT = ("INVALID_DIFF_FORMAT", "无效的 Diff 格式", "提供的代码差异格式不正确", "", "")
    WEBHOOK_ERROR = ("WEBHOOK_ERROR", "Webhook 处理失败", "处理 Webhook 请求时发生错误", "", "")
    CONFIG_ERROR = ("CONFIG_ERROR", "配置错误", "系统配置不正确", "", "")


# ==================== 通用错误 (1000-1999) ====================
class UnknownError(BaseExceptionCode):
    """未知错误"""

    UNKNOWN_ERROR = ("UNKNOWN_ERROR", "未知错误", "发生了未预期的错误", "", "")


class InvalidRequest(BaseExceptionCode):
    """请求参数无效"""

    INVALID_REQUEST = ("INVALID_REQUEST", "请求参数无效", "提供的请求参数不符合要求", "", "")


# ==================== 认证错误 (2000-2999) ====================
class Unauthorized(BaseExceptionCode):
    """未授权"""

    UNAUTHORIZED = ("UNAUTHORIZED", "未授权，请登录", "用户未登录或 Token 无效", "", "")


class InvalidCredentials(BaseExceptionCode):
    """用户名或密码错误"""

    INVALID_CREDENTIALS = ("INVALID_CREDENTIALS", "用户名或密码错误", "提供的认证凭据无效", "", "")


class TokenExpired(BaseExceptionCode):
    """Token 已过期"""

    TOKEN_EXPIRED = ("TOKEN_EXPIRED", "Token 已过期", "认证令牌已过期，请重新登录", "", "")


class TokenInvalid(BaseExceptionCode):
    """Token 无效"""

    TOKEN_INVALID = ("TOKEN_INVALID", "Token 无效", "提供的认证令牌无效", "", "")


class PermissionDenied(BaseExceptionCode):
    """权限不足"""

    PERMISSION_DENIED = ("PERMISSION_DENIED", "权限不足", "当前用户没有执行此操作的权限", "", "")


# ==================== 资源错误 (3000-3999) ====================
class NotFound(BaseExceptionCode):
    """资源不存在"""

    NOT_FOUND = ("NOT_FOUND", "资源不存在", "请求的资源未找到", "", "")


class ProjectNotFound(BaseExceptionCode):
    """项目不存在"""

    PROJECT_NOT_FOUND = ("PROJECT_NOT_FOUND", "项目不存在", "指定的项目未找到", "", "")


class UserNotFound(BaseExceptionCode):
    """用户不存在"""

    USER_NOT_FOUND = ("USER_NOT_FOUND", "用户不存在", "指定的用户未找到", "", "")


class SessionNotFound(BaseExceptionCode):
    """会话不存在"""

    SESSION_NOT_FOUND = ("SESSION_NOT_FOUND", "会话不存在", "指定的会话未找到或已过期", "", "")


class ReviewNotFound(BaseExceptionCode):
    """审查记录不存在"""

    REVIEW_NOT_FOUND = ("REVIEW_NOT_FOUND", "审查记录不存在", "指定的审查记录未找到", "", "")


class IssueNotFound(BaseExceptionCode):
    """问题不存在"""

    ISSUE_NOT_FOUND = ("ISSUE_NOT_FOUND", "问题不存在", "指定的问题未找到", "", "")


# ==================== 数据库错误 (4000-4999) ====================
class DatabaseError(BaseExceptionCode):
    """数据库操作失败"""

    DATABASE_ERROR = ("DATABASE_ERROR", "数据库操作失败", "数据库操作时发生错误", "", "")


class DuplicateRecord(BaseExceptionCode):
    """记录已存在"""

    DUPLICATE_RECORD = ("DUPLICATE_RECORD", "记录已存在", "尝试创建重复的记录", "", "")


class DatabaseConnectionError(BaseExceptionCode):
    """数据库连接失败"""

    DATABASE_CONNECTION_ERROR = ("DATABASE_CONNECTION_ERROR", "数据库连接失败", "无法连接到数据库服务器", "", "")


# ==================== 业务逻辑错误 (5000-5999) ====================
class ReviewFailed(BaseExceptionCode):
    """代码审查失败"""

    REVIEW_FAILED = ("REVIEW_FAILED", "代码审查失败", "代码审查过程中发生错误", "", "")


class LLMError(BaseExceptionCode):
    """LLM 调用失败"""

    LLM_ERROR = ("LLM_ERROR", "LLM 调用失败", "大语言模型调用时发生错误", "", "")


class LLMTimeout(BaseExceptionCode):
    """LLM 请求超时"""

    LLM_TIMEOUT = ("LLM_TIMEOUT", "LLM 请求超时", "大语言模型响应超时", "", "")


class LLMQuotaExceeded(BaseExceptionCode):
    """LLM 配额已用完"""

    LLM_QUOTA_EXCEEDED = ("LLM_QUOTA_EXCEEDED", "LLM 配额已用完", "大语言模型使用配额已耗尽", "", "")


class WebhookError(BaseExceptionCode):
    """Webhook 处理失败"""

    WEBHOOK_ERROR = ("WEBHOOK_ERROR", "Webhook 处理失败", "处理 Webhook 请求时发生错误", "", "")


class InvalidDiffFormat(BaseExceptionCode):
    """无效的 Diff 格式"""

    INVALID_DIFF_FORMAT = ("INVALID_DIFF_FORMAT", "无效的 Diff 格式", "提供的代码差异格式不正确", "", "")


class ReviewGenerationFailed(BaseExceptionCode):
    """审查生成失败"""

    REVIEW_GENERATION_FAILED = ("REVIEW_GENERATION_FAILED", "审查生成失败", "无法生成代码审查结果", "", "")


# ==================== 配置错误 (6000-6999) ====================
class ConfigError(BaseExceptionCode):
    """配置错误"""

    CONFIG_ERROR = ("CONFIG_ERROR", "配置错误", "系统配置不正确", "", "")


class LLMNotConfigured(BaseExceptionCode):
    """LLM 未配置"""

    LLM_NOT_CONFIGURED = ("LLM_NOT_CONFIGURED", "LLM 未配置", "大语言模型未正确配置", "", "")


class GitPlatformNotConfigured(BaseExceptionCode):
    """Git 平台未配置"""

    GIT_PLATFORM_NOT_CONFIGURED = ("GIT_PLATFORM_NOT_CONFIGURED", "Git 平台未配置", "Git 平台未正确配置", "", "")


class MissingRequiredConfig(BaseExceptionCode):
    """缺少必要的配置项"""

    MISSING_REQUIRED_CONFIG = ("MISSING_REQUIRED_CONFIG", "缺少必要的配置项", "缺少必需的配置参数", "", "")
