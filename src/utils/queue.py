"""
异步队列处理模块
使用多进程模式处理后台任务
"""

import asyncio
import atexit
from multiprocessing import Process

from src.utils.log import logger

# 跟踪所有活动的子进程，用于资源清理
active_processes: dict[str, list[Process]] = {}


def _run_async_function(async_func, *args):
    """在子进程中运行异步函数的包装器"""
    asyncio.run(async_func(*args))


def handle_queue(function: callable, data: any, token: str, url: str, url_slug: str):
    """将任务放入队列（多进程模式）

    Args:
        function: 要执行的函数（可以是同步或异步函数）
        data: 函数参数
        token: 访问令牌
        url: Git 平台 URL
        url_slug: URL 标识符
    """
    # 使用守护进程，避免僵尸进程
    # 如果 function 是异步函数，使用包装器运行
    import inspect

    if inspect.iscoroutinefunction(function):
        process = Process(target=_run_async_function, args=(function, data, token, url, url_slug), daemon=True)
    else:
        process = Process(target=function, args=(data, token, url, url_slug), daemon=True)
    process.start()

    # 跟踪进程，用于监控和清理
    if url_slug not in active_processes:
        active_processes[url_slug] = []
    active_processes[url_slug].append(process)

    # 定期清理已完成的进程
    _cleanup_finished_processes(url_slug)


def _cleanup_finished_processes(url_slug: str = None):
    """
    清理已完成的进程，避免内存泄漏

    Args:
        url_slug: 指定要清理的项目 slug，如果为 None 则清理所有项目
    """
    slugs_to_clean = [url_slug] if url_slug else list(active_processes.keys())

    for slug in slugs_to_clean:
        if slug not in active_processes:
            continue

        # 移除已完成的进程
        active_processes[slug] = [p for p in active_processes[slug] if p.is_alive() and p.exitcode is None]

        # 如果列表为空，删除该 key
        if not active_processes[slug]:
            del active_processes[slug]


def cleanup_all_processes():
    """清理所有活动的子进程（应用退出时调用）"""
    logger.debug("正在清理所有子进程...")
    for url_slug, processes in active_processes.items():
        for process in processes:
            if process.is_alive():
                logger.debug(f"终止进程: {url_slug} (PID: {process.pid})")
                process.terminate()
                # 等待最多 5 秒让进程优雅退出
                process.join(timeout=5)
                # 如果还在运行，强制杀死
                if process.is_alive():
                    logger.warning(f"强制杀死进程: {url_slug} (PID: {process.pid})")
                    process.kill()
                    process.join(timeout=1)
    active_processes.clear()
    logger.debug("所有子进程已清理完成")


# 注册清理函数，确保程序退出时清理所有子进程
atexit.register(cleanup_all_processes)
