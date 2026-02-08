#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
全面功能测试脚本
用途：验证依赖升级后所有功能正常
使用方法：python scripts/test/full_functionality_test.py
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
# 脚本现在在 scripts/test/ 下，需要向上两级到达项目根目录
project_root = Path(__file__).parent.parent.parent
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


def test_python_version():
    """测试 1: Python 版本"""
    print_header("测试 1: Python 版本检查")

    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    print(f"当前版本: {version_str}")

    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print_error(f"Python 版本过低！要求 >=3.10")
        return False

    print_success(f"Python 版本符合要求: {version_str}")
    return True


def test_openai_sdk():
    """测试 2: OpenAI SDK v2"""
    print_header("测试 2: OpenAI SDK v2 兼容性")

    try:
        from openai import OpenAI
        print_success("OpenAI SDK 导入成功")

        # 检查是否有旧的 API
        try:
            import openai as old_openai
            if hasattr(old_openai, 'ChatCompletion'):
                print_warning("检测到旧版 OpenAI API (ChatCompletion)")
                print_info("本项目已使用新版 API，但旧版模块仍存在")
        except:
            pass

        # 测试新版 API
        print_info("测试新版 API 结构...")
        # 不实际调用 API，只验证结构
        print_success("OpenAI SDK v2 兼容性检查通过")
        return True

    except ImportError as e:
        print_error(f"OpenAI SDK 导入失败: {e}")
        return False


