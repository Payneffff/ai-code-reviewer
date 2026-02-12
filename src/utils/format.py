"""
格式化工具

提供统一的代码格式化和数据处理工具
"""

import time
from datetime import datetime
from typing import Optional, Union


def format_timestamp(
    timestamp: Optional[int],
    format_str: str = "%Y-%m-%d %H:%M:%S",
    milliseconds: bool = False
) -> str:
    """
    格式化时间戳

    Args:
        timestamp: Unix 时间戳（秒或毫秒）
        format_str: 格式化字符串
        milliseconds: 是否为毫秒级时间戳

    Returns:
        str: 格式化后的时间字符串

    Examples:
        >>> format_timestamp(1640995200)
        '2022-01-01 00:00:00'
        >>> format_timestamp(1640995200000, milliseconds=True)
        '2022-01-01 00:00:00'
    """
    if timestamp is None or timestamp <= 0:
        return "-"

    try:
        # 转换毫秒为秒
        if milliseconds and timestamp > 1e10:
            timestamp = timestamp / 1000

        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime(format_str)
    except (ValueError, OSError, TypeError):
        return "-"


def format_duration(seconds: Union[int, float]) -> str:
    """
    格式化时长

    Args:
        seconds: 时长（秒）

    Returns:
        str: 格式化后的时长字符串

    Examples:
        >>> format_duration(60)
        '1m'
        >>> format_duration(3661)
        '1h 1m'
        >>> format_duration(3665)
        '1h 1m 5s'
    """
    if seconds < 0:
        return f"-{format_duration(abs(seconds))}"

    if seconds == 0:
        return "0s"

    parts = []

    # 小时
    hours = int(seconds // 3600)
    if hours > 0:
        parts.append(f"{hours}h")
        seconds = seconds % 3600

    # 分钟
    minutes = int(seconds // 60)
    if minutes > 0:
        parts.append(f"{minutes}m")
        seconds = seconds % 60

    # 秒
    if seconds > 0 or not parts:
        parts.append(f"{int(seconds)}s")

    return " ".join(parts)


def truncate_text(
    text: str,
    max_length: int = 100,
    suffix: str = "..."
) -> str:
    """
    截断文本

    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        str: 截断后的文本

    Examples:
        >>> truncate_text("Hello World", 5)
        'Hello...'
        >>> truncate_text("Hello", 10)
        'Hello'
    """
    if not text:
        return ""

    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def format_score(score: Union[int, float, None]) -> str:
    """
    格式化分数

    Args:
        score: 分数值

    Returns:
        str: 格式化后的分数

    Examples:
        >>> format_score(85)
        '85'
        >>> format_score(85.67)
        '85.7'
        >>> format_score(None)
        '-'
    """
    if score is None:
        return "-"

    try:
        # 如果是浮点数，保留一位小数
        if isinstance(score, float) and not score.is_integer():
            return f"{score:.1f}"
        return str(int(score))
    except (TypeError, ValueError):
        return "-"


def format_percentage(
    value: Union[int, float, None],
    decimal: bool = False
) -> str:
    """
    格式化百分比

    Args:
        value: 百分比值（0-100 或 0-1）
        decimal: 是否为小数形式（0-1范围）

    Returns:
        str: 格式化后的百分比

    Examples:
        >>> format_percentage(75)
        '75%'
        >>> format_percentage(0.755, decimal=True)
        '75.5%'
        >>> format_percentage(0)
        '0%'
    """
    if value is None:
        return "-"

    try:
        # 如果是小数形式，转换为百分比
        if decimal and 0 <= value <= 1:
            value = value * 100

        # 保留一位小数
        if isinstance(value, float) and not value.is_integer():
            return f"{value:.1f}%"

        return f"{int(value)}%"
    except (TypeError, ValueError):
        return "-"
