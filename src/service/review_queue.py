"""
审查队列管理器
支持多用户并发审查的队列机制
"""
import threading
import time
import logging
from queue import Queue, Empty
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class ReviewTask:
    """审查任务"""

    def __init__(
        self,
        task_id: str,
        project_id: int,
        branch: str,
        file_paths: list,
        user_id: str,
        created_at: float
    ):
        self.task_id = task_id
        self.project_id = project_id
        self.branch = branch
        self.file_paths = file_paths
        self.user_id = user_id
        self.created_at = created_at
        self.started_at: Optional[float] = None
        self.completed_at: Optional[float] = None
        self.status = "queued"  # queued, processing, completed, failed


class ReviewQueue:
    """审查队列管理器（单例模式）"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        # 配置
        self.max_concurrent = 3  # 最大并发审查数
        self.avg_review_time = 30  # 平均每个文件审查时间（秒）

        # 队列
        self.queue: Queue[ReviewTask] = Queue()
        self.active_tasks: Dict[str, ReviewTask] = {}  # task_id -> ReviewTask

        # 统计
        self.completed_count = 0
        self.total_count = 0

        # 后台工作线程
        self.worker_thread = None
        self.running = False

        self._initialized = True
        logger.info("ReviewQueue initialized with max_concurrent=%d", self.max_concurrent)

    def start(self):
        """启动队列处理"""
        if self.running:
            logger.warning("ReviewQueue is already running")
            return

        self.running = True
        self.worker_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.worker_thread.start()
        logger.info("ReviewQueue worker started")

    def stop(self):
        """停止队列处理"""
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        logger.info("ReviewQueue worker stopped")

    def enqueue(self, task: ReviewTask) -> int:
        """
        加入队列

        Args:
            task: 审查任务

        Returns:
            队列位置（从0开始）
        """
        # 先检查是否已在队列中
        for existing_task in list(self.active_tasks.values()):
            if existing_task.task_id == task.task_id:
                logger.warning(f"Task {task.task_id} already exists")
                return -1

        queue_size = self.queue.qsize()
        self.queue.put(task)
        self.total_count += 1

        logger.info(f"Task {task.task_id} enqueued, position: {queue_size}")
        return queue_size

    def get_queue_position(self, task_id: str) -> Optional[int]:
        """
        获取任务在队列中的位置

        Args:
            task_id: 任务 ID

        Returns:
            队列位置（-1 表示不存在或正在处理）
        """
        # 检查是否在活跃任务中
        if task_id in self.active_tasks:
            return -1  # 正在处理中

        # 检查队列中的位置
        temp_list = []
        position = 0
        found = False

        try:
            while True:
                task = self.queue.get_nowait()
                temp_list.append(task)
                if task.task_id == task_id:
                    found = True
                    break
                position += 1
        except Empty:
            pass

        # 放回队列
        for task in temp_list:
            self.queue.put(task)

        return position if found else None

    def get_queue_status(self) -> Dict[str, Any]:
        """
        获取队列状态

        Returns:
            队列状态信息
        """
        # 计算预计等待时间
        queued_count = self.queue.qsize()
        active_count = len(self.active_tasks)

        # 预计等待时间 = 队列中任务数 * 平均时间 / 并发数
        estimated_wait = 0
        if queued_count > 0:
            estimated_wait = (queued_count * self.avg_review_time) / max(self.max_concurrent, 1)

        return {
            "queue_size": queued_count,
            "active_count": active_count,
            "max_concurrent": self.max_concurrent,
            "estimated_wait_seconds": int(estimated_wait),
            "completed_count": self.completed_count,
            "total_count": self.total_count,
            "active_tasks": [
                {
                    "task_id": task.task_id,
                    "user_id": task.user_id,
                    "started_at": task.started_at,
                    "elapsed": int(time.time() - task.started_at) if task.started_at else 0
                }
                for task in self.active_tasks.values()
            ]
        }

    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务

        Args:
            task_id: 任务 ID

        Returns:
            是否成功取消
        """
        # 检查活跃任务
        if task_id in self.active_tasks:
            logger.warning(f"Cannot cancel active task {task_id}")
            return False

        # 检查队列中的任务
        temp_list = []
        found = False

        try:
            while True:
                task = self.queue.get_nowait()
                if task.task_id == task_id:
                    found = True
                    break
                temp_list.append(task)
        except Empty:
            pass

        # 放回队列
        for task in temp_list:
            self.queue.put(task)

        if found:
            logger.info(f"Task {task_id} cancelled")
            return True

        return False

    def _process_queue(self):
        """后台处理队列（工作线程）"""
        logger.info("Queue processing started")

        while self.running:
            try:
                # 等待任务或检查运行状态
                try:
                    task = self.queue.get(timeout=1)
                except Empty:
                    continue

                # 等待直到有可用的并发槽位
                while len(self.active_tasks) >= self.max_concurrent and self.running:
                    time.sleep(0.5)

                if not self.running:
                    # 放回任务
                    self.queue.put(task)
                    break

                # 开始处理任务
                task.status = "processing"
                task.started_at = time.time()
                self.active_tasks[task.task_id] = task

                logger.info(f"Processing task {task.task_id}, active: {len(self.active_tasks)}/{self.max_concurrent}")

                # 这里应该通知前端开始审查
                # 实际的审查逻辑会在 file_review.py 中处理
                # 我们只是标记任务为"处理中"，让 API 轮询状态

            except Exception as e:
                logger.error(f"Error processing queue: {e}")

        logger.info("Queue processing stopped")

    def complete_task(self, task_id: str):
        """
        标记任务完成（由 file_review.py 调用）

        Args:
            task_id: 任务 ID
        """
        if task_id in self.active_tasks:
            task = self.active_tasks.pop(task_id)
            task.status = "completed"
            task.completed_at = time.time()
            self.completed_count += 1

            # 更新平均审查时间
            if task.started_at:
                duration = task.completed_at - task.started_at
                # 简单的移动平均
                self.avg_review_time = int(0.9 * self.avg_review_time + 0.1 * duration)

            logger.info(f"Task {task_id} completed in {duration:.1f}s")

    def fail_task(self, task_id: str):
        """
        标记任务失败

        Args:
            task_id: 任务 ID
        """
        if task_id in self.active_tasks:
            task = self.active_tasks.pop(task_id)
            task.status = "failed"
            logger.error(f"Task {task_id} failed")

    def is_task_ready(self, task_id: str) -> bool:
        """
        检查任务是否可以开始审查（到达队首且有空闲槽位）

        Args:
            task_id: 任务 ID

        Returns:
            是否可以开始
        """
        if task_id not in self.active_tasks:
            return False

        # 检查是否是队列中的任务
        # 这个方法需要配合 enqueue 使用，实际逻辑会简化
        return True


# 全局队列实例
review_queue = ReviewQueue()
