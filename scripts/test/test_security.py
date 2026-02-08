#!/usr/bin/env python3
"""
安全测试脚本

用于测试 Webhook 签名验证和其他安全功能

使用方法：
    python scripts/test_security.py --test webhook_signature
    python scripts/test_security.py --test all
"""
import os
import sys
import json
import hmac
import hashlib
import requests
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from src.utils.security import (
    verify_github_signature,
    verify_gitlab_signature,
    verify_gitea_signature,
    sanitize_filename,
    validate_input,
    validate_review_params,
)
from src.utils.log import logger

# 加载环境变量
load_dotenv("config/.env")


def test_webhook_signature():
    """测试 Webhook 签名验证"""
    print("\n" + "="*60)
    print("测试 Webhook 签名验证")
    print("="*60)

    # 测试数据
    test_payload = b'{"test": "data"}'
    test_secret = "test_secret_123"

    # GitHub 签名测试
    print("\n[1] GitHub 签名验证测试")
    github_signature = hmac.new(
        test_secret.encode('utf-8'),
        test_payload,
        hashlib.sha256
    ).hexdigest()
    github_signature_header = f"sha256={github_signature}"

    is_valid = verify_github_signature(
        test_payload,
        github_signature_header,
        test_secret
    )
    print(f"  正确签名: {'✓ 通过' if is_valid else '✗ 失败'}")

    is_valid = verify_github_signature(
        test_payload,
        "sha256=wrong_signature",
        test_secret
    )
    print(f"  错误签名: {'✓ 拒绝' if not is_valid else '✗ 未拒绝'}")

    # GitLab Token 测试
    print("\n[2] GitLab Token 验证测试")
    is_valid = verify_gitlab_signature(test_secret, test_secret)
    print(f"  正确 Token: {'✓ 通过' if is_valid else '✗ 失败'}")

    is_valid = verify_gitlab_signature("wrong_token", test_secret)
    print(f"  错误 Token: {'✓ 拒绝' if not is_valid else '✗ 未拒绝'}")

    # Gitea 签名测试
    print("\n[3] Gitea 签名验证测试")
    is_valid = verify_gitea_signature(
        test_payload,
        github_signature_header,
        test_secret
    )
    print(f"  正确签名: {'✓ 通过' if is_valid else '✗ 失败'}")

    is_valid = verify_gitea_signature(
        test_payload,
        "sha256=wrong_signature",
        test_secret
    )
    print(f"  错误签名: {'✓ 拒绝' if not is_valid else '✗ 未拒绝'}")

    print("\n✓ Webhook 签名验证测试完成\n")


def test_filename_sanitization():
    """测试文件名清理"""
    print("\n" + "="*60)
    print("测试文件名清理（路径遍历防护）")
    print("="*60)

    test_cases = [
        ("test.py", True, "正常文件名"),
        ("my-script.js", True, "带连字符"),
        ("文件名.py", True, "中文文件名"),
        ("../../../etc/passwd", False, "路径遍历攻击"),
        ("/etc/passwd", False, "绝对路径"),
        ("../../test.py", False, "相对路径遍历"),
        (".hidden", False, "隐藏文件"),
        ("test.py\x00.exe", False, "空字节注入"),
        ("a" * 300, False, "超长文件名"),
    ]

    print("\n{:<40} {:<10} {}".format("文件名", "结果", "说明"))
    print("-"*60)

    for filename, should_pass, desc in test_cases:
        result = sanitize_filename(filename)
        passed = (result is not None) == should_pass
        status = "✓" if passed else "✗"
        display_result = "通过" if result else "拒绝"
        print(f"{status} {filename[:40]:<40} {display_result:<10} {desc}")

    print("\n✓ 文件名清理测试完成\n")


def test_input_validation():
    """测试输入验证"""
    print("\n" + "="*60)
    print("测试输入验证（SQL注入、XSS防护）")
    print("="*60)

    test_cases = [
        ("normal input", True, "正常输入"),
        ("' OR '1'='1", False, "SQL注入"),
        ("<script>alert('xss')</script>", False, "XSS攻击"),
        ("javascript:alert('xss')", False, "JavaScript注入"),
        ("../../etc/passwd", False, "路径遍历"),
        ("SELECT * FROM users", False, "SQL语句"),
        ("a" * 2000, False, "超长输入"),
    ]

    print("\n{:<40} {:<10} {}".format("输入", "结果", "说明"))
    print("-"*60)

    for test_input, should_pass, desc in test_cases:
        result = validate_input(test_input, max_length=1000, allow_special_chars=False)
        passed = result == should_pass
        status = "✓" if passed else "✗"
        display_result = "通过" if result else "拒绝"
        # 截断过长的输入
        display_input = (test_input[:37] + "...") if len(test_input) > 40 else test_input
        print(f"{status} {display_input:<40} {display_result:<10} {desc}")

    print("\n✓ 输入验证测试完成\n")


