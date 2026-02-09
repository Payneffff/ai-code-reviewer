#!/usr/bin/env python
"""
依赖升级脚本 (Python 版本)
用途：升级 Python 依赖到最新版本
使用方法：python scripts/maintenance/upgrade_dependencies.py
"""

import subprocess
import sys
from pathlib import Path


class Colors:
    """ANSI 颜色代码"""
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


def run_command(cmd: list, description: str) -> bool:
    """运行命令"""
    print(f"🔄 {description}...")
    try:
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True
        )
        print_success(f"{description} 完成")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"{description} 失败")
        print(f"错误: {e.stderr}")
        return False


def check_python_version() -> bool:
    """检查 Python 版本"""
    print_header("检查 Python 版本")

    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    print(f"当前 Python 版本: {version_str}")

    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print_error("Python 版本过低！")
        print_info("要求: Python >= 3.10")
        print_info(f"实际: Python {version_str}")
        print("\n请升级 Python 版本：")
        print("  - 推荐: Python 3.11 或 3.13")
        print("  - 下载: https://www.python.org/downloads/")
        return False

    print_success(f"Python 版本符合要求: {version_str}")
    return True


def create_virtualenv() -> bool:
    """创建虚拟环境"""
    print_header("虚拟环境设置")

    venv_path = Path("venv")

    if venv_path.exists():
        print_info("虚拟环境已存在")
        return True

    print("📦 创建虚拟环境...")
    if not run_command([sys.executable, "-m", "venv", "venv"], "创建虚拟环境"):
        return False

    print_success("虚拟环境创建成功")
    return True


def backup_dependencies():
    """备份当前依赖"""
    print_header("备份当前依赖")

    if Path("requirements.lock").exists():
        import shutil
        shutil.copy("requirements.lock", "requirements.lock.backup")
        print_success("已备份到 requirements.lock.backup")
    else:
        # 生成当前的依赖列表
        run_command([sys.executable, "-m", "pip", "freeze"], "生成依赖快照")
        subprocess.run(
            [sys.executable, "-m", "pip", "freeze"],
            stdout=open("requirements.lock.backup", "w")
        )
        print_success("已保存当前依赖到 requirements.lock.backup")


def upgrade_pip():
    """升级 pip"""
    print_header("升级 pip")

    return run_command(
        [sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
        "升级 pip"
    )


def upgrade_dependencies():
    """升级依赖"""
    print_header("升级项目依赖")

    print("📦 这可能需要几分钟时间，请耐心等待...\n")

    return run_command(
        [sys.executable, "-m", "pip", "install", "--upgrade", "-r", "requirements.txt"],
        "升级依赖"
    )


def generate_lock_file():
    """生成依赖锁文件"""
    print_header("生成依赖锁文件")

    with open("requirements.lock", "w") as f:
        subprocess.run(
            [sys.executable, "-m", "pip", "freeze"],
            stdout=f,
            text=True
        )

    print_success("已生成 requirements.lock")
    return True


def verify_dependencies():
    """验证依赖"""
    print_header("验证关键依赖")

    packages = {
        'fastapi': '0.128.4',
        'uvicorn': '0.40.0',
        'openai': '2.17.0',
        'pandas': '3.0.0',
        'python-gitlab': '8.0.0'
    }

    all_ok = True
    for pkg, _min_version in packages.items():
        try:
            mod = __import__(pkg.replace('-', '_'))
            version = getattr(mod, '__version__', 'unknown')
            print_success(f"{pkg}: {version}")
        except ImportError:
            print_error(f"{pkg}: 导入失败")
            all_ok = False

    return all_ok


def main():
    """主函数"""
    print(f"\n{Colors.BLUE}{'=' * 60}{Colors.NC}")
    print(f"{Colors.BLUE}  AI Code Reviewer 依赖升级脚本{Colors.NC}")
    print(f"{Colors.BLUE}{'=' * 60}{Colors.NC}\n")

    # 1. 检查 Python 版本
    if not check_python_version():
        return 1

    # 2. 创建虚拟环境
    if not create_virtualenv():
        return 1

    # 3. 备份当前依赖
    backup_dependencies()

    # 4. 升级 pip
    if not upgrade_pip():
        return 1

    # 5. 升级依赖
    if not upgrade_dependencies():
        print_error("\n依赖升级失败！")
        print("请查看错误信息，可能需要手动解决冲突")
        return 1

    # 6. 生成锁文件
    generate_lock_file()

    # 7. 验证依赖
    if not verify_dependencies():
        print_error("\n依赖验证失败！")
        return 1

    # 成功
    print(f"\n{Colors.GREEN}{'=' * 60}{Colors.NC}")
    print(f"{Colors.GREEN}  🎉 依赖升级完成！{Colors.NC}")
    print(f"{Colors.GREEN}{'=' * 60}{Colors.NC}\n")

    print("下一步：")
    print("  1. 运行测试: python scripts/test/test_dependencies.py")
    print("  2. 启动服务: python main.py")
    print()
    print("如果有问题，可以恢复备份：")
    print("  pip install -r requirements.lock.backup")
    print()

    return 0


if __name__ == '__main__':
    sys.exit(main())
