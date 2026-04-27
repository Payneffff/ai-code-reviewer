#!/usr/bin/env python
"""
环境变量检查脚本

检查必需的环境变量，验证配置完整性，并提供修复建议。

使用方法:
    python scripts/setup/check_env.py
"""

import os
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class EnvChecker:
    """环境变量检查器"""

    def __init__(self):
        """初始化检查器"""
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.suggestions: list[str] = []

        self.required_vars = {
            "LLM_PROVIDER": "LLM 提供商（固定为 openai）",
            "GITLAB_URL": "GitLab 实例地址",
            "GITLAB_ACCESS_TOKEN": "GitLab Access Token",
            "DATABASE_TYPE": "数据库类型 (mysql)",
        }

        self.optional_vars = {
            "JWT_SECRET_KEY": "JWT 密钥（生产环境必需）",
            "DASHBOARD_USER": "Dashboard 用户名",
            "DASHBOARD_PASSWORD": "Dashboard 密码",
            "GITLAB_WEBHOOK_SECRET": "GitLab Webhook 密钥",
            "LLM_API_BASE_URL": "LLM API 地址（优先）",
            "LLM_BASE_URL": "LLM API 地址（兼容字段）",
            "LLM_BACKEND": "LLM 后端（zhipu / llama_cpp）",
            "LLM_MODEL": "LLM 模型名称",
            "LLM_API_KEY": "LLM API 密钥（智谱必填，llama.cpp 可填 not-needed）",
            "MYSQL_HOST": "MySQL 主机地址",
            "MYSQL_PORT": "MySQL 端口",
            "MYSQL_USERNAME": "MySQL 用户名",
            "MYSQL_PASSWORD": "MySQL 密码",
            "MYSQL_DATABASE": "MySQL 数据库名",
        }

        self.llm_requirements = {
            "openai": ["LLM_BACKEND", "LLM_MODEL", "LLM_API_KEY"],
        }

    def check_env_file(self) -> bool:
        """
        检查 .env 文件是否存在

        Returns:
            bool: .env 文件是否存在
        """
        env_file = project_root / "config" / ".env"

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
                self.errors.append(f"❌ 缺少必需的环境变量: {var_name}\n   描述: {description}")
                all_ok = False
            elif not value.strip():
                self.errors.append(f"❌ 环境变量值为空: {var_name}\n   描述: {description}")
                all_ok = False

        return all_ok

    def check_llm_config(self) -> bool:
        """
        检查 LLM 配置的完整性

        Returns:
            bool: LLM 配置是否完整
        """
        llm_provider = os.getenv("LLM_PROVIDER", "").lower()

        if not llm_provider:
            self.errors.append("❌ 未配置 LLM_PROVIDER")
            return False

        if llm_provider not in self.llm_requirements:
            self.errors.append(
                f"❌ 不支持的 LLM 提供商: {llm_provider}\n   支持的提供商: {', '.join(self.llm_requirements.keys())}"
            )
            return False

        if llm_provider != "openai":
            self.errors.append("❌ 当前项目仅支持 OpenAI 兼容接口，请将 LLM_PROVIDER 设置为 openai")
            return False

        llm_backend = os.getenv("LLM_BACKEND", "").lower().strip()
        if llm_backend not in {"zhipu", "llama_cpp"}:
            self.errors.append("❌ LLM_BACKEND 仅支持 zhipu 或 llama_cpp")
            return False

        required_for_provider = self.llm_requirements[llm_provider]
        all_ok = True

        for var_name in required_for_provider:
            value = os.getenv(var_name)

            if not value or not value.strip():
                self.errors.append(f"❌ LLM 提供商 '{llm_provider}' 需要: {var_name}\n   请在 config/.env 中配置该变量")
                all_ok = False

        api_base_url = os.getenv("LLM_API_BASE_URL", "").strip()
        base_url = os.getenv("LLM_BASE_URL", "").strip()
        effective_base_url = api_base_url or base_url

        if not effective_base_url:
            self.errors.append("❌ 未配置 LLM API 地址\n   请配置 LLM_API_BASE_URL 或 LLM_BASE_URL")
            all_ok = False

        return all_ok

    def check_database_config(self) -> bool:
        """
        检查数据库配置的完整性

        Returns:
            bool: 数据库配置是否完整
        """
        db_type = os.getenv("DATABASE_TYPE", "").lower()

        if not db_type:
            self.errors.append("❌ 未配置 DATABASE_TYPE")
            return False

        if db_type == "mysql":
            required_vars = ["MYSQL_HOST", "MYSQL_PORT", "MYSQL_USERNAME", "MYSQL_PASSWORD", "MYSQL_DATABASE"]
            all_ok = True

            for var_name in required_vars:
                value = os.getenv(var_name)

                if not value or not value.strip():
                    self.errors.append(f"❌ MySQL 数据库需要: {var_name}\n   请在 config/.env 中配置该变量")
                    all_ok = False

            return all_ok

        else:
            self.errors.append(f"❌ 不支持的数据库类型: {db_type}\n   支持的类型: mysql")
            return False

    def check_git_platform_config(self) -> bool:
        """
        检查 Git 平台配置

        Returns:
            bool: Git 平台配置是否完整
        """
        gitlab_url = os.getenv("GITLAB_URL")
        gitlab_token = os.getenv("GITLAB_ACCESS_TOKEN")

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

        jwt_secret = os.getenv("JWT_SECRET_KEY", "")

        if not jwt_secret or not jwt_secret.strip():
            warnings.append(
                "⚠️  未配置 JWT_SECRET_KEY\n"
                "   生产环境必须配置强随机密钥\n"
                '   生成方法: python -c "import secrets; print(secrets.token_urlsafe(32))"'
            )
        elif len(jwt_secret) < 32:
            warnings.append(
                "⚠️  JWT_SECRET_KEY 长度过短（建议至少 32 字符）\n"
                '   生成方法: python -c "import secrets; print(secrets.token_urlsafe(32))"'
            )

        dashboard_user = os.getenv("DASHBOARD_USER", "")
        dashboard_password = os.getenv("DASHBOARD_PASSWORD", "")

        if dashboard_user == "admin" and dashboard_password == "admin":
            warnings.append("⚠️  使用默认 Dashboard 凭据 (admin/admin)\n   生产环境请修改默认密码")

        webhook_secret = os.getenv("GITLAB_WEBHOOK_SECRET", "")

        if not webhook_secret:
            warnings.append(
                "⚠️  未配置 Webhook 签名验证密钥\n"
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
            "   - LLM_PROVIDER=openai",
            "   - LLM_BACKEND=zhipu 或 llama_cpp",
            "   - LLM_API_BASE_URL / LLM_BASE_URL",
            "   - LLM_MODEL（如: glm-4.7-flash / Qwen3.5 / Gemma4）",
            "   - LLM_API_KEY（智谱必填，llama.cpp 可填 not-needed）",
            "   - GITLAB_URL 和 GITLAB_ACCESS_TOKEN",
            "   - DATABASE_TYPE=mysql 和 MySQL 配置",
            "",
            "3. 配置 JWT 密钥（生产环境必需）:",
            '   python -c "import secrets; print(secrets.token_urlsafe(32))"',
            "",
            "4. 配置 Webhook 密钥（强烈推荐）:",
            "   python scripts/setup/generate_secrets.py",
            "",
            "5. 验证配置:",
            "   python scripts/setup/check_env.py",
            "",
            "6. 启动服务:",
            "   python main.py",
        ]

    def run_checks(self) -> tuple[bool, bool]:
        """
        运行所有检查

        Returns:
            Tuple[bool, bool]: (是否有错误, 是否有警告)
        """
        print("=" * 60)
        print("🔍 环境变量检查")
        print("=" * 60)
        print()

        env_file = project_root / "config" / ".env"
        if env_file.exists():
            from dotenv import load_dotenv

            load_dotenv(env_file)
            print(f"✅ 已加载环境配置: {env_file}")
        else:
            print(f"⚠️  环境配置文件不存在: {env_file}")

        print()

        print("检查项:")
        print("-" * 60)

        self.check_env_file()
        self.check_required_vars()
        self.check_llm_config()
        self.check_database_config()
        self.check_git_platform_config()
        self.check_security_config()

        self.provide_suggestions()

        return len(self.errors) > 0, len(self.warnings) > 0

    def print_results(self):
        """打印检查结果"""
        print()
        print("=" * 60)
        print("检查结果")
        print("=" * 60)
        print()

        if self.errors:
            print("❌ 发现错误:")
            print()
            for error in self.errors:
                print(error)
                print()
        else:
            print("✅ 未发现错误")
            print()

        if self.warnings:
            print("⚠️  发现警告:")
            print()
            for warning in self.warnings:
                print(warning)
                print()
        else:
            print("✅ 未发现警告")
            print()

        if self.suggestions:
            for line in self.suggestions:
                print(line)

        print()
        print("=" * 60)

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


if __name__ == "__main__":
    main()
