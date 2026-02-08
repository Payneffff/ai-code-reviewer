"""
时间格式化工具 - 后端统一使用

提供统一的时间格式化方法，用于：
1. Markdown 报告生成
2. 日志输出
3. 文件命名
4. 其他非 API 响应场景

时区策略：
- 数据库存储：UTC Unix 时间戳（秒）
- 格式化显示：使用服务器系统时区
"""
import time
from datetime import datetime


# 获取系统时区
def _get_system_timezone():
    """
    获取系统时区

    Returns:
        时区对象
    """
    # 使用 datetime.now().astimezone().tzinfo 获取系统时区
    return datetime.now().astimezone().tzinfo


# 系统时区
SYSTEM_TZ = _get_system_timezone()



def format_timestamp(timestamp: int, format_type: str = 'datetime') -> str:
    """
    格式化时间戳

    Args:
        timestamp: Unix 时间戳（秒）
        format_type: 格式类型
            - 'datetime': 完整日期时间 (YYYY-MM-DD HH:MM:SS)
            - 'date': 仅日期 (YYYY-MM-DD)
            - 'time': 仅时间 (HH:MM:SS)
            - 'compact': 紧凑日期时间 (YYYY/MM/DD HH:MM)
            - 'filename': 文件名友好格式 (YYYYMMDD)
            - 'iso': ISO 8601 格式 (YYYY-MM-DDTHH:MM:SSZ)

    Returns:
        str: 格式化后的时间字符串

    Examples:
        >>> format_timestamp(1672531200, 'datetime')
        '2023-01-01 00:00:00'
        >>> format_timestamp(1672531200, 'date')
        '2023-01-01'
        >>> format_timestamp(1672531200, 'filename')
        '20230101'
    """
    if not timestamp or timestamp <= 0:
        return '-'

    try:
        # 使用系统时区
        dt = datetime.fromtimestamp(timestamp, tz=SYSTEM_TZ)

        if format_type == 'datetime':
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        elif format_type == 'date':
            return dt.strftime('%Y-%m-%d')
        elif format_type == 'time':
            return dt.strftime('%H:%M:%S')
        elif format_type == 'compact':
            return dt.strftime('%Y/%m/%d %H:%M')
        elif format_type == 'filename':
            return dt.strftime('%Y%m%d')
        elif format_type == 'iso':
            return dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        else:
            return dt.strftime('%Y-%m-%d %H:%M:%S')
    except (ValueError, OSError) as e:
        return '-'


def get_current_timestamp() -> int:
    """
    获取当前 UTC 时间戳（秒）

    Returns:
        int: 当前 Unix 时间戳（秒）

    Examples:
        >>> get_current_timestamp()
        1672531200
    """
    return int(time.time())


def get_timezone() -> str:
    """
    获取系统时区名称

    Returns:
        str: 时区标识符（如 'Asia/Shanghai', 'UTC'）

    Examples:
        >>> get_timezone()
        'Asia/Shanghai'
    """
    # 返回系统时区的 IANA 名称
    import datetime as dt
    tz = dt.datetime.now(dt.timezone.utc).astimezone().tzinfo
    if hasattr(tz, 'key'):
        return tz.key
    # 如果无法获取 IANA 名称，返回 UTC 偏移量
    offset = dt.datetime.now(tz).utcoffset()
    offset_hours = offset.total_seconds() / 3600
    return f"UTC{offset_hours:+.0f}"


def format_date_range(start_time: int, end_time: int) -> str:
    """
    格式化日期范围

    Args:
        start_time: 开始时间戳（秒）
        end_time: 结束时间戳（秒）

    Returns:
        str: 日期范围字符串，如 "2023-01-01 至 2023-01-31"

    Examples:
        >>> format_date_range(1672531200, 1675209600)
        '2023-01-01 至 2023-01-31'
    """
    start_str = format_timestamp(start_time, 'date')
    end_str = format_timestamp(end_time, 'date')
    return f"{start_str} 至 {end_str}"


def format_relative(timestamp: int) -> str:
    """
    格式化为相对时间（中文）

    Args:
        timestamp: Unix 时间戳（秒）

    Returns:
        str: 相对时间字符串，如 "2小时前"、"3天前"

    Examples:
        >>> format_relative(int(time.time()) - 3600)
        '1小时前'
    """
    if not timestamp or timestamp <= 0:
        return '-'

    now = int(time.time())
    diff = now - timestamp

    if diff < 60:
        return f"{diff}秒前"
    elif diff < 3600:
        minutes = diff // 60
        return f"{minutes}分钟前"
    elif diff < 86400:
        hours = diff // 3600
        return f"{hours}小时前"
    elif diff < 2592000:  # 30天
        days = diff // 86400
        return f"{days}天前"
    elif diff < 31536000:  # 365天
        months = diff // 2592000
        return f"{months}个月前"
    else:
        years = diff // 31536000
        return f"{years}年前"
