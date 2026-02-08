#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 Token 工具类
"""

import pytest
from src.utils.token_util import (
    estimate_tokens,
    count_tokens,
    truncate_to_tokens,
    get_model_token_limit,
    calculate_cost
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
        assert count < 20  # 合理范围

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
        # 英文大约 4 字符 = 1 token
        text = "a" * 100
        count = count_tokens(text)
        assert 20 <= count <= 30  # 合理估算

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
        text = "word " * 1000  # 约 2000 tokens
        truncated = truncate_to_tokens(text, max_tokens=100)

        original_count = estimate_tokens(text)
        truncated_count = estimate_tokens(truncated)

        assert truncated_count <= 110  # 允许少量超出
        assert truncated_count < original_count

    def test_truncate_short_text(self):
        """测试截断短文本（不需要截断）"""
        text = "Short text"
        truncated = truncate_to_tokens(text, max_tokens=100)

        assert truncated == text

    def test_truncate_with_preserve_boundary(self):
        """测试保留单词边界"""
        text = "This is a sentence. This is another sentence. " * 20
        truncated = truncate_to_tokens(text, max_tokens=50)

        # 应该在句子边界截断
        assert truncated.rstrip().endswith('.') or truncated.rstrip().endswith('。')

    def test_truncate_empty_string(self):
        """测试截断空字符串"""
        result = truncate_to_tokens("", max_tokens=100)
        assert result == ""

    def test_truncate_with_suffix(self):
        """测试带后缀的截断"""
        text = "word " * 1000
        truncated = truncate_to_tokens(text, max_tokens=50, suffix="...")

        assert truncated.endswith("...")
        estimate_count = estimate_tokens(truncated)
        assert estimate_count <= 60  # 包含后缀


class TestModelTokenLimits:
    """测试模型 Token 限制"""

    def test_get_gpt4_limit(self):
        """测试 GPT-4 限制"""
        limit = get_model_token_limit("gpt-4")
        assert limit == 8192

    def test_get_gpt35_limit(self):
        """测试 GPT-3.5 限制"""
        limit = get_model_token_limit("gpt-3.5-turbo")
        assert limit == 4096

    def test_get_unknown_model_limit(self):
        """测试未知模型限制"""
        limit = get_model_token_limit("unknown-model")
        assert limit == 4096  # 默认值

    def test_get_qwen_limit(self):
        """测试 Qwen 限制"""
        limit = get_model_token_limit("qwen")
        assert limit > 0

    def test_get_deepseek_limit(self):
        """测试 DeepSeek 限制"""
        limit = get_model_token_limit("deepseek")
        assert limit > 0


class TestTokenCostCalculation:
    """测试 Token 成本计算"""

    def test_calculate_gpt4_cost(self):
        """测试计算 GPT-4 成本"""
        input_tokens = 1000
        output_tokens = 500
        cost = calculate_cost(input_tokens, output_tokens, model="gpt-4")

        assert cost > 0
        # GPT-4 大约 $0.03/1K input, $0.06/1K output
        expected = (1000 / 1000 * 0.03) + (500 / 1000 * 0.06)
        assert abs(cost - expected) < 0.01

    def test_calculate_gpt35_cost(self):
        """测试计算 GPT-3.5 成本"""
        input_tokens = 1000
        output_tokens = 500
        cost = calculate_cost(input_tokens, output_tokens, model="gpt-3.5-turbo")

        assert cost > 0
        # GPT-3.5 更便宜
        assert cost < 0.01

    def test_calculate_zero_tokens(self):
        """测试零 token 成本"""
        cost = calculate_cost(0, 0, model="gpt-4")
        assert cost == 0

    def test_calculate_unknown_model_cost(self):
        """测试未知模型成本"""
        cost = calculate_cost(1000, 500, model="unknown")
        # 应该使用默认费率
        assert cost >= 0

    def test_calculate_large_token_count(self):
        """测试大量 token"""
        cost = calculate_cost(100000, 50000, model="gpt-3.5-turbo")
        assert cost > 0
        assert cost < 100  # 应该是合理的成本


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
        truncated = truncate_to_tokens(text, max_tokens=0)
        assert truncated == "" or len(truncated) < len(text)

    def test_calculate_cost_with_negative_tokens(self):
        """测试负数 token"""
        cost = calculate_cost(-100, -50, model="gpt-4")
        assert cost == 0  # 应该处理负数
