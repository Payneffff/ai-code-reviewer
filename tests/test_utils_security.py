#!/usr/bin/env python
"""
测试安全工具类
"""

import hashlib

import pytest

from src.utils.security import (
    generate_token,
    hash_password,
    sanitize_input,
    validate_webhook_signature,
    verify_password,
)


class TestPasswordHashing:
    """测试密码哈希"""

    def test_hash_password(self):
        """测试密码哈希"""
        password = "test_password_123"
        hashed = hash_password(password)

        assert hashed != password
        assert len(hashed) > 0
        assert isinstance(hashed, str)

    def test_hash_same_password_different_hashes(self):
        """测试相同密码产生不同哈希（salt）"""
        password = "test_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        # 由于 salt，哈希值应该不同
        assert hash1 != hash2

    def test_verify_correct_password(self):
        """测试验证正确密码"""
        password = "correct_password"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_incorrect_password(self):
        """测试验证错误密码"""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = hash_password(password)

        assert verify_password(wrong_password, hashed) is False

    def test_verify_empty_password(self):
        """测试空密码"""
        hashed = hash_password("test")
        assert verify_password("", hashed) is False
        assert verify_password(None, hashed) is False


class TestTokenGeneration:
    """测试 Token 生成"""

    def test_generate_token_default_length(self):
        """测试生成默认长度的 token"""
        token = generate_token()

        assert len(token) == 32
        assert isinstance(token, str)

    def test_generate_token_custom_length(self):
        """测试生成自定义长度的 token"""
        token = generate_token(64)

        assert len(token) == 64

    def test_generate_tokens_are_unique(self):
        """测试生成的 token 是唯一的"""
        token1 = generate_token()
        token2 = generate_token()

        assert token1 != token2

    def test_generate_token_uses_secure_random(self):
        """测试使用安全的随机生成器"""
        token = generate_token()

        # 应该是 URL 安全的字符
        valid_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
        assert all(c in valid_chars for c in token)


class TestWebhookSignature:
    """测试 Webhook 签名验证"""

    def test_validate_correct_signature(self):
        """测试验证正确的签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'

        # 计算 HMAC-SHA256 签名
        import hmac

        signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

        is_valid = validate_webhook_signature(payload, signature, secret)
        assert is_valid is True

    def test_validate_incorrect_signature(self):
        """测试验证错误的签名"""
        secret = "test_secret"
        payload = b'{"test": "data"}'
        wrong_signature = "wrong_signature_value"

        is_valid = validate_webhook_signature(payload, wrong_signature, secret)
        assert is_valid is False

    def test_validate_with_empty_secret(self):
        """测试空密钥的情况"""
        payload = b'{"test": "data"}'
        signature = "any_signature"

        # 空密钥应该返回 False
        is_valid = validate_webhook_signature(payload, signature, "")
        assert is_valid is False

    def test_validate_with_sha1_prefix(self):
        """测试带 sha1= 前缀的签名（GitHub 格式）"""
        # validate_webhook_signature 默认只验证 sha256
        # sha1 前缀会被拒绝，因为算法不匹配
        secret = "test_secret"
        payload = b'{"test": "data"}'

        import hmac

        signature = hmac.new(secret.encode(), payload, hashlib.sha1).hexdigest()
        signature_with_prefix = f"sha1={signature}"

        # sha1 算法不匹配 sha256，应该返回 False
        is_valid = validate_webhook_signature(payload, signature_with_prefix, secret)
        assert is_valid is False


class TestInputSanitization:
    """测试输入清理"""

    def test_sanitize_normal_input(self):
        """测试清理正常输入"""
        input_text = "Normal text 123"
        result = sanitize_input(input_text)

        assert result == input_text

    def test_sanitize_sql_injection(self):
        """测试清理 SQL 注入"""
        malicious = "'; DROP TABLE users; --"
        result = sanitize_input(malicious)

        # sanitize_input 会转义危险字符
        # 单引号被转义为 &#x27; 然后又被转义为 \'
        # 分号被转义为 \;
        # 结果包含转义后的字符
        assert "\\;" in result or ";" not in result or "\\\\'" in result
        # 至少应该有一些转义发生
        assert result != malicious

    def test_sanitize_xss_attack(self):
        """测试清理 XSS 攻击"""
        malicious = "<script>alert('xss')</script>"
        result = sanitize_input(malicious)

        # 应该转义 HTML 标签
        assert "<script>" not in result
        assert "&lt;" in result or "<" not in result

    def test_sanitize_none_input(self):
        """测试 None 输入"""
        result = sanitize_input(None)
        assert result == "" or result is None

    def test_sanitize_empty_input(self):
        """测试空输入"""
        result = sanitize_input("")
        assert result == ""

    def test_sanitize_max_length(self):
        """测试最大长度限制"""
        long_input = "a" * 10000
        result = sanitize_input(long_input, max_length=100)

        assert len(result) <= 100

    def test_sanitize_preserve_safe_characters(self):
        """测试保留安全字符"""
        input_text = "Hello-World_123.test@example.com"
        result = sanitize_input(input_text)

        # 应该保留字母、数字、邮箱、连字符、下划线、点
        assert "Hello" in result
        assert "World" in result
        assert "123" in result


class TestSecurityUtilsEdgeCases:
    """测试边界情况"""

    def test_hash_unicode_password(self):
        """测试哈希 Unicode 密码"""
        password = "密码测试🔒"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_invalid_hash_format(self):
        """测试验证无效的哈希格式"""
        # bcrypt.checkpw 对无效哈希会抛出 ValueError，而不是返回 False
        password = "test"
        invalid_hash = "not_a_valid_hash"

        # verify_password 会抛出 ValueError
        with pytest.raises(ValueError, match="Invalid salt"):
            verify_password(password, invalid_hash)

    def test_generate_very_long_token(self):
        """测试生成很长的 token"""
        token = generate_token(256)
        assert len(token) == 256

    def test_validate_webhook_with_unicode_payload(self):
        """测试验证 Unicode payload"""
        secret = "test_secret"
        payload = '{"test": "测试数据"}'.encode()

        import hmac

        signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

        is_valid = validate_webhook_signature(payload, signature, secret)
        assert is_valid is True
