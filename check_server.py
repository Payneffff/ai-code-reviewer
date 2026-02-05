#!/usr/bin/env python3
"""
诊断脚本：检查服务器配置

检查 UI 服务器的模块化结构是否正确配置。
"""
import os
import sys
import socket
from pathlib import Path

# 常量配置
UI_PORT = 5002
REQUIRED_FILES = [
    'app.py',
    'server.py',
    'routes/__init__.py',
    'routes/auth.py',
    'routes/review.py',
    'routes/projects.py',
    'routes/frontend.py',
    'web/dist/index.html',
    'config/supervisord.app.conf',
    'config/.env.dist'
]

WEB_STATIC_PATTERNS = [
    'web/*.css',
    'web/assets/*.css',
]

KEY_ENV_VARS = [
    'UI_PORT',
    'REVIEW_STYLE',
    'DATABASE_TYPE',
    'LLM_PROVIDER',
]

def print_section(title: str):
    """打印分节标题"""
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)

def check_file_exists(file_path: str) -> bool:
    """检查单个文件是否存在"""
    exists = os.path.exists(file_path)
    status = "✓" if exists else "✗"
    print(f"{status} {file_path}")
    return exists

def check_files():
    """检查必要文件是否存在"""
    print_section("检查文件...")

    all_ok = True
    for file_path in REQUIRED_FILES:
        if not check_file_exists(file_path):
            all_ok = False

    # 检查静态资源文件（可选）
    print("\n静态资源文件（可选）:")
    for pattern in WEB_STATIC_PATTERNS:
        # 简单的 glob 匹配
        if '*' in pattern:
            directory = pattern.rsplit('/', 1)[0]
            ext = pattern.split('.')[-1]
            if os.path.exists(directory):
                files = [f for f in os.listdir(directory) if f.endswith(f'.{ext}')]
                if files:
                    print(f"  ✓ 找到 {len(files)} 个 {ext} 文件")
                else:
                    print(f"  ⚠ 未找到 {ext} 文件")
        else:
            check_file_exists(pattern)

    return all_ok

def check_imports():
    """检查必要的导入"""
    print_section("检查依赖...")

    dependencies = [
        ('flask', 'Flask'),
        ('pandas', 'pandas'),
    ]

    all_ok = True
    for module, name in dependencies:
        try:
            mod = __import__(module)
            version = getattr(mod, '__version__', 'unknown')
            print(f"✓ {name} {version}")
        except ImportError as e:
            print(f"✗ {name} 未安装: {e}")
            all_ok = False

    # 检查 ReviewService
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from src.service.review_service import ReviewService
        print("✓ ReviewService 可以导入")
    except ImportError as e:
        print(f"✗ ReviewService 导入失败: {e}")
        all_ok = False

    return all_ok

def check_database():
    """检查数据库文件"""
    print_section("检查数据库...")

    # 根据数据库类型检查
    db_type = os.environ.get('DATABASE_TYPE', 'sqlite').lower()

    if db_type == 'mysql':
        print("✓ 使用 MySQL 数据库")
        mysql_host = os.environ.get('MYSQL_HOST', 'localhost')
        mysql_port = os.environ.get('MYSQL_PORT', '3306')
        mysql_db = os.environ.get('MYSQL_DATABASE', 'ai_code_review')
        print(f"  连接: {mysql_host}:{mysql_port}/{mysql_db}")
        print(f"  提示: 请确保 MySQL 服务已启动并创建数据库")
        return True
    else:
        # SQLite
        db_path = os.environ.get('SQLITE_DB_PATH', 'data/data.db')
        db_file = Path(db_path)

    if db_file.exists():
        size = db_file.stat().st_size
        size_mb = size / (1024 * 1024)
        print(f"✓ 数据库文件存在: {db_path}")
        print(f"  大小: {size_mb:.2f} MB ({size:,} bytes)")
        return True
    else:
        print(f"⚠ 数据库文件不存在: {db_path}")
        print(f"  将在首次运行时自动创建")
        return True  # 不算错误，会自动创建

def check_environment():
    """检查环境变量配置"""
    print_section("检查环境配置...")

    # 检查 .env 文件
    env_file = 'config/.env'
    env_dist = 'config/.env.dist'

    if os.path.exists(env_file):
        print(f"✓ 找到 .env 配置文件: {env_file}")
    else:
        print(f"⚠ .env 文件不存在: {env_file}")
        if os.path.exists(env_dist):
            print(f"  提示: 请复制 {env_dist} 到 .env 并配置")

    # 检查关键环境变量
    print("\n关键环境变量:")
    for var in KEY_ENV_VARS:
        value = os.environ.get(var)
        if value:
            # 隐藏敏感信息
            if 'PASSWORD' in var or 'TOKEN' in var or 'KEY' in var:
                display_value = '*' * 8
            else:
                display_value = value
            print(f"  ✓ {var} = {display_value}")
        else:
            print(f"  ⚠ {var} 未设置（将使用默认值）")

    return True  # 环境变量不是致命错误

