#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
依赖测试脚本
用途：验证所有依赖是否正常工作
使用方法：python scripts/test/test_dependencies.py
"""

import sys
import importlib
from pathlib import Path
from typing import Dict, List, Tuple

# 添加项目根目录到 Python 路径
# 脚本现在在 scripts/test/ 下，需要向上两级到达项目根目录
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# ANSI 颜色代码
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'  # No Color


def print_header(text: str):
    """打印标题"""
    print(f"\n{Colors.BLUE}{'=' * 60}{Colors.NC}")
    print(f"{Colors.BLUE}{text}{Colors.NC}")
    print(f"{Colors.BLUE}{'=' * 60}{Colors.NC}\n")


def print_success(text: str):
    """打印成功信息"""
    print(f"{Colors.GREEN}✅ {text}{Colors.NC}")


def print_error(text: str):
    """打印错误信息"""
    print(f"{Colors.RED}❌ {text}{Colors.NC}")


def print_warning(text: str):
    """打印警告信息"""
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.NC}")


def print_info(text: str):
    """打印信息"""
    print(f"ℹ️  {text}")


def check_python_version() -> bool:
    """检查 Python 版本"""
    print_header("检查 Python 版本")

    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    print(f"当前 Python 版本: {version_str}")

    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print_error(f"Python 版本过低！")
        print_info(f"要求: Python >= 3.10")
        print_info(f"实际: Python {version_str}")
        return False

    print_success(f"Python 版本符合要求: {version_str}")
    return True


def check_dependencies() -> Tuple[bool, List[str]]:
    """检查所有依赖包"""
    print_header("检查依赖包")

    # 核心依赖列表（包名: 最小版本）
    core_deps = {
        'fastapi': '0.128.0',
        'uvicorn': '0.40.0',
        'pydantic': '2.0.0',
        'python_jose': '3.5.0',
        'passlib': '1.7.4',
        'APScheduler': '3.11.0',
        'PyMySQL': '1.1.0',
        'httpx': '0.28.0',
        'requests': '2.32.0',
        'openai': '2.0.0',
        'tiktoken': '0.12.0',
        'pandas': '3.0.0',
        'python_gitlab': '8.0.0',
        'yaml': None,  # PyYAML
        'dotenv': None,  # python-dotenv
    }

    failed_packages = []

    for package_name, min_version in core_deps.items():
        try:
            # 特殊处理某些包的导入名称
            import_name = {
                'python_jose': 'jose',
                'python_gitlab': 'gitlab',
                'yaml': 'yaml',
                'dotenv': 'dotenv',
            }.get(package_name, package_name)

            module = importlib.import_module(import_name)

            # 获取版本
            version = getattr(module, '__version__', 'unknown')

            # 打印结果
            if min_version:
                # 简单的版本比较
                try:
                    from packaging import version as pkg_version
                    if pkg_version.parse(version) >= pkg_version.parse(min_version):
                        print_success(f"{package_name}: {version} (要求 >={min_version})")
                    else:
                        print_warning(f"{package_name}: {version} (要求 >={min_version}) - 版本过低")
                        failed_packages.append(package_name)
                except ImportError:
                    # 如果没有 packaging，跳过版本检查
                    print_success(f"{package_name}: {version}")
            else:
                print_success(f"{package_name}: {version}")

        except ImportError as e:
            print_error(f"{package_name}: 导入失败 - {e}")
            failed_packages.append(package_name)
        except Exception as e:
            print_error(f"{package_name}: 未知错误 - {e}")
            failed_packages.append(package_name)

    return len(failed_packages) == 0, failed_packages


def check_basic_functionality() -> bool:
    """检查基本功能"""
    print_header("检查基本功能")

    try:
        # 1. FastAPI 导入
        from fastapi import FastAPI
        print_success("FastAPI 导入成功")

        # 2. 异步支持
        import asyncio
        print_success("异步支持正常")

        # 3. JSON 处理
        import json
        test_data = {"test": "data"}
        json_str = json.dumps(test_data)
        assert json.loads(json_str) == test_data
        print_success("JSON 处理正常")

        # 4. 数据库连接（仅测试导入，不实际连接）
        import pymysql
        print_success("PyMySQL 导入成功")

        # 5. OpenAI 客户端
        from openai import OpenAI
        print_success("OpenAI 客户端导入成功")

        # 6. Pandas 基本操作
        import pandas as pd
        df = pd.DataFrame({'a': [1, 2, 3]})
        assert len(df) == 3
        print_success("Pandas 基本操作正常")

        return True

    except Exception as e:
        print_error(f"基本功能检查失败: {e}")
        return False


def check_imports() -> bool:
    """检查项目关键模块导入"""
    print_header("检查项目模块导入")

    critical_modules = [
        'src.database.factory',
        'src.llm.factory',
        'src.service.review_service',
        'src.utils.code_reviewer',
        'routes.review',
        'routes.projects',
    ]

    failed_modules = []

    for module_name in critical_modules:
        try:
            importlib.import_module(module_name)
            print_success(f"{module_name}")
        except ImportError as e:
            print_error(f"{module_name}: {e}")
            failed_modules.append(module_name)
        except Exception as e:
            print_warning(f"{module_name}: {e}")

    return len(failed_modules) == 0


def main():
    """主函数"""
    print(f"\n{Colors.BLUE}{'=' * 60}{Colors.NC}")
    print(f"{Colors.BLUE}Easy-AI-CodeReview 依赖测试脚本{Colors.NC}")
    print(f"{Colors.BLUE}{'=' * 60}{Colors.NC}")

    all_passed = True

    # 1. 检查 Python 版本
    if not check_python_version():
        all_passed = False

    # 2. 检查依赖包
    deps_ok, failed_packages = check_dependencies()
    if not deps_ok:
        all_passed = False
        print_warning(f"失败包: {', '.join(failed_packages)}")

    # 3. 检查基本功能
    if not check_basic_functionality():
        all_passed = False

    # 4. 检查项目模块导入
    if not check_imports():
        all_passed = False

    # 总结
    print_header("测试总结")

    if all_passed:
        print_success("所有测试通过！✨")
        print_info("依赖升级成功，可以正常使用")
        return 0
    else:
        print_error("部分测试失败！")
        print_info("请检查上述错误信息")
        print_info("可能需要手动修复或回滚依赖版本")
        return 1


if __name__ == '__main__':
    sys.exit(main())
