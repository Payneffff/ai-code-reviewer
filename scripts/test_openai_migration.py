#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
OpenAI SDK v2 迁移验证脚本
用途：验证 OpenAI SDK v1 到 v2 的代码迁移
使用方法：python scripts/test_openai_migration.py
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# ANSI 颜色
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'


def print_header(text: str):
    print(f"\n{Colors.BLUE}{'=' * 70}{Colors.NC}")
    print(f"{Colors.BLUE}{text}{Colors.NC}")
    print(f"{Colors.BLUE}{'=' * 70}{Colors.NC}\n")


def print_success(text: str):
    print(f"{Colors.GREEN}✅ {text}{Colors.NC}")


def print_error(text: str):
    print(f"{Colors.RED}❌ {text}{Colors.NC}")


def print_warning(text: str):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.NC}")


def print_info(text: str):
    print(f"ℹ️  {text}")


def check_no_old_api():
    """检查是否有旧版 OpenAI API 使用"""
    print_header("检查 1: 旧版 OpenAI API 使用")

    old_api_patterns = [
        'openai.api_key',
        'openai.ChatCompletion',
        'openai.Completion',
        'openai.Image',
        'openai.Model',
        'openai.File',
    ]

    llm_dir = project_root / 'src' / 'llm'
    issues = []

    # 检查所有 Python 文件
    for py_file in llm_dir.rglob('*.py'):
        content = py_file.read_text()
        for pattern in old_api_patterns:
            if pattern in content:
                issues.append((str(py_file.relative_to(project_root)), pattern))

    if issues:
        print_error("发现旧版 OpenAI API 使用:")
        for file, pattern in issues:
            print_error(f"  {file}: {pattern}")
        return False
    else:
        print_success("未发现旧版 OpenAI API 使用")
        return True


def check_new_api_imports():
    """检查新版 OpenAI API 导入"""
    print_header("检查 2: 新版 OpenAI API 导入")

    # 检查 OpenAI 客户端文件
    openai_client = project_root / 'src' / 'llm' / 'client' / 'openai.py'
    content = openai_client.read_text()

    checks = {
        'from openai import OpenAI': False,
        'self.client = OpenAI(': False,
        'self.client.chat.completions.create': False,
    }

    for pattern in checks.keys():
        if pattern in content:
            checks[pattern] = True
            print_success(f"✓ {pattern}")
        else:
            print_error(f"✗ {pattern}")

    all_ok = all(checks.values())

    if all_ok:
        print_success("OpenAI 客户端使用新版 API")
    else:
        print_error("OpenAI 客户端未完全使用新版 API")

    return all_ok


def test_client_structure():
    """测试客户端结构"""
    print_header("检查 3: 客户端结构验证")

    try:
        from src.llm.client.openai import OpenAIClient
        from src.llm.client.deepseek import DeepSeekClient
        from src.llm.client.qwen import QwenClient

        # 检查类方法
        print_info("检查 OpenAIClient 方法...")
        required_methods = ['completions', 'stream_completions']
        for method in required_methods:
            if hasattr(OpenAIClient, method):
                print_success(f"  {method}()")
            else:
                print_error(f"  缺少方法: {method}")
                return False

        # 检查 DeepSeekClient
        print_info("检查 DeepSeekClient 方法...")
        for method in required_methods:
            if hasattr(DeepSeekClient, method):
                print_success(f"  {method}()")
            else:
                print_error(f"  缺少方法: {method}")
                return False

        # 检查 QwenClient
        print_info("检查 QwenClient 方法...")
        for method in required_methods:
            if hasattr(QwenClient, method):
                print_success(f"  {method}()")
            else:
                print_error(f"  缺少方法: {method}")
                return False

        print_success("所有客户端结构验证通过")
        return True

    except Exception as e:
        print_error(f"客户端结构检查失败: {e}")
        return False


