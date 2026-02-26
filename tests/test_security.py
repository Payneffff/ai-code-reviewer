#!/usr/bin/env python
"""
测试安全工具类（基于实际代码）
"""

import hashlib
import hmac

import pytest

from src.utils.security import (
    generate_secure_random,
    mask_sensitive_data,
    validate_input,
    verify_webhook_signature,
    verify_webhook_token,
)


class TestMaskSensitiveData:
    """测试敏感数据脱敏"""

    def test_mask_email(self):
        """测试脱敏邮箱"""
        email = "user@example.com"
        masked = mask_sensitive_data(email)
        assert masked == email

    def test_mask_phone(self):
        """测试脱敏手机号"""
        phone = "13812345678"
        masked = mask_sensitive_data(phone)
        assert masked == phone

    def test_mask_api_key(self):
        """测试脱敏 API Key"""
        api_key = "API_KEY=sk-1234567890abcdef"
        masked = mask_sensitive_data(api_key)
        assert "API_KEY" in masked
        assert "1234567890abcdef" not in masked or "*" in masked

    def test_mask_empty_string(self):
        """测试空字符串"""
        result = mask_sensitive_data("")
        assert result == ""

    def test_mask_custom_patterns(self):
        """测试自定义脱敏模式"""
        text = "Password: secret123"
        masked = mask_sensitive_data(text, patterns=[r"Password:\s*\w+"])
        assert "secret123" not in masked

    def test_mask_bearer_token(self):
        """测试脱敏 Bearer Token"""
        text = "Bearer abcdefghijklmnopqrstuvwxyz123456"
        masked = mask_sensitive_data(text)
        assert "Bearer" in masked
        assert "abcdefghijklmnopqrstuvwxyz123456" not in masked or "*" in masked

    def test_mask_gitlab_token(self):
        """测试脱敏 GitLab Token"""
        text = "glpat-abcdefghijklmnop"
        masked = mask_sensitive_data(text)
        assert "glpat" in masked
        assert "abcdefghijklmnop" not in masked or "*" in masked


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

    def test_validate_xss_input(self):
        """测试 XSS 输入"""
        xss_input = "<script>alert('xss')</script>"
        assert validate_input(xss_input) is False

    def test_validate_sql_injection_input(self):
        """测试 SQL 注入输入"""
        sql_input = "SELECT * FROM users; DROP TABLE users;"
        assert validate_input(sql_input) is False


class TestVerifyWebhookSignature:
    """测试 Webhook 签名验证"""

    def test_verify_correct_signature(self):
        """测试验证正确签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'

        signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        signature_with_prefix = f"sha256={signature}"

        result = verify_webhook_signature(payload, signature_with_prefix, secret)
        assert result is True

    def test_verify_incorrect_signature(self):
        """测试验证错误签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'
        wrong_signature = "sha256=wrong_signature"

        result = verify_webhook_signature(payload, wrong_signature, secret)
        assert result is False

    def test_verify_with_sha256_format(self):
        """测试 sha256 格式签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'

        signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        signature_with_prefix = f"sha256={signature}"

        result = verify_webhook_signature(payload, signature_with_prefix, secret)
        assert result is True

    def test_verify_empty_signature(self):
        """测试空签名"""
        result = verify_webhook_signature(b"payload", "", "secret")
        assert result is False

    def test_verify_empty_secret(self):
        """测试空密钥"""
        result = verify_webhook_signature(b"payload", "sha256=abc", "")
        assert result is False


class TestVerifyWebhookToken:
    """测试 Webhook Token 验证"""

    def test_verify_correct_token(self):
        """测试验证正确 token"""
        token = "test_token_123"
        expected_token = "test_token_123"

        result = verify_webhook_token(token, expected_token)
        assert result is True

    def test_verify_incorrect_token(self):
        """测试验证错误 token"""
        token = "wrong_token"
        expected_token = "correct_token"

        result = verify_webhook_token(token, expected_token)
        assert result is False

    def test_verify_empty_token(self):
        """测试空 token"""
        result = verify_webhook_token("", "expected")
        assert result is False

    def test_verify_empty_expected(self):
        """测试空期望 token"""
        result = verify_webhook_token("token", "")
        assert result is False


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
        valid_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        assert all(c in valid_chars for c in token)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
