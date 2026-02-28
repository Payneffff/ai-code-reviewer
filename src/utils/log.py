"""
Structured Logging System
结构化日志系统 - 支持开发/生产环境区分、日志轮转、JSON格式输出

特性：
- 结构化日志格式（JSON），包含时间戳、日志级别、模块名称、用户ID、请求ID等
- 日志轮转机制，避免单个日志文件过大
- 区分开发环境与生产环境的日志输出策略
- 支持敏感信息脱敏
"""

import json
import logging
import os
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Callable

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)


def get_request_id() -> str | None:
    return request_id_var.get()


def set_request_id(request_id: str | None) -> None:
    request_id_var.set(request_id)


def get_user_id() -> str | None:
    return user_id_var.get()


def set_user_id(user_id: str | None) -> None:
    user_id_var.set(user_id)


class StructuredLogFormatter(logging.Formatter):
    """结构化日志格式化器 - JSON 格式"""

    SENSITIVE_FIELDS = {"password", "token", "secret", "key", "authorization", "credential"}

    def __init__(self, include_extra: bool = True, mask_sensitive: bool = True):
        super().__init__()
        self.include_extra = include_extra
        self.mask_sensitive = mask_sensitive

    def _mask_sensitive(self, data: Any) -> Any:
        if isinstance(data, dict):
            masked = {}
            for key, value in data.items():
                if key.lower() in self.SENSITIVE_FIELDS:
                    masked[key] = "***MASKED***"
                else:
                    masked[key] = self._mask_sensitive(value)
            return masked
        elif isinstance(data, list):
            return [self._mask_sensitive(item) for item in data]
        return data

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
        }

        request_id = get_request_id()
        if request_id:
            log_data["request_id"] = request_id

        user_id = get_user_id()
        if user_id:
            log_data["user_id"] = user_id

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if self.include_extra and hasattr(record, "extra_data"):
            extra = record.extra_data
            if self.mask_sensitive:
                extra = self._mask_sensitive(extra)
            log_data["extra"] = extra

        return json.dumps(log_data, ensure_ascii=False)


class DevLogFormatter(logging.Formatter):
    """开发环境日志格式化器 - 彩色可读格式"""

    LEVEL_COLORS = {
        "DEBUG": "\033[36m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[35m",
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.LEVEL_COLORS.get(record.levelname, "")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        request_id = get_request_id()
        user_id = get_user_id()

        context_parts = []
        if request_id:
            context_parts.append(f"req={request_id[:8]}")
        if user_id:
            context_parts.append(f"user={user_id}")
        context = f" [{', '.join(context_parts)}]" if context_parts else ""

        base_msg = f"{timestamp} {color}{record.levelname:8}{self.RESET} {record.module}:{record.funcName}:{record.lineno}{context} - {record.getMessage()}"

        if record.exc_info:
            base_msg += f"\n{self.formatException(record.exc_info)}"

        return base_msg


class StructuredLogger(logging.Logger):
    """结构化日志记录器"""

    def _log_with_extra(
        self,
        level: int,
        msg: str,
        args: tuple,
        exc_info=None,
        extra_data: dict | None = None,
        **kwargs,
    ):
        if extra_data:
            extra = kwargs.get("extra", {})
            extra["extra_data"] = extra_data
            kwargs["extra"] = extra
        super()._log(level, msg, args, exc_info=exc_info, **kwargs)

    def info_with_data(self, msg: str, data: dict | None = None, **kwargs):
        self._log_with_extra(logging.INFO, msg, (), extra_data=data, **kwargs)

    def warning_with_data(self, msg: str, data: dict | None = None, **kwargs):
        self._log_with_extra(logging.WARNING, msg, (), extra_data=data, **kwargs)

    def error_with_data(self, msg: str, data: dict | None = None, exc_info=False, **kwargs):
        self._log_with_extra(logging.ERROR, msg, (), exc_info=exc_info, extra_data=data, **kwargs)

    def debug_with_data(self, msg: str, data: dict | None = None, **kwargs):
        self._log_with_extra(logging.DEBUG, msg, (), extra_data=data, **kwargs)


def get_log_level() -> int:
    env_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    return level_map.get(env_level, logging.INFO)


def is_production() -> bool:
    return os.environ.get("ENVIRONMENT", "development").lower() == "production"


def setup_logging() -> StructuredLogger:
    logging.setLoggerClass(StructuredLogger)

    log_file = os.environ.get("LOG_FILE", "logs/app.log")
    if "log/app.log" in log_file and "logs/app.log" not in log_file:
        log_file = log_file.replace("log/app.log", "logs/app.log")

    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    log_level = get_log_level()
    production = is_production()

    log_max_bytes = int(os.environ.get("LOG_MAX_BYTES", 10 * 1024 * 1024))
    log_backup_count = int(os.environ.get("LOG_BACKUP_COUNT", 5))

    logger = logging.getLogger("ai_code_reviewer")
    logger.setLevel(log_level)
    logger.handlers.clear()

    file_handler = RotatingFileHandler(
        filename=log_file,
        mode="a",
        maxBytes=log_max_bytes,
        backupCount=log_backup_count,
        encoding="utf-8",
    )

    if production:
        file_handler.setFormatter(StructuredLogFormatter())
    else:
        file_handler.setFormatter(StructuredLogFormatter())

    file_handler.setLevel(log_level)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)

    if production:
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(StructuredLogFormatter())
    else:
        console_handler.setLevel(log_level)
        console_handler.setFormatter(DevLogFormatter())

    logger.addHandler(console_handler)

    return logger


