"""
优先级队列系统
Phase 2 - 性能优化与审查加速

基于优先级的审查队列,支持动态并发控制
"""

import heapq
import time
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, field
from src.utils.log import logger
from src.service.review_queue import ReviewTask


class Priority(Enum):
    """审查优先级"""
    CRITICAL = 1  # 安全相关、Hotfix分支
    HIGH = 2      # 主分支、重要功能
    NORMAL = 3    # 普通开发分支
    LOW = 4       # 文档修改、格式调整


@dataclass(order=True)
class PriorityReviewTask(ReviewTask):
    """
    带优先级的审查任务

    继承自ReviewTask,添加优先级字段
    """
    priority: int = Priority.NORMAL.value
    weight: float = 0.0  # 权重分数(用于计算优先级)

    def __lt__(self, other):
        """用于堆排序"""
        return self.priority < other.priority


class PriorityReviewQueue:
    """
    优先级审查队列管理器

    功能:
    1. 优先级计算 - 基于分支、文件数量、用户角色
    2. 堆队列 - 自动按优先级排序
    3. 自适应并发 - 动态调整worker数量
    4. 统计信息 - 队列大小、等待时间等
    """

    def __init__(
        self,
        min_workers: int = 2,
        max_workers: int = 10,
        avg_review_time: int = 30
    ):
        """
        初始化优先级队列

        Args:
            min_workers: 最小并发数
            max_workers: 最大并发数
            avg_review_time: 平均每个文件审查时间(秒)
        """
        self.min_workers = min_workers
        self.max_workers = max_workers
        self.avg_review_time = avg_review_time

        # 使用堆实现的优先级队列
        self.queue: List[PriorityReviewTask] = []

        # 活跃任务
        self.active_tasks: Dict[str, PriorityReviewTask] = {}

        # 统计信息
        self.total_processed = 0
        self.total_created = 0

        # 自适应并发控制器
        self.current_workers = min_workers

    def calculate_priority(self, task: PriorityReviewTask) -> int:
        """
        计算任务优先级

        Args:
            task: 审查任务

        Returns:
            优先级分数(越小越优先)
        """
        score = 0

        # 1. 分支权重
        if task.branch:
            branch_lower = task.branch.lower()

            # Hotfix分支 - 最高优先级
            if 'hotfix' in branch_lower:
                score -= 50
            # 主分支 - 高优先级
            elif branch_lower in ['main', 'master']:
                score -= 30
            # Release分支 - 高优先级
            elif 'release' in branch_lower:
                score -= 25
            # Develop分支 - 中等优先级
            elif 'develop' in branch_lower or 'dev' in branch_lower:
                score -= 15
            # Feature分支 - 正常优先级
            elif 'feature' in branch_lower:
                score -= 10

        # 2. 文件数量权重 - 小任务优先
        file_count = len(task.file_paths) if task.file_paths else 1
        if file_count <= 3:
            score -= 10
        elif file_count <= 10:
            score -= 5

        # 3. 用户角色权重(可根据需要扩展)
        # 这里可以根据user_id查询用户角色
        # if self.is_important_user(task.user_id):
        #     score -= 20

        # 4. 时间权重 - 等待时间长的提升优先级
        wait_time = time.time() - task.created_at
        if wait_time > 300:  # 等待超过5分钟
            score -= int(wait_time / 60)  # 每分钟提升1级

        # 5. 确保优先级在有效范围内
        return max(Priority.LOW.value, min(Priority.CRITICAL.value, score))

    def enqueue(self, task: ReviewTask) -> int:
        """
        将任务加入队列

        Args:
            task: 审查任务

        Returns:
            队列位置
        """
        # 转换为优先级任务
        priority_task = PriorityReviewTask(
            task_id=task.task_id,
            project_id=task.project_id,
            branch=task.branch,
            file_paths=task.file_paths,
            user_id=task.user_id,
            created_at=task.created_at
        )

        # 计算优先级
        priority_task.priority = self.calculate_priority(priority_task)

        # 加入堆队列
        heapq.heappush(self.queue, priority_task)
        self.total_created += 1

        # 计算队列位置
        position = len(self.queue)

        logger.info(f"任务 {task.task_id} 加入队列, 优先级: {priority_task.priority}, 位置: {position}")

        return position

    def dequeue(self) -> Optional[PriorityReviewTask]:
        """
        从队列中取出最高优先级任务

        Returns:
            最高优先级任务,如果队列为空则返回None
        """
        if not self.queue:
            return None

        task = heapq.heappop(self.queue)
        self.active_tasks[task.task_id] = task

        logger.info(f"取出任务 {task.task_id}, 优先级: {task.priority}")

        return task

    def get_queue_status(self) -> Dict[str, Any]:
        """
        获取队列状态

        Returns:
            队列状态信息
        """
        queue_size = len(self.queue)
        active_count = len(self.active_tasks)

        # 计算预计等待时间
        estimated_wait = 0
        if queue_size > 0 and self.current_workers > 0:
            # 粗略估计: 队列大小 / 并发数 * 平均时间
            estimated_wait = (queue_size / self.current_workers) * self.avg_review_time

        # 队列使用率
        capacity = self.max_workers * 10  # 假设队列容量为max_workers * 10
        usage_rate = queue_size / capacity if capacity > 0 else 0

        return {
            "queue_size": queue_size,
            "active_count": active_count,
            "total_created": self.total_created,
            "total_processed": self.total_processed,
            "current_workers": self.current_workers,
            "estimated_wait_seconds": int(estimated_wait),
            "usage_rate": round(usage_rate * 100, 2)
        }

    def adjust_workers(self) -> int:
        """
        自适应调整并发数

        根据队列状态动态调整worker数量:
        - 队列积压 + 响应快 → 增加并发
        - 队列空闲 + 响应慢 → 减少并发

        Returns:
            调整后的worker数量
        """
        status = self.get_queue_status()
        queue_size = status["queue_size"]

        # 规则1: 队列积压,增加并发
        if queue_size > 10 and self.current_workers < self.max_workers:
            self.current_workers += 1
            logger.info(f"⚡ 增加并发数到 {self.current_workers}")

        # 规则2: 队列空闲,减少并发
        elif queue_size < 3 and self.current_workers > self.min_workers:
            self.current_workers -= 1
            logger.info(f"🔽 减少并发数到 {self.current_workers}")

        return self.current_workers

    def mark_task_complete(self, task_id: str, duration: float) -> None:
        """
        标记任务完成

        Args:
            task_id: 任务ID
            duration: 任务执行时间(秒)
        """
        if task_id in self.active_tasks:
            del self.active_tasks[task_id]
            self.total_processed += 1

            # 更新平均审查时间
            self.avg_review_time = int((self.avg_review_time + duration) / 2)

            logger.info(f"✅ 任务 {task_id} 完成, 耗时: {duration:.2f}秒")

            # 触发自适应调整
            self.adjust_workers()

    def cancel_task(self, task_id: str) -> bool:
        """
        取消排队中的任务

        Args:
            task_id: 任务ID

        Returns:
            是否成功取消
        """
        # 检查是否在队列中
        for i, task in enumerate(self.queue):
            if task.task_id == task_id:
                # 从队列中移除
                self.queue.pop(i)
                heapq.heapify(self.queue)

                logger.info(f"🗑️ 任务 {task_id} 已取消")
                return True

        # 检查是否在活跃任务中
        if task_id in self.active_tasks:
            logger.warning(f"⚠️ 任务 {task_id} 正在执行中,无法取消")
            return False

        logger.warning(f"⚠️ 任务 {task_id} 不存在")
        return False

    def get_top_tasks(self, n: int = 10) -> List[PriorityReviewTask]:
        """
        获取前N个最高优先级任务

        Args:
            n: 任务数量

        Returns:
            任务列表
        """
        # 复制队列避免修改原队列
        queue_copy = self.queue.copy()
        heapq.heapify(queue_copy)

        top_tasks = []
        for _ in range(min(n, len(queue_copy))):
            task = heapq.heappop(queue_copy)
            top_tasks.append(task)

        return top_tasks


# 全局单例
_global_priority_queue = None


def get_priority_queue() -> PriorityReviewQueue:
    """获取全局优先级队列实例"""
    global _global_priority_queue
    if _global_priority_queue is None:
        _global_priority_queue = PriorityReviewQueue()
    return _global_priority_queue