def check_server():
    """检查服务器配置"""
    print_section("检查服务器配置...")

    try:
        # 检查新的模块化结构
        checks = []

        # 检查 app.py
        try:
            with open('app.py', 'r', encoding='utf-8') as f:
                content = f.read()
            checks.append(('Flask' in content and 'create_app' in content, "app.py 包含 Flask 应用工厂"))
        except FileNotFoundError:
            checks.append((False, "app.py 文件存在"))

        # 检查 routes 目录
        import os
        routes_dir = 'routes'
        if os.path.exists(routes_dir):
            route_files = [f for f in os.listdir(routes_dir) if f.endswith('.py') and f != '__init__.py']
            checks.append((len(route_files) > 0, f"routes/ 目录存在 ({len(route_files)} 个路由模块)"))
        else:
            checks.append((False, "routes/ 目录存在"))

        # 检查 server.py
        try:
            with open('server.py', 'r', encoding='utf-8') as f:
                content = f.read()
            checks.append(('app' in content and 'app.run' in content, "server.py 入口文件正确"))
        except FileNotFoundError:
            checks.append((False, "server.py 文件存在"))

        # 检查前端构建目录
        web_dist = 'web/dist'
        checks.append((os.path.exists(web_dist), f"前端构建目录存在 ({web_dist})"))

        all_ok = True
        for check, desc in checks:
            status = "✓" if check else "✗"
            print(f"{status} {desc}")
            if not check:
                all_ok = False

    except Exception as e:
        print(f"✗ 检查失败: {e}")
        return False

    return all_ok

def check_port_connectivity():
    """检查端口连通性"""
    print_section("检查端口连通性...")

    port = int(os.environ.get('UI_PORT', UI_PORT))
    host = '127.0.0.1'

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()

        if result == 0:
            print(f"✓ 端口 {port} 已开启（服务正在运行）")
            return True
        else:
            print(f"⚠ 端口 {port} 未开启（服务未运行）")
            print(f"  这是正常的，如果你还没有启动服务")
            return True  # 不算错误
    except socket.error as e:
        print(f"✗ 端口检查失败: {e}")
        return False

def check_supervisord():
    """检查 supervisord 配置"""
    print_section("检查 supervisord 配置...")

    config_file = 'config/supervisord.app.conf'

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read()

        checks = [
            ('[program:ui_server]' in content or '[program:server]' in content, "包含 server 配置"),
            ('ui_server.py' in content or 'server.py' in content, "server 启动命令"),
            ('autostart=true' in content, "自动启动已启用"),
            ('autorestart=true' in content, "自动重启已启用"),
        ]

        all_ok = True
        for check, desc in checks:
            status = "✓" if check else "✗"
            print(f"{status} {desc}")
            if not check:
                all_ok = False

    except Exception as e:
        print(f"✗ 检查失败: {e}")
        return False

    return all_ok

def main():
    print("\n" + "=" * 50)
    print("服务器诊断工具")
    print("=" * 50 + "\n")

    # 执行所有检查
    results = []
    results.append(("文件检查", check_files()))
    results.append(("依赖检查", check_imports()))
    results.append(("数据库检查", check_database()))
    results.append(("环境配置", check_environment()))
    results.append(("服务器配置", check_server()))
    results.append(("端口连通性", check_port_connectivity()))
    results.append(("supervisord 配置", check_supervisord()))

    # 汇总结果
    print_section("诊断结果")

    all_ok = True
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
        if not result:
            all_ok = False

    # 建议
    print_section("建议")

    if all_ok:
        print("✓ 所有关键检查通过！")
        print("\n启动服务：")
        print("  本地运行: python server.py")
        print("  或使用:   python main.py")
        print("  Docker:   docker-compose up -d")
        print("\n如果仍然无法访问，请检查：")
        print("  1. 服务是否正在运行: docker-compose ps 或 ps aux | grep server")
        print("  2. 端口是否被占用: lsof -i :5002 或 netstat -tuln | grep 5002")
        print("  3. 防火墙设置: 确保 5002 端口开放")
        print("  4. 查看日志: docker-compose logs app 或 tail -f /var/log/supervisor/*.log")
    else:
        print("✗ 发现问题，请根据上述检查结果修复")

    print("=" * 50 + "\n")

if __name__ == '__main__':
    main()