def test_pandas_compatibility():
    """测试 pandas 3.0 兼容性"""
    print_header("检查 4: pandas 3.0 兼容性")

    try:
        import pandas as pd
        version = pd.__version__
        print_info(f"pandas 版本: {version}")

        # 检查主要版本
        major_version = int(version.split('.')[0])
        if major_version < 3:
            print_warning(f"pandas 版本 {version} 不是 3.x")
            print_info("建议升级到 pandas 3.0+")
        else:
            print_success(f"pandas {version} 兼容")

        # 测试 pandas_helper
        from src.utils.pandas_helper import clean_dataframe_for_json
        import numpy as np

        # 测试数据
        df = pd.DataFrame({
            'title': ['Test', None, 'Demo', np.nan],
            'value': [1, 2, np.nan, 4],
            'score': [90.5, np.nan, 85.0, 95.5]
        })

        result = clean_dataframe_for_json(df)

        # 验证结果
        if len(result) == 4:
            print_success("clean_dataframe_for_json() 返回正确数量")
        else:
            print_error(f"clean_dataframe_for_json() 返回数量错误: {len(result)}")
            return False

        # 验证 None/NaN 处理
        if result[1]['title'] is None and result[2]['value'] is None:
            print_success("NaN 转换为 None 正确")
        else:
            print_error("NaN 转换失败")
            return False

        return True

    except Exception as e:
        print_error(f"pandas 兼容性检查失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_gitlab_compatibility():
    """测试 python-gitlab 8.0 兼容性"""
    print_header("检查 5: python-gitlab 8.0 兼容性")

    try:
        import gitlab
        version = gitlab.__version__
        print_info(f"python-gitlab 版本: {version}")

        # 检查版本
        major_version = int(version.split('.')[0])
        if major_version < 8:
            print_warning(f"python-gitlab 版本 {version} 不是 8.x")
            print_info("建议升级到 python-gitlab 8.0+")
        else:
            print_success(f"python-gitlab {version} 兼容")

        # 检查是否直接使用 gitlab 模块
        gitlab_webhook = project_root / 'src' / 'gitlab' / 'webhook_handler.py'
        content = gitlab_webhook.read_text()

        if 'import gitlab' in content or 'from gitlab' in content:
            print_warning("webhook_handler.py 使用了 gitlab 模块")
            print_info("需要确认兼容性")
        else:
            print_success("webhook_handler.py 未直接使用 gitlab 模块")

        return True

    except Exception as e:
        print_error(f"python-gitlab 兼容性检查失败: {e}")
        return False


def main():
    """主测试函数"""
    print(f"\n{Colors.BLUE}{'=' * 70}{Colors.NC}")
    print(f"{Colors.BLUE}  OpenAI SDK v2 迁移验证测试{Colors.NC}")
    print(f"{Colors.BLUE}{'=' * 70}{Colors.NC}\n")

    tests = [
        ("旧版 API 使用检查", check_no_old_api),
        ("新版 API 导入检查", check_new_api_imports),
        ("客户端结构验证", test_client_structure),
        ("pandas 3.0 兼容性", test_pandas_compatibility),
        ("python-gitlab 8.0 兼容性", test_gitlab_compatibility),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print_error(f"{name} 测试出错: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    # 总结
    print_header("迁移验证总结")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        if result:
            print_success(f"{name}")
        else:
            print_error(f"{name}")

    print()
    print(f"通过: {passed}/{total}")

    if passed == total:
        print(f"\n{Colors.GREEN}{'=' * 70}{Colors.NC}")
        print(f"{Colors.GREEN}  🎉 迁移验证通过！{Colors.NC}")
        print(f"{Colors.GREEN}{'=' * 70}{Colors.NC}\n")
        print_info("OpenAI SDK v2 迁移成功")
        print_info("pandas 3.0 兼容性良好")
        print_info("python-gitlab 8.0 兼容性良好")
        return 0
    else:
        print(f"\n{Colors.RED}{'=' * 70}{Colors.NC}")
        print(f"{Colors.RED}  ❌ {total - passed} 个检查失败{Colors.NC}")
        print(f"{Colors.RED}{'=' * 70}{Colors.NC}\n")
        print_warning("请修复上述问题后再启动服务")
        return 1


if __name__ == '__main__':
    sys.exit(main())
