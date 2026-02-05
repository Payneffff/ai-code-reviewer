#!/usr/bin/env python3
"""
Easy-AI-CodeReview 主启动脚本

同时启动 API 服务（5001 端口）和 Dashboard 服务（5002 端口）

使用方法：
    python main.py

环境变量：
    SERVER_PORT=5001      API 服务端口
    UI_PORT=5002          Dashboard 服务端口
"""
import os
import sys
import time
import signal
import subprocess
import socket
from multiprocessing import Process
from dotenv import load_dotenv

# 加载环境变量
load_dotenv("config/.env")


def get_local_ip():
    """获取本机 IP 地址"""
    try:
        # 创建一个 UDP socket 连接到外部地址
        # 这不会实际发送数据，只是用来获取本机 IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            # 连接到一个外部地址（这里使用 Google DNS）
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except Exception:
        # 如果获取失败，返回 127.0.0.1
        return "127.0.0.1"


def print_banner(api_port="5001", ui_port="5002"):
    """打印启动横幅"""
    local_ip = get_local_ip()
    banner = f"""
╔══════════════════════════════════════════════════════════╗
║         Easy-AI-CodeReview 代码审查服务                   ║
╠══════════════════════════════════════════════════════════╣
║  API 服务:    http://{local_ip}:{api_port}                       ║
║  Dashboard:  http://{local_ip}:{ui_port}                       ║
╚══════════════════════════════════════════════════════════╝
    """
    print(banner)


def run_api_server():
    """启动 API 服务"""
    from api import api_app
    port = int(os.environ.get('SERVER_PORT', 5001))
    print(f"[API] 启动服务在端口 {port}...")
    api_app.run(host='0.0.0.0', port=port, debug=False)


def run_ui_server():
    """启动 Dashboard 服务"""
    from ui_server import ui_app
    port = int(os.environ.get('UI_PORT', 5002))
    print(f"[UI] 启动服务在端口 {port}...")
    ui_app.run(host='0.0.0.0', port=port, debug=False)


def check_configuration():
    """启动前检查配置"""
    print("\n[配置] 检查系统配置...")

    # 检查 .env 文件
    env_file = 'config/.env'
    if not os.path.exists(env_file):
        print(f"  ⚠ 警告: .env 文件不存在，将使用默认配置")
        print(f"  提示: 复制 config/.env.dist 到 config/.env 并配置")
    else:
        print(f"  ✓ .env 配置文件存在")

    # 检查 LLM 配置
    llm_provider = os.environ.get('LLM_PROVIDER', 'deepseek')
    print(f"  ✓ LLM 提供商: {llm_provider}")

    # 检查数据库
    db_type = os.environ.get('DATABASE_TYPE', 'sqlite')
    print(f"  ✓ 数据库类型: {db_type}")

    # 检查队列驱动
    queue_driver = os.environ.get('QUEUE_DRIVER', 'async')
    print(f"  ✓ 队列驱动: {queue_driver}")

    print("[配置] 配置检查完成\n")


def main():
    """主函数"""
    # 获取端口配置
    api_port = os.environ.get('SERVER_PORT', '5001')
    ui_port = os.environ.get('UI_PORT', '5002')
    local_ip = get_local_ip()

    print_banner(api_port, ui_port)

    # 检查配置
    check_configuration()

    print(f"[启动] 正在启动服务...")
    print(f"[启动] 本机 IP: {local_ip}")
    print(f"[启动] API 服务端口: {api_port}")
    print(f"[启动] UI 服务端口: {ui_port}")
    print(f"[启动] 按 Ctrl+C 停止所有服务\n")

    # 短暂延迟让用户看到信息
    time.sleep(1)

    # 创建进程
    api_process = Process(target=run_api_server, name='API-Server')
    ui_process = Process(target=run_ui_server, name='UI-Server')

    # 启动服务
    try:
        api_process.start()
        time.sleep(1)  # 错开启动时间
        ui_process.start()

        print("\n" + "=" * 60)
        print("✓ 所有服务已启动！")
        print("=" * 60)
        print(f"\n  API 服务:    http://{local_ip}:{api_port}")
        print(f"  Dashboard:  http://{local_ip}:{ui_port}")
        print(f"\n  Webhook URL: http://{local_ip}:{api_port}/review/webhook")
        print("\n按 Ctrl+C 停止所有服务\n")

        # 等待进程
        api_process.join()
        ui_process.join()

    except KeyboardInterrupt:
        print("\n\n[停止] 正在停止服务...")
        api_process.terminate()
        ui_process.terminate()

        # 等待进程结束
        api_process.join(timeout=5)
        ui_process.join(timeout=5)

        # 如果还没结束，强制杀死
        if api_process.is_alive():
            api_process.kill()
        if ui_process.is_alive():
            ui_process.kill()

        print("[停止] 所有服务已停止")
        sys.exit(0)


if __name__ == '__main__':
    main()
