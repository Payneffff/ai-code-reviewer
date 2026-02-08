#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
环境变量检查脚本

检查必需的环境变量，验证配置完整性，并提供修复建议。

使用方法:
    python scripts/setup/check_env.py
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Tuple

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class EnvChecker:
    """环境变量检查器"""

    def __init__(self):
        """初始化检查器"""
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.suggestions: List[str] = []

        # 必需的环境变量
        self.required_vars = {
            # LLM 配置（至少需要一个）
            'LLM_PROVIDER': 'LLM 提供商 (deepseek/openai/qwen/ollama)',

            # Git 平台配置（至少需要一个）
            'GITLAB_URL': 'GitLab 实例地址',
            'GITLAB_ACCESS_TOKEN': 'GitLab Access Token',

            # 数据库配置
            'DATABASE_TYPE': '数据库类型 (mysql/sqlite)',
        }

        # 可选的环境变量
        self.optional_vars = {
            # Dashboard 认证
            'JWT_SECRET_KEY': 'JWT 密钥（生产环境必需）',
            'DASHBOARD_USER': 'Dashboard 用户名',
            'DASHBOARD_PASSWORD': 'Dashboard 密码',

            # Webhook 安全
            'GITHUB_WEBHOOK_SECRET': 'GitHub Webhook 密钥',
            'GITLAB_WEBHOOK_SECRET': 'GitLab Webhook 密钥',
            'GITEA_WEBHOOK_SECRET': 'Gitea Webhook 密钥',

            # LLM API 配置
            'OLLAMA_API_BASE_URL': 'Ollama API 地址',
            'OLLAMA_API_MODEL': 'Ollama 模型名称',
            'DEEPSEEK_API_KEY': 'DeepSeek API 密钥',
            'DEEPSEEK_API_BASE_URL': 'DeepSeek API 地址',
            'DEEPSEEK_API_MODEL': 'DeepSeek 模型名称',
            'OPENAI_API_KEY': 'OpenAI API 密钥',
            'OPENAI_API_BASE_URL': 'OpenAI API 地址',
            'OPENAI_API_MODEL': 'OpenAI 模型名称',
            'QWEN_API_KEY': '通义千问 API 密钥',
            'QWEN_API_BASE_URL': '通义千问 API 地址',
            'QWEN_API_MODEL': '通义千问模型名称',

            # 数据库配置
            'MYSQL_HOST': 'MySQL 主机地址',
            'MYSQL_PORT': 'MySQL 端口',
            'MYSQL_USERNAME': 'MySQL 用户名',
            'MYSQL_PASSWORD': 'MySQL 密码',
            'MYSQL_DATABASE': 'MySQL 数据库名',
            'SQLITE_DB_PATH': 'SQLite 数据库路径',

            # 其他 Git 平台
            'GITHUB_URL': 'GitHub API 地址',
            'GITHUB_ACCESS_TOKEN': 'GitHub Access Token',
            'GITEA_URL': 'Gitea 实例地址',
            'GITEA_ACCESS_TOKEN': 'Gitea Access Token',
        }

        # LLM 提供商及其必需的配置
        self.llm_requirements = {
            'ollama': ['OLLAMA_API_BASE_URL', 'OLLAMA_API_MODEL'],
            'deepseek': ['DEEPSEEK_API_KEY'],
            'openai': ['OPENAI_API_KEY'],
            'qwen': ['QWEN_API_KEY'],
        }

    def check_env_file(self) -> bool:
        """
        检查 .env 文件是否存在

        Returns:
            bool: .env 文件是否存在
        """
        env_file = project_root / 'config' / '.env'

        if not env_file.exists():
            self.errors.append(
                f"❌ 环境配置文件不存在: {env_file}\n"
                f"   请执行: cp config/.env.dist config/.env\n"
                f"   然后编辑 config/.env 配置必要的环境变量"
            )
            return False

        return True

    def check_required_vars(self) -> bool:
        """
        检查必需的环境变量

        Returns:
            bool: 所有必需变量是否都已配置
        """
        all_ok = True

        for var_name, description in self.required_vars.items():
            value = os.getenv(var_name)

            if not value:
                self.errors.append(
                    f"❌ 缺少必需的环境变量: {var_name}\n"
                    f"   描述: {description}"
                )
                all_ok = False
            elif not value.strip():
                self.errors.append(
                    f"❌ 环境变量值为空: {var_name}\n"
                    f"   描述: {description}"
                )
                all_ok = False

        return all_ok

    def check_llm_config(self) -> bool:
        """
        检查 LLM 配置的完整性

        Returns:
            bool: LLM 配置是否完整
        """
        llm_provider = os.getenv('LLM_PROVIDER', '').lower()

        if not llm_provider:
            self.errors.append("❌ 未配置 LLM_PROVIDER")
            return False

        if llm_provider not in self.llm_requirements:
            self.errors.append(
                f"❌ 不支持的 LLM 提供商: {llm_provider}\n"
                f"   支持的提供商: {', '.join(self.llm_requirements.keys())}"
            )
            return False

        # 检查该提供商所需的配置
        required_for_provider = self.llm_requirements[llm_provider]
        all_ok = True

        for var_name in required_for_provider:
            value = os.getenv(var_name)

            if not value or not value.strip():
                self.errors.append(
                    f"❌ LLM 提供商 '{llm_provider}' 需要: {var_name}\n"
                    f"   请在 config/.env 中配置该变量"
                )
                all_ok = False

        return all_ok

    def check_database_config(self) -> bool:
        """
        检查数据库配置的完整性

        Returns:
            bool: 数据库配置是否完整
        """
        db_type = os.getenv('DATABASE_TYPE', '').lower()

        if not db_type:
            self.errors.append("❌ 未配置 DATABASE_TYPE")
            return False

        if db_type == 'mysql':
            required_vars = ['MYSQL_HOST', 'MYSQL_PORT', 'MYSQL_USERNAME', 'MYSQL_PASSWORD', 'MYSQL_DATABASE']
            all_ok = True

            for var_name in required_vars:
                value = os.getenv(var_name)

                if not value or not value.strip():
                    self.errors.append(
                        f"❌ MySQL 数据库需要: {var_name}\n"
                        f"   请在 config/.env 中配置该变量"
                    )
                    all_ok = False

            return all_ok

        elif db_type == 'sqlite':
            # SQLite 使用默认路径即可
            return True

        else:
            self.errors.append(
                f"❌ 不支持的数据库类型: {db_type}\n"
                f"   支持的类型: mysql, sqlite"
            )
            return False

    def check_git_platform_config(self) -> bool:
        """
        检查 Git 平台配置

        Returns:
            bool: Git 平台配置是否完整
        """
        # 检查 GitLab（必需）
        gitlab_url = os.getenv('GITLAB_URL')
        gitlab_token = os.getenv('GITLAB_ACCESS_TOKEN')

        if not gitlab_url or not gitlab_url.strip():
            self.errors.append("❌ 缺少 GITLAB_URL 配置")
            return False

        if not gitlab_token or not gitlab_token.strip():
            self.errors.append("❌ 缺少 GITLAB_ACCESS_TOKEN 配置")
            return False

        return True

    def check_security_config(self) -> bool:
        """
        检查安全配置（生产环境）

        Returns:
            bool: 安全配置是否合理
        """
        warnings = []

        # 检查 JWT 密钥
        jwt_secret = os.getenv('JWT_SECRET_KEY', '')

        if not jwt_secret or not jwt_secret.strip():
            warnings.append(
                "⚠️  未配置 JWT_SECRET_KEY\n"
                "   生产环境必须配置强随机密钥\n"
                "   生成方法: python -c \"import secrets; print(secrets.token_urlsafe(32))\""
            )
        elif len(jwt_secret) < 32:
            warnings.append(
                "⚠️  JWT_SECRET_KEY 长度过短（建议至少 32 字符）\n"
                "   生成方法: python -c \"import secrets; print(secrets.token_urlsafe(32))\""
            )

        # 检查默认密码
        dashboard_user = os.getenv('DASHBOARD_USER', '')
        dashboard_password = os.getenv('DASHBOARD_PASSWORD', '')

        if dashboard_user == 'admin' and dashboard_password == 'admin':
            warnings.append(
                "⚠️  使用默认 Dashboard 凭据 (admin/admin)\n"
                "   生产环境请修改默认密码"
            )

        # 检查 Webhook 密钥
        webhook_secrets = [
            os.getenv('GITHUB_WEBHOOK_SECRET', ''),
            os.getenv('GITLAB_WEBHOOK_SECRET', ''),
            os.getenv('GITEA_WEBHOOK_SECRET', '')
        ]

        if not any(webhook_secrets):
            warnings.append(
                "⚠️  未配置任何 Webhook 签名验证密钥\n"
                "   建议配置 Webhook 密钥以防止伪造请求\n"
                "   生成方法: python scripts/setup/generate_secrets.py"
            )

        self.warnings.extend(warnings)
        return len(warnings) == 0

    def provide_suggestions(self):
        """提供修复建议"""
        self.suggestions = [
            "\n📋 修复建议:",
            "",
            "1. 创建环境配置文件:",
            "   cp config/.env.dist config/.env",
            "",
            "2. 编辑 config/.env 配置必要的环境变量:",
            "   - LLM_PROVIDER 和对应的 LLM 配置",
            "   - GITLAB_URL 和 GITLAB_ACCESS_TOKEN",
            "   - DATABASE_TYPE (mysql 或 sqlite)",
            "",
            "3. 配置 JWT 密钥（生产环境必需）:",
            "   python -c \"import secrets; print(secrets.token_urlsafe(32))\"",
            "",
            "4. 配置 Webhook 密钥（强烈推荐）:",
            "   python scripts/setup/generate_secrets.py",
            "",
            "5. 验证配置:",
            "   python scripts/check_env.py",
            "",
            "6. 启动服务:",
            "   python main.py",
        ]

    def run_checks(self) -> Tuple[bool, bool]:
        """
        运行所有检查

        Returns:
            Tuple[bool, bool]: (是否有错误, 是否有警告)
        """
        print("=" * 60)
        print("🔍 环境变量检查")
        print("=" * 60)
        print()

        # 加载环境变量
        env_file = project_root / 'config' / '.env'
        if env_file.exists():
            from dotenv import load_dotenv
            load_dotenv(env_file)
            print(f"✅ 已加载环境配置: {env_file}")
        else:
            print(f"⚠️  环境配置文件不存在: {env_file}")

        print()

        # 执行各项检查
        print("检查项:")
        print("-" * 60)

        # 1. 检查 .env 文件
        self.check_env_file()

        # 2. 检查必需的环境变量
        self.check_required_vars()

        # 3. 检查 LLM 配置
        self.check_llm_config()

        # 4. 检查数据库配置
        self.check_database_config()

        # 5. 检查 Git 平台配置
        self.check_git_platform_config()

        # 6. 检查安全配置
        self.check_security_config()

        # 提供修复建议
        self.provide_suggestions()

        return len(self.errors) > 0, len(self.warnings) > 0

    def print_results(self):
        """打印检查结果"""
        print()
        print("=" * 60)
        print("检查结果")
        print("=" * 60)
        print()

        # 打印错误
        if self.errors:
            print("❌ 发现错误:")
            print()
            for error in self.errors:
                print(error)
                print()
        else:
            print("✅ 未发现错误")
            print()

        # 打印警告
        if self.warnings:
            print("⚠️  发现警告:")
            print()
            for warning in self.warnings:
                print(warning)
                print()
        else:
            print("✅ 未发现警告")
            print()

        # 打印建议
        if self.suggestions:
            for line in self.suggestions:
                print(line)

        print()
        print("=" * 60)

        # 返回退出码
        if self.errors:
            print("❌ 检查失败: 存在必须修复的错误")
            print()
            sys.exit(1)
        elif self.warnings:
            print("⚠️  检查通过: 存在一些警告，建议修复")
            print()
            sys.exit(0)
        else:
            print("✅ 检查通过: 配置完整")
            print()
            sys.exit(0)


def main():
    """主函数"""
    try:
        checker = EnvChecker()
        checker.run_checks()
        checker.print_results()
    except Exception as e:
        print(f"❌ 检查过程出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
