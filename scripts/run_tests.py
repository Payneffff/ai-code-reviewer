#!/usr/bin/env python
"""
运行所有测试并生成报告
"""

import os
import subprocess
import sys
import time
from pathlib import Path


# 颜色输出
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def print_header(text):
    print(f"{Colors.HEADER}{text}{Colors.ENDC}")


def print_success(text):
    print(f"{Colors.OKGREEN}✅ {text}{Colors.ENDC}")


def print_error(text):
    print(f"{Colors.FAIL}❌ {text}{Colors.ENDC}")


def print_info(text):
    print(f"{Colors.OKCYAN}ℹ️  {text}{Colors.ENDC}")


def print_warning(text):
    print(f"{Colors.WARNING}⚠️  {text}{Colors.ENDC}")


def run_command(command, description):
    """运行命令并返回结果"""
    print_info(f"运行: {description}")
    start_time = time.time()

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300  # 5分钟超时
        )

        elapsed = time.time() - start_time

        if result.returncode == 0:
            print_success(f"{description} 完成 (用时 {elapsed:.2f}s)")
            return True, result.stdout
        else:
            print_error(f"{description} 失败 (用时 {elapsed:.2f}s)")
            print(f"错误输出:\n{result.stderr}")
            return False, result.stderr

    except subprocess.TimeoutExpired:
        print_error(f"{description} 超时 (超过 300s)")
        return False, "超时"
    except Exception as e:
        print_error(f"{description} 异常: {str(e)}")
        return False, str(e)


def main():
    """主函数"""
    print_header("=" * 60)
    print_header(" AI Code Reviewer - 测试运行器 ")
    print_header("=" * 60)
    print()

    project_root = Path(__file__).parent.parent
    os.chdir(project_root)

    # 测试套件列表
    test_suites = [
        {
            "name": "后端单元测试",
            "command": "pytest tests/ -v --tb=short",
            "description": "运行后端单元测试"
        },
        {
            "name": "后端API路由测试",
            "command": "pytest tests/test_api_routes.py -v --tb=short",
            "description": "运行API路由集成测试"
        },
        {
            "name": "前端单元测试",
            "command": "cd web && npm test",
            "description": "运行前端组件测试"
        },
        {
            "name": "前端覆盖率测试",
            "command": "cd web && npm run test:coverage",
            "description": "运行前端测试并生成覆盖率报告"
        }
    ]

    print_info(f"找到 {len(test_suites)} 个测试套件")
    print()

    # 运行所有测试
    results = []
    for suite in test_suites:
        success, output = run_command(
            suite["command"],
            suite["description"]
        )
        results.append({
            "name": suite["name"],
            "success": success
        })

        # 如果测试失败，询问是否继续
        if not success:
            response = input("是否继续运行剩余测试? (y/n): ").strip().lower()
            if response != 'y':
                print_warning("测试被用户中断")
                break

    # 生成报告
    print()
    print_header("=" * 60)
    print_header(" 测试结果汇总 ")
    print_header("=" * 60)
    print()

    total = len(results)
    passed = sum(1 for r in results if r["success"])
    failed = total - passed

    for result in results:
        status = f"{Colors.OKGREEN}✓ 通过{Colors.ENDC}" if result["success"] else f"{Colors.FAIL}✗ 失败{Colors.ENDC}"
        print(f"{status} - {result['name']}")

    print()
    print_header("统计信息:")
    print(f"  总计: {total}")
    print(f"{Colors.OKGREEN}  通过: {passed}{Colors.ENDC}")
    print(f"{Colors.FAIL}  失败: {failed}{Colors.ENDC}")
    print(f"  通过率: {(passed/total*100):.1f}%")
    print()

    # 返回退出码
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
