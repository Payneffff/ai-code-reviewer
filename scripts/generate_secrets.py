#!/usr/bin/env python3
"""
生成安全密钥工具

用于生成各种安全配置所需的随机密钥：
- JWT_SECRET_KEY
- WEBHOOK_SECRET
- FLASK_SECRET_KEY
等
"""
import secrets
import sys


def generate_jwt_secret():
    """生成 JWT 密钥（推荐 32 字节）"""
    return secrets.token_urlsafe(32)


def generate_webhook_secret():
    """生成 Webhook 密钥（推荐 32 字节）"""
    return secrets.token_urlsafe(32)


def generate_flask_secret():
    """生成 Flask 密钥（推荐 24 字节）"""
    return secrets.token_hex(24)


def main():
    print("=" * 70)
    print("安全密钥生成工具")
    print("=" * 70)
    print()

    # 生成各种密钥
    jwt_secret = generate_jwt_secret()
    webhook_secret = generate_webhook_secret()
    flask_secret = generate_flask_secret()

    print("✅ 已生成以下安全密钥：\n")

    print("1️⃣  JWT_SECRET_KEY（Dashboard 认证密钥）")
    print(f"   {jwt_secret}")
    print(f"   配置: JWT_SECRET_KEY={jwt_secret}")
    print()

    print("2️⃣  GITHUB_WEBHOOK_SECRET（GitHub Webhook 密钥）")
    print(f"   {webhook_secret}")
    print(f"   配置: GITHUB_WEBHOOK_SECRET={webhook_secret}")
    print()

    print("3️⃣  GITLAB_WEBHOOK_SECRET（GitLab Webhook 密钥）")
    print(f"   {webhook_secret}")
    print(f"   配置: GITLAB_WEBHOOK_SECRET={webhook_secret}")
    print()

    print("4️⃣  GITEA_WEBHOOK_SECRET（Gitea Webhook 密钥）")
    print(f"   {webhook_secret}")
    print(f"   配置: GITEA_WEBHOOK_SECRET={webhook_secret}")
    print()

    print("-" * 70)
    print("📝 配置步骤：")
    print("-" * 70)
    print("1. 复制上述密钥到 config/.env 文件中")
    print("2. 或者设置环境变量")
    print("3. 重启服务使配置生效")
    print()

    print("⚠️  重要提示：")
    print("-" * 70)
    print("• 请妥善保管这些密钥，不要提交到代码仓库")
    print("• 如果密钥泄露，请立即重新生成并更新配置")
    print("• 修改 JWT_SECRET_KEY 后，所有用户需要重新登录")
    print("• Webhook 密钥修改后，需要在 Git 平台同步更新")
    print()

    # 如果命令行参数指定了类型，则只输出该类型的密钥
    if len(sys.argv) > 1:
        key_type = sys.argv[1].lower()
        if key_type == 'jwt':
            print(jwt_secret)
        elif key_type == 'webhook':
            print(webhook_secret)
        elif key_type == 'flask':
            print(flask_secret)
        else:
            print(f"未知类型: {key_type}")
            print("支持类型: jwt, webhook, flask")
            sys.exit(1)


if __name__ == '__main__':
    main()
