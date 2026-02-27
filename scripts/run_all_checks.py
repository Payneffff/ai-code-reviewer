#!/usr/bin/env python3
"""
运行所有检查
"""
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str) -> bool:
    """运行命令并返回是否成功"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"{'='*60}")
    
    result = subprocess.run(cmd, cwd=Path(__file__).parent.parent)
    
    if result.returncode != 0:
        print(f"❌ {description} failed")
        return False
    else:
        print(f"✅ {description} passed")
        return True


def main():
    """主函数"""
    print("\n" + "="*60)
    print("Running all code quality checks")
    print("="*60)
    
    checks = [
        (["uv", "run", "ruff", "check", "src/", "routes/"], "Ruff linting"),
        (["uv", "run", "ruff", "format", "--check", "src/", "routes/"], "Ruff formatting"),
        (["uv", "run", "python", "scripts/check_imports.py"], "Import validation"),
        (["uv", "run", "python", "scripts/check_async.py"], "Async call validation"),
    ]
    
    all_passed = True
    for cmd, description in checks:
        if not run_command(cmd, description):
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ All checks passed!")
        print("="*60)
        return 0
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        print("="*60)
        return 1


if __name__ == '__main__':
    sys.exit(main())
