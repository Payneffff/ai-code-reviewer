"""
异步工具模块
提供全局线程池和其他异步辅助功能
"""
import os
from concurrent.futures import ThreadPoolExecutor

# 全局线程池 - 用于执行同步阻塞操作
# 根据 CPU 核心数动态调整，避免创建过多线程
_global_executor = None


def get_global_executor() -> ThreadPoolExecutor:
    """
    获取全局线程池执行器

    使用单例模式，确保整个应用共享同一个线程池
    避免多个模块创建各自的线程池导致资源浪费

    Returns:
        ThreadPoolExecutor: 全局线程池执行器
    """
    global _global_executor
    if _global_executor is None:
        # 计算合适的线程数
        # 对于 I/O 密集型任务（如 LLM 调用），线程数可以大于 CPU 核心数
        cpu_count = os.cpu_count() or 1
        max_workers = min(32, cpu_count * 2 + 2)

        _global_executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="global_worker_"
        )
    return _global_executor


def shutdown_executor():
    """
    关闭全局线程池

    在应用关闭时调用，确保资源正确释放
    """
    global _global_executor
    if _global_executor is not None:
        _global_executor.shutdown(wait=True)
        _global_executor = None
