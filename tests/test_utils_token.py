#!/usr/bin/env python
"""
测试 Token 工具类
"""

from src.utils.token_util import (
    calculate_cost,
    count_tokens,
    estimate_tokens,
    get_model_token_limit,
    truncate_text_by_tokens,
)


class TestTokenEstimation:
    """测试 Token 估算"""

    def test_estimate_empty_string(self):
        """测试空字符串"""
        count = estimate_tokens("")
        assert count == 0

    def test_estimate_simple_text(self):
        """测试简单文本"""
        text = "Hello world"
        count = estimate_tokens(text)
        assert count > 0
        assert count < 20

    def test_estimate_code(self):
        """测试代码"""
        code = """
def hello():
    print("Hello, World!")
    return True
"""
        count = estimate_tokens(code)
        assert count > 0

    def test_estimate_long_text(self):
        """测试长文本"""
        text = "word " * 1000
        count = estimate_tokens(text)
        assert count > 500

    def test_estimate_with_unicode(self):
        """测试 Unicode 字符"""
        text = "测试中文字符 🚀"
        count = estimate_tokens(text)
        assert count > 0


class TestTokenCounting:
    """测试 Token 计数"""

    def test_count_zero_tokens(self):
        """测试零 token"""
        count = count_tokens("")
        assert count == 0

    def test_count_exact_tokens(self):
        """测试精确计数"""
        text = "a" * 100
        count = count_tokens(text)
        assert count == 13

    def test_count_with_line_breaks(self):
        """测试包含换行符"""
        text = "line1\nline2\nline3"
        count = count_tokens(text)
        assert count > 0

    def test_count_with_special_chars(self):
        """测试特殊字符"""
        text = "!@#$%^&*()_+-=[]{}|;':\",./<>?"
        count = count_tokens(text)
        assert count > 0


class TestTokenTruncation:
    """测试 Token 截断"""

    def test_truncate_to_limit(self):
        """测试截断到限制"""
        text = "word " * 1000
        truncated = truncate_text_by_tokens(text, max_tokens=100)

        original_count = count_tokens(text)
        truncated_count = count_tokens(truncated)

        assert truncated_count <= 100
        assert truncated_count < original_count

    def test_truncate_short_text(self):
        """测试截断短文本（不需要截断）"""
        text = "Short text"
        truncated = truncate_text_by_tokens(text, max_tokens=100)

        assert truncated == text

    def test_truncate_with_preserve_boundary(self):
        """测试保留单词边界"""
        text = "This is a sentence. This is another sentence. " * 20
        truncated = truncate_text_by_tokens(text, max_tokens=50)

        assert truncated.rstrip().endswith(".") or truncated.rstrip().endswith("。")

    def test_truncate_empty_string(self):
        """测试截断空字符串"""
        result = truncate_text_by_tokens("", max_tokens=100)
        assert result == ""

    def test_truncate_exact_boundary(self):
        """测试精确边界截断"""
        text = "word " * 1000
        truncated = truncate_text_by_tokens(text, max_tokens=50)

        truncated_count = count_tokens(truncated)
        assert truncated_count == 50


class TestModelTokenLimits:
    """测试模型 Token 限制"""

    def test_get_glm_limit(self):
        """测试 glm-4.7-flash 限制"""
        limit = get_model_token_limit("glm-4.7-flash")
        assert limit > 0

    def test_get_unknown_model_limit(self):
        """测试未知模型限制"""
        limit = get_model_token_limit("unknown-model")
        assert limit == 4096


class TestTokenCostCalculation:
    """测试 Token 成本计算"""

    def test_calculate_glm_cost(self):
        """测试计算 glm-4.7-flash 成本"""
        input_tokens = 1000
        output_tokens = 500
        cost = calculate_cost(input_tokens, output_tokens, model="glm-4.7-flash")

        assert cost == 0

    def test_calculate_zero_tokens(self):
        """测试零 token 成本"""
        cost = calculate_cost(0, 0, model="glm-4.7-flash")
        assert cost == 0

    def test_calculate_large_token_count(self):
        """测试大量 token"""
        cost = calculate_cost(100000, 50000, model="glm-4.7-flash")
        assert cost == 0


class TestTokenEdgeCases:
    """测试边界情况"""

    def test_estimate_multilingual(self):
        """测试多语言混合"""
        text = "Hello 世界 Привет Мир"
        count = estimate_tokens(text)
        assert count > 0

    def test_estimate_code_with_comments(self):
        """测试带注释的代码"""
        code = """
# This is a comment
def function():
    '''Docstring here'''
    pass
"""
        count = estimate_tokens(code)
        assert count > 0

    def test_count_very_long_single_line(self):
        """测试非常长的单行"""
        text = "a" * 100000
        count = count_tokens(text)
        assert count > 0

    def test_truncate_to_zero(self):
        """测试截断到 0"""
        text = "Some text"
        truncated = truncate_text_by_tokens(text, max_tokens=0)
        assert truncated == "" or len(truncated) < len(text)
