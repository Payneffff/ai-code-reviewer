"""
异步队列处理模块
使用 asyncio 任务队列处理后台任务（替代多进程，提高效率）
"""

import asyncio
import os
from typing import Callable

from src.utils.log import logger

# 并发控制信号量（限制同时运行的任务数）
MAX_CONCURRENT_TASKS = int(os.getenv("MAX_CONCURRENT_TASKS", "10"))
_task_semaphore = asyncio.Semaphore(MAX_CONCURRENT_TASKS)

# 跟踪所有活动的任务
active_tasks: set[asyncio.Task] = set()


async def _run_async_task(async_func: Callable, data: any, token: str, url: str, url_slug: str):
    """在后台运行异步任务

    Args:
        async_func: 异步函数
        data: 函数参数
        token: 访问令牌
        url: Git 平台 URL
        url_slug: URL 标识符
    """
    async with _task_semaphore:
        try:
            logger.debug(f"开始执行任务: {url_slug}")
            await async_func(data, token, url, url_slug)
            logger.debug(f"任务执行完成: {url_slug}")
        except Exception as e:
            logger.error(
                f"任务执行失败: {url_slug}",
                exc_info=True,
                extra={
                    "extra_data": {
                        "url_slug": url_slug,
                        "error_type": type(e).__name__,
                        "error_message": str(e)[:200],
                    }
                },
            )


def handle_queue(function: Callable, data: any, token: str, url: str, url_slug: str):
    """将任务放入队列（异步任务模式）

    Args:
        function: 要执行的异步函数
        data: 函数参数
        token: 访问令牌
        url: Git 平台 URL
        url_slug: URL 标识符
    """
    import inspect

    if not inspect.iscoroutinefunction(function):
        logger.error(f"只支持异步函数，{function.__name__} 不是异步函数")
        return

    # 创建后台任务
    task = asyncio.create_task(_run_async_task(function, data, token, url, url_slug))

    # 跟踪任务
    active_tasks.add(task)

    # 任务完成后自动清理
    task.add_done_callback(active_tasks.discard)

    logger.debug(
        f"任务已加入队列: {url_slug}, 当前活动任务数: {len(active_tasks)}, "
        f"并发限制: {MAX_CONCURRENT_TASKS}"
    )


def get_queue_status() -> dict:
    """获取队列状态

    Returns:
        dict: 包含活动任务数、并发限制等信息
    """
    return {
        "active_tasks": len(active_tasks),
        "max_concurrent_tasks": MAX_CONCURRENT_TASKS,
        "available_slots": MAX_CONCURRENT_TASKS - len([t for t in active_tasks if not t.done()]),
    }
