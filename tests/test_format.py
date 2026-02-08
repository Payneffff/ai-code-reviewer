"""
格式化工具测试

测试代码格式化和数据处理工具
"""
import pytest
from datetime import datetime

from src.utils.format import (
    format_timestamp,
    format_duration,
    truncate_text,
    format_score,
    format_percentage
)


class TestFormatTimestamp:
    """测试时间戳格式化"""

    def test_format_timestamp_seconds(self):
        """测试秒级时间戳"""
        ts = 1640995200  # 2022-01-01 00:00:00
        result = format_timestamp(ts)
        assert "2022" in result
        assert "01" in result
        assert "01" in result

    def test_format_timestamp_milliseconds(self):
        """测试毫秒级时间戳"""
        ts = 1640995200000  # 2022-01-01 00:00:00 (毫秒)
        result = format_timestamp(ts, milliseconds=True)
        assert "2022" in result

    def test_format_timestamp_custom_format(self):
        """测试自定义格式"""
        ts = 1640995200
        result = format_timestamp(ts, format_str="%Y-%m-%d")
        assert result == "2022-01-01"

    def test_format_timestamp_none(self):
        """测试空值"""
        result = format_timestamp(None)
        assert result == "-" or result == ""


class TestFormatDuration:
    """测试时长格式化"""

    def test_format_duration_seconds(self):
        """测试秒数格式化"""
        assert format_duration(60) == "1m"
        assert format_duration(3600) == "1h"
        assert format_duration(3661) == "1h 1m"

    def test_format_duration_zero(self):
        """测试零时长"""
        assert format_duration(0) == "0s"

    def test_format_duration_negative(self):
        """测试负时长"""
        result = format_duration(-10)
        assert "-" in result or "0s" in result


class TestTruncateText:
    """测试文本截断"""

    def test_truncate_short_text(self):
        """测试短文本（无需截断）"""
        text = "Hello"
        result = truncate_text(text, max_length=10)
        assert result == "Hello"

    def test_truncate_long_text(self):
        """测试长文本（需要截断）"""
        text = "This is a very long text that should be truncated"
        result = truncate_text(text, max_length=20)
        assert len(result) <= 23  # 20 + "..."
        assert "..." in result

    def test_truncate_custom_suffix(self):
        """测试自定义后缀"""
        text = "This is a very long text"
        result = truncate_text(text, max_length=10, suffix=">>")
        assert ">>" in result

    def test_truncate_empty_text(self):
        """测试空文本"""
        result = truncate_text("", max_length=10)
        assert result == ""


class TestFormatScore:
    """测试分数格式化"""

    def test_format_score_integer(self):
        """测试整数分数"""
        assert format_score(85) == "85"
        assert format_score(100) == "100"

    def test_format_score_float(self):
        """测试浮点数分数"""
        assert format_score(85.6) == "85.6"
        assert format_score(85.67) == "85.7"  # 保留一位小数

    def test_format_score_none(self):
        """测试空分数"""
        result = format_score(None)
        assert result == "-" or result == "N/A"

    def test_format_score_invalid(self):
        """测试无效分数"""
        result = format_score("invalid")
        assert result == "-" or result == "N/A"


class TestFormatPercentage:
    """测试百分比格式化"""

    def test_format_percentage_integer(self):
        """测试整数百分比"""
        assert format_percentage(75) == "75%"

    def test_format_percentage_float(self):
        """测试浮点数百分比"""
        assert format_percentage(75.5) == "75.5%"

    def test_format_percentage_decimal(self):
        """测试小数（0-1范围）"""
        assert format_percentage(0.755, decimal=True) == "75.5%"

    def test_format_percentage_zero(self):
        """测试零百分比"""
        assert format_percentage(0) == "0%"

    def test_format_percentage_negative(self):
        """测试负百分比"""
        result = format_percentage(-10)
        assert "-" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
