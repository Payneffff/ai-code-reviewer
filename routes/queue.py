"""
队列管理和增量审查 API
Phase 2 - 性能优化与审查加速
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from src.service.priority_queue import PriorityReviewQueue, get_priority_queue
from src.service.review_queue import ReviewQueue, ReviewTask
from src.utils.incremental_reviewer import IncrementalReviewer
from src.utils.log import logger
import time

router = APIRouter()

# 全局队列实例
priority_queue = get_priority_queue()
review_queue = ReviewQueue()
incremental_reviewer = IncrementalReviewer()


class EnqueueRequest(BaseModel):
    """入队请求"""
    project_id: int
    branch: str
    file_paths: List[str]
    user_id: str
    task_type: str = "file_review"  # file_review, chat_review


@router.get("/status", summary="获取队列状态")
async def get_queue_status() -> dict:
    """
    获取队列状态

    Returns:
        队列大小、活跃任务数、预计等待时间等
    """
    try:
        status = priority_queue.get_queue_status()

        return {
            "success": True,
            "data": status
        }
    except Exception as e:
        logger.error(f"获取队列状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/enqueue", summary="任务入队")
async def enqueue_task(request: EnqueueRequest) -> dict:
    """
    将任务加入队列

    Args:
        request: 入队请求

    Returns:
        队列位置
    """
    try:
        task = ReviewTask(
            task_id=f"task-{int(time.time() * 1000)}",
            project_id=request.project_id,
            branch=request.branch,
            file_paths=request.file_paths,
            user_id=request.user_id,
            created_at=time.time()
        )

        position = priority_queue.enqueue(task)

        return {
            "success": True,
            "data": {
                "task_id": task.task_id,
                "position": position,
                "estimated_wait_seconds": priority_queue.get_queue_status()["estimated_wait_seconds"]
            }
        }
    except Exception as e:
        logger.error(f"任务入队失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/cancel/{task_id}", summary="取消任务")
async def cancel_task(task_id: str) -> dict:
    """
    取消排队中的任务

    Args:
        task_id: 任务ID

    Returns:
        是否成功取消
    """
    try:
        success = priority_queue.cancel_task(task_id)

        return {
            "success": success,
            "message": "任务已取消" if success else "任务无法取消（可能正在执行或不存在）"
        }
    except Exception as e:
        logger.error(f"取消任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/top-tasks", summary="获取最高优先级任务")
async def get_top_tasks(n: int = 10) -> dict:
    """
    获取前N个最高优先级任务

    Args:
        n: 任务数量（默认10）

    Returns:
        任务列表
    """
    try:
        tasks = priority_queue.get_top_tasks(n=n)

        # 转换为字典格式
        task_list = []
        for task in tasks:
            task_list.append({
                "task_id": task.task_id,
                "project_id": task.project_id,
                "branch": task.branch,
                "file_paths": task.file_paths,
                "user_id": task.user_id,
                "priority": task.priority,
                "created_at": task.created_at
            })

        return {
            "success": True,
            "data": task_list
        }
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class DiffReviewRequest(BaseModel):
    """增量审查请求"""
    diff_content: str
    file_path: str
    context_lines: int = 10


@router.post("/incremental-review", summary="增量审查")
async def incremental_review(request: DiffReviewRequest) -> dict:
    """
    增量审查（仅审查变更部分）

    Args:
        request: 增量审查请求

    Returns:
        审查结果
    """
    try:
        # 解析 diff 块
        chunks = incremental_reviewer.parse_diff_chunks(request.diff_content)

        if not chunks:
            return {
                "success": True,
                "data": {
                    "message": "没有检测到代码变更",
                    "chunks": []
                }
            }

        # 创建上下文切片
        slices = incremental_reviewer.create_context_slices(
            chunks,
            context_lines=request.context_lines
        )

        # 并行审查
        results = incremental_reviewer.parallel_review(slices)

        return {
            "success": True,
            "data": {
                "chunks": chunks,
                "slices": slices,
                "results": results
            }
        }
    except Exception as e:
        logger.error(f"增量审查失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/concurrency", summary="获取并发信息")
async def get_concurrency_info() -> dict:
    """
    获取并发控制信息

    Returns:
        当前worker数、最小/最大并发数等
    """
    try:
        status = priority_queue.get_queue_status()

        return {
            "success": True,
            "data": {
                "current_workers": status["current_workers"],
                "min_workers": priority_queue.min_workers,
                "max_workers": priority_queue.max_workers,
                "avg_review_time": priority_queue.avg_review_time
            }
        }
    except Exception as e:
        logger.error(f"获取并发信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/adjust-workers", summary="调整并发数")
async def adjust_workers() -> dict:
    """
    手动触发并发数调整

    Returns:
        调整后的worker数量
    """
    try:
        new_workers = priority_queue.adjust_workers()

        return {
            "success": True,
            "data": {
                "current_workers": new_workers
            },
            "message": f"并发数已调整为 {new_workers}"
        }
    except Exception as e:
        logger.error(f"调整并发数失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cache-stats", summary="获取缓存统计")
async def get_cache_stats() -> dict:
    """
    获取缓存统计

    Returns:
        缓存命中率、大小等
    """
    try:
        from src.utils.review_cache import ReviewCache

        cache = ReviewCache()
        stats = cache.get_stats()

        return {
            "success": True,
            "data": stats
        }
    except Exception as e:
        logger.error(f"获取缓存统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/cache", summary="清空缓存")
async def clear_cache() -> dict:
    """
    清空缓存

    Returns:
        是否成功清空
    """
    try:
        from src.utils.review_cache import ReviewCache

        cache = ReviewCache()
        cache.clear()

        return {
            "success": True,
            "message": "缓存已清空"
        }
    except Exception as e:
        logger.error(f"清空缓存失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