def get_logger(name: str | None = None) -> StructuredLogger:
    logger_name = f"ai_code_reviewer.{name}" if name else "ai_code_reviewer"
    return logging.getLogger(logger_name)


logger = setup_logging()


class LogContext:
    """日志上下文管理器"""

    def __init__(self, request_id: str | None = None, user_id: str | None = None):
        self.request_id = request_id
        self.user_id = user_id
        self._old_request_id = None
        self._old_user_id = None

    def __enter__(self):
        if self.request_id is not None:
            self._old_request_id = get_request_id()
            set_request_id(self.request_id)
        if self.user_id is not None:
            self._old_user_id = get_user_id()
            set_user_id(self.user_id)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._old_request_id is not None:
            set_request_id(self._old_request_id)
        elif self.request_id is not None:
            set_request_id(None)

        if self._old_user_id is not None:
            set_user_id(self._old_user_id)
        elif self.user_id is not None:
            set_user_id(None)

        return False


def log_operation(operation: str, include_timing: bool = True):
    """日志装饰器 - 记录操作开始和结束"""

    def decorator(func):
        import functools
        import time

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            logger.debug(f"[{operation}] 开始执行")
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                if include_timing:
                    logger.debug(
                        f"[{operation}] 执行完成", extra={"extra_data": {"duration_ms": round(duration * 1000, 2)}}
                    )
                else:
                    logger.debug(f"[{operation}] 执行完成")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"[{operation}] 执行失败: {e}",
                    exc_info=True,
                    extra={"extra_data": {"duration_ms": round(duration * 1000, 2), "error_type": type(e).__name__}},
                )
                raise

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            logger.debug(f"[{operation}] 开始执行")
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                if include_timing:
                    logger.debug(
                        f"[{operation}] 执行完成", extra={"extra_data": {"duration_ms": round(duration * 1000, 2)}}
                    )
                else:
                    logger.debug(f"[{operation}] 执行完成")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"[{operation}] 执行失败: {e}",
                    exc_info=True,
                    extra={"extra_data": {"duration_ms": round(duration * 1000, 2), "error_type": type(e).__name__}},
                )
                raise

        import asyncio

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def log_errors(context_builder: Callable[..., dict[str, Any]] | None = None):
    """错误捕获装饰器 - 自动记录异常时的完整上下文

    Args:
        context_builder: 可选函数，用于从函数参数提取上下文信息
                        函数签名: context_builder(*args, **kwargs) -> dict

    Example:
        def build_mr_context(self, webhook_data: dict, *args, **kwargs):
            return {
                "project_id": webhook_data.get("project_id"),
                "mr_iid": webhook_data.get("object_attributes", {}).get("iid"),
            }

        @log_errors(context_builder=build_mr_context)
        def process_webhook(self, webhook_data: dict):
            ...
    """

    def decorator(func):
        import functools

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                # 构建错误上下文
                error_context = {
                    "function": func.__name__,
                    "module": func.__module__,
                    "error_type": type(e).__name__,
                }

                # 如果提供了 context_builder，提取额外上下文
                if context_builder:
                    try:
                        extracted = context_builder(*args, **kwargs)
                        if extracted:
                            error_context.update(extracted)
                    except Exception:
                        pass  # 避免上下文提取本身出错

                logger.error(
                    f"{func.__name__} 执行失败: {e}",
                    exc_info=True,  # 记录完整堆栈
                    extra={"extra_data": error_context}
                )
                raise

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # 构建错误上下文
                error_context = {
                    "function": func.__name__,
                    "module": func.__module__,
                    "error_type": type(e).__name__,
                }

                # 如果提供了 context_builder，提取额外上下文
                if context_builder:
                    try:
                        extracted = context_builder(*args, **kwargs)
                        if extracted:
                            error_context.update(extracted)
                    except Exception:
                        pass  # 避免上下文提取本身出错

                logger.error(
                    f"{func.__name__} 执行失败: {e}",
                    exc_info=True,  # 记录完整堆栈
                    extra={"extra_data": error_context}
                )
                raise

        import asyncio

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