def test_review_params_validation():
    """测试审查参数验证"""
    print("\n" + "="*60)
    print("测试审查参数验证")
    print("="*60)

    test_cases = [
        ({"type": "push"}, True, "正常参数"),
        ({"type": "mr"}, True, "MR参数"),
        ({"type": "invalid"}, False, "无效type"),
        ({"updated_at_gte": "946684800"}, True, "有效时间戳"),
        ({"updated_at_gte": "10000000000"}, False, "超大时间戳"),
        ({"updated_at_gte": "invalid"}, False, "无效时间戳"),
        ({"page": "1"}, True, "正常页码"),
        ({"page": "0"}, False, "无效页码"),
        ({"page": "10001"}, False, "超页码"),
    ]

    print("\n{:<50} {:<10} {}".format("参数", "结果", "说明"))
    print("-"*60)

    for params, should_pass, desc in test_cases:
        is_valid, error_msg = validate_review_params(params)
        passed = is_valid == should_pass
        status = "✓" if passed else "✗"
        display_result = "通过" if is_valid else f"拒绝: {error_msg}"
        params_str = str(params)[:47]
        print(f"{status} {params_str:<50} {display_result:<10} {desc}")

    print("\n✓ 审查参数验证测试完成\n")


def test_webhook_endpoint():
    """测试实际 Webhook 端点（需要服务运行）"""
    print("\n" + "="*60)
    print("测试 Webhook 端点")
    print("="*60)

    base_url = os.getenv('API_URL', 'http://127.0.0.1:5001')
    webhook_url = f"{base_url}/review/webhook"

    print(f"\n目标 URL: {webhook_url}")

    try:
        # 测试 1: 无签名请求（应该被拒绝或警告）
        print("\n[1] 测试无签名请求")
        response = requests.post(
            webhook_url,
            json={"test": "data"},
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        print(f"  状态码: {response.status_code}")
        print(f"  响应: {response.text[:200]}")

        # 测试 2: 带签名的请求
        print("\n[2] 测试带签名请求（需要配置密钥）")
        secret = os.getenv('GITHUB_WEBHOOK_SECRET')
        if secret:
            payload = b'{"test": "signed_request"}'
            signature = hmac.new(
                secret.encode('utf-8'),
                payload,
                hashlib.sha256
            ).hexdigest()
            signature_header = f"sha256={signature}"

            response = requests.post(
                webhook_url,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "X-Hub-Signature-256": signature_header,
                    "X-GitHub-Event": "ping"
                },
                timeout=5
            )
            print(f"  状态码: {response.status_code}")
            print(f"  响应: {response.text[:200]}")
        else:
            print("  ⚠ 未配置 GITHUB_WEBHOOK_SECRET，跳过测试")

    except requests.exceptions.ConnectionError:
        print("\n⚠ 无法连接到服务，请确保服务正在运行")
        print(f"  启动命令: python main.py")
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")

    print("\n✓ Webhook 端点测试完成\n")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='安全测试工具')
    parser.add_argument(
        '--test', '-t',
        choices=['webhook_signature', 'filename', 'input', 'params', 'endpoint', 'all'],
        default='all',
        help='指定测试项目（默认: all）'
    )

    args = parser.parse_args()

    print("\n" + "="*60)
    print(" Easy-AI-CodeReview 安全测试工具")
    print("="*60)

    tests = {
        'webhook_signature': test_webhook_signature,
        'filename': test_filename_sanitization,
        'input': test_input_validation,
        'params': test_review_params_validation,
        'endpoint': test_webhook_endpoint,
    }

    if args.test == 'all':
        for test_name, test_func in tests.items():
            if test_name != 'endpoint':  # 默认不测试端点
                test_func()
    else:
        tests[args.test]()

    print("\n" + "="*60)
    print(" 所有测试完成！")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
