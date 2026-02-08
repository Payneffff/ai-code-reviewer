"""
队列管理和增量审查 API
Phase 2 - 性能优化与审查加速
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from src.service.priority_queue import PriorityReviewQueue, get_priority_queue
from src.service.review_queue import ReviewQueue, ReviewTask
from src.utils.incremental_reviewer import IncrementalReviewer
from src.utils.log import logger
from src.utils.exceptions import DatabaseError, ValidationError, ConfigurationError
from src.utils.error_handler import handle_exception
import time

router = APIRouter()

# 全局队列实例
priority_queue = get_priority_queue()
review_queue = ReviewQueue()
incremental_reviewer = IncrementalReviewer()


# ==================== 响应模型 ====================

class QueueStatusResponse(BaseModel):
    """队列状态响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, Any] = Field(..., description="队列状态数据")


class EnqueueResponse(BaseModel):
    """入队响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, Any] = Field(..., description="入队结果")
    message: Optional[str] = Field(None, description="附加消息")


class TaskListResponse(BaseModel):
    """任务列表响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: List[Dict[str, Any]] = Field(..., description="任务列表")


class IncrementalReviewResponse(BaseModel):
    """增量审查响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, Any] = Field(..., description="审查结果")


class ConcurrencyInfoResponse(BaseModel):
    """并发信息响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, Any] = Field(..., description="并发信息")
    message: Optional[str] = Field(None, description="附加消息")


class CacheStatsResponse(BaseModel):
    """缓存统计响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, Any] = Field(..., description="缓存统计")


class ClearCacheResponse(BaseModel):
    """清空缓存响应模型"""
    success: bool = Field(..., description="请求是否成功")
    message: str = Field(..., description="操作结果消息")


# ==================== 请求模型 ====================

class EnqueueRequest(BaseModel):
    """入队请求"""
    project_id: int = Field(..., description="项目ID")
    branch: str = Field(..., description="分支名称")
    file_paths: List[str] = Field(..., description="文件路径列表")
    user_id: str = Field(..., description="用户ID")
    task_type: str = Field(default="file_review", description="任务类型")


class DiffReviewRequest(BaseModel):
    """增量审查请求"""
    diff_content: str = Field(..., description="Diff 内容")
    file_path: str = Field(..., description="文件路径")
    context_lines: int = Field(default=10, description="上下文行数")


# ==================== API 路由 ====================

@router.get("/status", response_model=QueueStatusResponse, summary="获取队列状态")
async def get_queue_status() -> QueueStatusResponse:
    """
    获取队列状态

    Returns:
        包含队列大小、活跃任务数、预计等待时间等的响应对象

    Raises:
        HTTPException: 当获取队列状态失败时抛出 500 错误
    """
    try:
        status = priority_queue.get_queue_status()

        return {
            "success": True,
            "data": status
        }
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "获取队列状态")
    except Exception as e:
        logger.error(f"获取队列状态失败: {e}")
        raise HTTPException(status_code=500, detail="获取队列状态失败")


@router.post("/enqueue", response_model=EnqueueResponse, summary="任务入队")
async def enqueue_task(request: EnqueueRequest) -> EnqueueResponse:
    """
    将任务加入队列

    Args:
        request: 入队请求，包含项目ID、分支、文件路径等

    Returns:
        包含任务ID、队列位置、预计等待时间的响应对象

    Raises:
        HTTPException: 当任务入队失败时抛出 500 错误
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
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "任务入队")
    except Exception as e:
        logger.error(f"任务入队失败: {e}")
        raise HTTPException(status_code=500, detail="任务入队失败")


@router.delete("/cancel/{task_id}", response_model=EnqueueResponse, summary="取消任务")
async def cancel_task(task_id: str) -> EnqueueResponse:
    """
    取消排队中的任务

    Args:
        task_id: 任务ID

    Returns:
        包含取消结果的响应对象

    Raises:
        HTTPException: 当取消任务失败时抛出 500 错误
    """
    try:
        success = priority_queue.cancel_task(task_id)

        return {
            "success": success,
            "message": "任务已取消" if success else "任务无法取消（可能正在执行或不存在）"
        }
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "取消任务")
    except Exception as e:
        logger.error(f"取消任务失败: {e}")
        raise HTTPException(status_code=500, detail="取消任务失败")


@router.get("/top-tasks", response_model=TaskListResponse, summary="获取最高优先级任务")
async def get_top_tasks(n: int = 10) -> TaskListResponse:
    """
    获取前N个最高优先级任务

    Args:
        n: 任务数量（默认10）

    Returns:
        包含任务列表的响应对象

    Raises:
        HTTPException: 当获取任务列表失败时抛出 500 错误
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
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "获取任务列表")
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务列表失败")


@router.post("/incremental-review", response_model=IncrementalReviewResponse, summary="增量审查")
async def incremental_review(request: DiffReviewRequest) -> IncrementalReviewResponse:
    """
    增量审查（仅审查变更部分）

    Args:
        request: 增量审查请求，包含 diff 内容、文件路径等

    Returns:
        包含审查结果的响应对象

    Raises:
        HTTPException: 当增量审查失败时抛出 500 错误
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
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "增量审查")
    except Exception as e:
        logger.error(f"增量审查失败: {e}")
        raise HTTPException(status_code=500, detail="增量审查失败")


@router.get("/concurrency", response_model=ConcurrencyInfoResponse, summary="获取并发信息")
async def get_concurrency_info() -> ConcurrencyInfoResponse:
    """
    获取并发控制信息

    Returns:
        包含当前worker数、最小/最大并发数等的响应对象

    Raises:
        HTTPException: 当获取并发信息失败时抛出 500 错误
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
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "获取并发信息")
    except Exception as e:
        logger.error(f"获取并发信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取并发信息失败")


@router.post("/adjust-workers", response_model=ConcurrencyInfoResponse, summary="调整并发数")
async def adjust_workers() -> ConcurrencyInfoResponse:
    """
    手动触发并发数调整

    Returns:
        包含调整后worker数量的响应对象

    Raises:
        HTTPException: 当调整并发数失败时抛出 500 错误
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
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "调整并发数")
    except Exception as e:
        logger.error(f"调整并发数失败: {e}")
        raise HTTPException(status_code=500, detail="调整并发数失败")


@router.get("/cache-stats", response_model=CacheStatsResponse, summary="获取缓存统计")
async def get_cache_stats() -> CacheStatsResponse:
    """
    获取缓存统计

    Returns:
        包含缓存命中率、大小等的响应对象

    Raises:
        HTTPException: 当获取缓存统计失败时抛出 500 错误
    """
    try:
        from src.utils.review_cache import ReviewCache

        cache = ReviewCache()
        stats = cache.get_stats()

        return {
            "success": True,
            "data": stats
        }
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "获取缓存统计")
    except Exception as e:
        logger.error(f"获取缓存统计失败: {e}")
        raise HTTPException(status_code=500, detail="获取缓存统计失败")


@router.delete("/cache", response_model=ClearCacheResponse, summary="清空缓存")
async def clear_cache() -> ClearCacheResponse:
    """
    清空缓存

    Returns:
        包含操作结果的响应对象

    Raises:
        HTTPException: 当清空缓存失败时抛出 500 错误
    """
    try:
        from src.utils.review_cache import ReviewCache

        cache = ReviewCache()
        cache.clear()

        return {
            "success": True,
            "message": "缓存已清空"
        }
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "清空缓存")
    except Exception as e:
        logger.error(f"清空缓存失败: {e}")
        raise HTTPException(status_code=500, detail="清空缓存失败")
