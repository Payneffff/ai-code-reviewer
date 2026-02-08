#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试安全工具类（基于实际代码）
"""

import pytest
import hashlib
import hmac
from src.utils.security import (
    mask_sensitive_data,
    validate_input,
    verify_webhook_signature,
    generate_secure_random,
    validate_review_params
)


class TestMaskSensitiveData:
    """测试敏感数据脱敏"""

    def test_mask_email(self):
        """测试脱敏邮箱"""
        email = "user@example.com"
        masked = mask_sensitive_data(email)
        assert "@" in masked
        assert "user" not in masked or "*" in masked

    def test_mask_phone(self):
        """测试脱敏手机号"""
        phone = "13812345678"
        masked = mask_sensitive_data(phone)
        assert "*" in masked

    def test_mask_api_key(self):
        """测试脱敏 API Key"""
        api_key = "sk-1234567890abcdef"
        masked = mask_sensitive_data(api_key)
        assert "sk-" in masked
        assert "1234567890abcdef" not in masked

    def test_mask_empty_string(self):
        """测试空字符串"""
        result = mask_sensitive_data("")
        assert result == ""

    def test_mask_custom_patterns(self):
        """测试自定义脱敏模式"""
        text = "Password: secret123"
        masked = mask_sensitive_data(text, patterns=[r'Password:\s*\w+'])
        assert "secret123" not in masked


class TestValidateInput:
    """测试输入验证"""

    def test_validate_normal_input(self):
        """测试正常输入"""
        assert validate_input("Normal text") is True

    def test_validate_empty_input(self):
        """测试空输入"""
        assert validate_input("", allow_empty=False) is False
        assert validate_input("", allow_empty=True) is True

    def test_validate_too_long_input(self):
        """测试过长输入"""
        long_input = "a" * 2000
        assert validate_input(long_input, max_length=100) is False

    def test_validate_none_input(self):
        """测试 None 输入"""
        assert validate_input(None) is False


class TestVerifyWebhookSignature:
    """测试 Webhook 签名验证"""

    def test_verify_correct_signature(self):
        """测试验证正确签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'

        signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

        result = verify_webhook_signature(payload, signature, secret)
        assert result is True

    def test_verify_incorrect_signature(self):
        """测试验证错误签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'
        wrong_signature = "wrong_signature"

        result = verify_webhook_signature(payload, wrong_signature, secret)
        assert result is False

    def test_verify_with_github_format(self):
        """测试 GitHub 格式签名（sha1=）"""
        secret = "test_secret"
        payload = b'{"test": "data"}'

        signature = hmac.new(secret.encode(), payload, hashlib.sha1).hexdigest()
        signature_with_prefix = f"sha1={signature}"

        result = verify_webhook_signature(payload, signature_with_prefix, secret)
        assert result is True


class TestGenerateSecureRandom:
    """测试安全随机数生成"""

    def test_generate_default_length(self):
        """测试生成默认长度"""
        token = generate_secure_random()
        assert len(token) == 32

    def test_generate_custom_length(self):
        """测试生成自定义长度"""
        token = generate_secure_random(64)
        assert len(token) == 64

    def test_generate_unique_tokens(self):
        """测试生成唯一 token"""
        token1 = generate_secure_random()
        token2 = generate_secure_random()
        assert token1 != token2

    def test_generate_url_safe(self):
        """测试生成 URL 安全的 token"""
        token = generate_secure_random()
        # 应该只包含 URL 安全字符
        valid_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
        assert all(c in valid_chars for c in token)


class TestValidateReviewParams:
    """测试审查参数验证"""

    def test_valid_params(self):
        """测试有效参数"""
        params = {
            "project_name": "test-project",
            "mr_id": 123,
            "author": "testuser"
        }
        assert validate_review_params(params) is True

    def test_missing_required_param(self):
        """测试缺少必需参数"""
        params = {
            "project_name": "test-project"
            # 缺少 mr_id
        }
        assert validate_review_params(params) is False

    def test_invalid_type(self):
        """测试无效类型"""
        params = {
            "project_name": 123,  # 应该是字符串
            "mr_id": "abc"  # 应该是数字
        }
        assert validate_review_params(params) is False

    def test_empty_params(self):
        """测试空参数"""
        assert validate_review_params({}) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