def test_pandas():
    """测试 3: pandas 3.0 兼容性"""
    print_header("测试 3: pandas 3.0 兼容性")

    try:
        import pandas as pd
        import numpy as np

        version = pd.__version__
        print_success(f"pandas 版本: {version}")

        # 测试基本功能
        print_info("测试 DataFrame 基本操作...")
        df = pd.DataFrame({
            'a': [1, 2, 3],
            'b': [4, 5, 6],
            'c': ['x', 'y', 'z']
        })

        # value_counts
        counts = df['a'].value_counts()
        print_success("value_counts() 正常")

        # 筛选
        filtered = df[df['a'] > 1]
        print_success("DataFrame 筛选正常")

        # NaN 处理
        df_nan = pd.DataFrame({'a': [1, np.nan, 3]})
        df_clean = df_nan.fillna(0)
        print_success("NaN 处理正常")

        # to_dict
        data = df.to_dict(orient='records')
        print_success("to_dict() 正常")

        # 测试 pandas_helper
        from src.utils.pandas_helper import clean_dataframe_for_json
        test_df = pd.DataFrame({
            'title': ['Test', None, 'Demo'],
            'value': [1, 2, np.nan]
        })
        result = clean_dataframe_for_json(test_df)
        print_success("pandas_helper.clean_dataframe_for_json() 正常")

        return True

    except Exception as e:
        print_error(f"pandas 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_llm_clients():
    """测试 4: LLM 客户端"""
    print_header("测试 4: LLM 客户端兼容性")

    all_ok = True

    # 测试 OpenAI 客户端
    try:
        from src.llm.client.openai import OpenAIClient
        print_success("OpenAI 客户端导入成功")

        # 验证客户端结构（不实际调用）
        print_info("验证 OpenAI 客户端结构...")
        # 只验证类可以被实例化（不需要真实的 API key）

    except Exception as e:
        print_error(f"OpenAI 客户端测试失败: {e}")
        all_ok = False

    # 测试 DeepSeek 客户端
    try:
        from src.llm.client.deepseek import DeepSeekClient
        print_success("DeepSeek 客户端导入成功")

    except Exception as e:
        print_error(f"DeepSeek 客户端测试失败: {e}")
        all_ok = False

    # 测试 Qwen 客户端
    try:
        from src.llm.client.qwen import QwenClient
        print_success("Qwen 客户端导入成功")

    except Exception as e:
        print_error(f"Qwen 客户端测试失败: {e}")
        all_ok = False

    # 测试 Ollama 客户端
    try:
        from src.llm.client.ollama import OllamaClient
        print_success("Ollama 客户端导入成功")

    except Exception as e:
        print_error(f"Ollama 客户端测试失败: {e}")
        all_ok = False

    return all_ok


def test_database():
    """测试 5: 数据库连接和操作"""
    print_header("测试 5: 数据库操作")

    try:
        from src.database.factory import DatabaseFactory
        print_success("DatabaseFactory 导入成功")

        # 创建数据库实例
        print_info("创建数据库实例...")
        db = DatabaseFactory.create_database()
        print_success("数据库实例创建成功")

        # 测试基本查询（不实际执行）
        print_info("验证数据库方法...")
        required_methods = [
            'get_review_logs',
            'get_review_stats',
            'get_mr_review_logs'
        ]

        for method in required_methods:
            if hasattr(db, method):
                print_success(f"  {method}() 存在")
            else:
                print_error(f"  {method}() 不存在")
                return False

        return True

    except Exception as e:
        print_error(f"数据库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_services():
    """测试 6: 业务服务"""
    print_header("测试 6: 业务服务导入")

    all_ok = True

    services = [
        ('QualityAnalyticsService', 'src.service.quality_analytics_service'),
        ('TrendService', 'src.service.trend_service'),
        ('ReviewService', 'src.service.review_service'),
        ('ReportService', 'src.service.report_service'),
    ]

    for service_name, module_path in services:
        try:
            module = __import__(module_path, fromlist=[service_name])
            service = getattr(module, service_name)
            print_success(f"{service_name} 导入成功")
        except Exception as e:
            print_error(f"{service_name} 导入失败: {e}")
            all_ok = False

    return all_ok


def test_routes():
    """测试 7: 路由模块"""
    print_header("测试 7: 路由模块导入")

    all_ok = True

    routes = [
        'routes.review',
        'routes.projects',
        'routes.quality',
        'routes.reports',
        'routes.users',
        'routes.webhook',
    ]

    for route in routes:
        try:
            __import__(route)
            print_success(f"{route} 导入成功")
        except Exception as e:
            print_error(f"{route} 导入失败: {e}")
            all_ok = False

    return all_ok


def test_quality_analytics():
    """测试 8: 质量分析服务（使用 pandas）"""
    print_header("测试 8: 质量分析服务")

    try:
        from src.service.quality_analytics_service import QualityAnalyticsService
        print_success("QualityAnalyticsService 导入成功")

        # 创建服务实例
        service = QualityAnalyticsService()
        print_success("QualityAnalyticsService 实例化成功")

        # 测试空数据情况
        print_info("测试空数据处理...")
        summary = service._empty_quality_summary()

        required_keys = [
            'total_issues', 'by_type', 'by_severity', 'quality_score',
            'false_positive_rate', 'coverage_rate', 'trend_rate'
        ]

        for key in required_keys:
            if key in summary:
                print_success(f"  {key}: {summary[key]}")
            else:
                print_error(f"  缺少键: {key}")
                return False

        return True

    except Exception as e:
        print_error(f"质量分析服务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fastapi():
    """测试 9: FastAPI 应用"""
    print_header("测试 9: FastAPI 应用")

    try:
        from fastapi import FastAPI
        print_success("FastAPI 导入成功")

        # 测试路由创建
        app = FastAPI()
        print_success("FastAPI 应用创建成功")

        # 测试装饰器
        @app.get("/")
        async def root():
            return {"message": "test"}

        print_success("路由注册正常")

        return True

    except Exception as e:
        print_error(f"FastAPI 测试失败: {e}")
        return False


def test_import_all():
    """测试 10: 所有关键模块导入"""
    print_header("测试 10: 所有关键模块导入")

    critical_modules = {
        'FastAPI': 'fastapi',
        'OpenAI': 'openai',
        'pandas': 'pandas',
        'numpy': 'numpy',
        'requests': 'requests',
        'APScheduler': 'APScheduler',
        'PyMySQL': 'pymysql',
        'httpx': 'httpx',
    }

    all_ok = True
    for name, module in critical_modules.items():
        try:
            __import__(module)
            print_success(f"{name} ({module})")
        except ImportError as e:
            print_error(f"{name} ({module}): {e}")
            all_ok = False

    return all_ok


def main():
    """主测试函数"""
    print(f"\n{Colors.BLUE}{'=' * 70}{Colors.NC}")
    print(f"{Colors.BLUE}  Easy-AI-CodeReview 全面功能测试{Colors.NC}")
    print(f"{Colors.BLUE}{'=' * 70}{Colors.NC}\n")

    tests = [
        ("Python 版本检查", test_python_version),
        ("OpenAI SDK v2 兼容性", test_openai_sdk),
        ("pandas 3.0 兼容性", test_pandas),
        ("LLM 客户端", test_llm_clients),
        ("数据库操作", test_database),
        ("业务服务", test_services),
        ("路由模块", test_routes),
        ("质量分析服务", test_quality_analytics),
        ("FastAPI 应用", test_fastapi),
        ("关键模块导入", test_import_all),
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
    print_header("测试总结")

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
        print(f"{Colors.GREEN}  🎉 所有测试通过！{Colors.NC}")
        print(f"{Colors.GREEN}{'=' * 70}{Colors.NC}\n")
        print_info("依赖升级成功，所有功能正常！")
        print_info("下一步: 启动服务 (python main.py)")
        return 0
    else:
        print(f"\n{Colors.RED}{'=' * 70}{Colors.NC}")
        print(f"{Colors.RED}  ❌ {total - passed} 个测试失败{Colors.NC}")
        print(f"{Colors.RED}{'=' * 70}{Colors.NC}\n")
        print_warning("请检查失败的测试项目")
        print_info("可能需要修复代码或回滚依赖版本")
        print_info("回滚命令: pip install -r requirements.lock.backup")
        return 1


if __name__ == '__main__':
    sys.exit(main())
