import os
import atexit
from multiprocessing import Process
from typing import Dict, List

from redis import Redis
from rq import Queue

from src.utils.log import logger

queue_driver = os.getenv('QUEUE_DRIVER', 'async')

if queue_driver == 'rq':
    queues = {}
else:
    # 跟踪所有活动的子进程，用于资源清理
    active_processes: Dict[str, List[Process]] = {}


def handle_queue(function: callable, data: any, token: str, url: str, url_slug: str):
    if queue_driver == 'rq':
        if url_slug not in queues:
            redis_host = os.getenv('REDIS_HOST', '127.0.0.1')
            redis_port = os.getenv('REDIS_PORT', 6379)
            redis_password = os.getenv('REDIS_PASSWORD', None)
            redis_db = os.getenv('REDIS_DB', 0)

            logger.info(f'REDIS_HOST: {redis_host}，REDIS_PORT: {redis_port}，REDIS_DB: {redis_db}')

            # 创建 Redis 连接，支持密码认证
            if redis_password:
                redis_conn = Redis(
                    host=redis_host,
                    port=int(redis_port),
                    password=redis_password,
                    db=int(redis_db),
                    decode_responses=False
                )
            else:
                redis_conn = Redis(
                    host=redis_host,
                    port=int(redis_port),
                    db=int(redis_db),
                    decode_responses=False
                )

            queues[url_slug] = Queue(url_slug, connection=redis_conn)

        queues[url_slug].enqueue(function, data, token, url, url_slug)
    else:
        # 使用守护进程，避免僵尸进程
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
        active_processes[slug] = [
            p for p in active_processes[slug]
            if p.is_alive() and p.exitcode is None
        ]

        # 如果列表为空，删除该 key
        if not active_processes[slug]:
            del active_processes[slug]


def cleanup_all_processes():
    """清理所有活动的子进程（应用退出时调用）"""
    logger.info("正在清理所有子进程...")
    for url_slug, processes in active_processes.items():
        for process in processes:
            if process.is_alive():
                logger.info(f"终止进程: {url_slug} (PID: {process.pid})")
                process.terminate()
                # 等待最多 5 秒让进程优雅退出
                process.join(timeout=5)
                # 如果还在运行，强制杀死
                if process.is_alive():
                    logger.warning(f"强制杀死进程: {url_slug} (PID: {process.pid})")
                    process.kill()
                    process.join(timeout=1)
    active_processes.clear()
    logger.info("所有子进程已清理完成")


# 注册清理函数，确保程序退出时清理所有子进程
atexit.register(cleanup_all_processes)
