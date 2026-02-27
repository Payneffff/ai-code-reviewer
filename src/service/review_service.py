import asyncio
from datetime import datetime, timezone

import pandas as pd

from src.database import DatabaseFactory, MergeRequestReviewData, PushReviewData
from src.database.factory import mark_as_subprocess
from src.utils.log import logger


class ReviewService:
    """审查服务"""

    def __init__(self):
        self._db = None

    @property
    def db(self):
        """延迟初始化数据库连接，确保在正确的进程/事件循环中创建"""
        if self._db is None:
            self._db = DatabaseFactory.create_database()
        return self._db

    @staticmethod
    async def init_db():
        """初始化数据库"""
        db = DatabaseFactory.create_database()
        await db.init_db()

    async def _ensure_connection(self):
        """确保数据库连接已建立"""
        if not self.db.database.is_connected:
            await self.db.connect()

    def _run_in_subprocess(self, coro_factory):
        """在子进程中安全地运行异步协程

        子进程需要重新建立数据库连接，因为连接池不能跨进程共享。

        Args:
            coro_factory: 返回协程的函数，接受 db 参数
        """

        async def _run():
            try:
                mark_as_subprocess()
                db = DatabaseFactory.create_database()
                await db.connect()
                result = await coro_factory(db)
                return result
            except Exception as e:
                logger.error(
                    "数据库操作失败",
                    exc_info=True,
                    extra={"extra_data": {
                        "operation": "database_query",
                        "error_type": type(e).__name__,
                    }}
                )
                raise

        try:
            asyncio.run(_run())
        except Exception as e:
            logger.error(
                "子进程数据库操作失败",
                exc_info=True,
                extra={"extra_data": {
                    "operation": "subprocess_database_query",
                    "error_type": type(e).__name__,
                }}
            )
            raise

    def insert_mr_review_log(self, data: MergeRequestReviewData | dict) -> int:
        """插入合并请求审核日志，返回新插入记录的 ID"""

        async def _insert(db):
            return await db.insert_mr_review_log(data)

        return self._run_in_subprocess(_insert)

    def update_mr_review_log(self, log_id: int, updates: dict) -> bool:
        """更新 MR 审查记录"""

        async def _update(db):
            return await db.update_mr_review_log(log_id, updates)

        return self._run_in_subprocess(_update)

    async def get_mr_review_logs(
        self,
        authors=None,
        project_names=None,
        status=None,
        updated_at_gte=None,
        updated_at_lte=None,
        limit=50,
        offset=0,
    ) -> tuple[pd.DataFrame, int]:
        """获取合并请求审核日志"""
        await self._ensure_connection()
        return await self.db.get_mr_review_logs(
            authors=authors,
            project_names=project_names,
            status=status,
            updated_at_gte=updated_at_gte,
            updated_at_lte=updated_at_lte,
            limit=limit,
            offset=offset,
        )

    def insert_push_review_log(self, data: PushReviewData | dict):
        """插入推送审核日志"""

        async def _insert(db):
            await db.insert_push_review_log(data)

        self._run_in_subprocess(_insert)

    async def get_push_review_logs(
        self,
        authors=None,
        project_names=None,
        status=None,
        updated_at_gte=None,
        updated_at_lte=None,
        limit=50,
        offset=0,
    ) -> tuple[pd.DataFrame, int]:
        """获取推送审核日志"""
        await self._ensure_connection()
        return await self.db.get_push_review_logs(
            authors=authors,
            project_names=project_names,
            status=status,
            updated_at_gte=updated_at_gte,
            updated_at_lte=updated_at_lte,
            limit=limit,
            offset=offset,
        )

    async def insert_file_review_log(
        self,
        project_id: int,
        project_name: str,
        user_id: str,
        branch: str,
        file_paths: list[str],
        review_result: str,
        score: float,
        additions: int = 0,
        deletions: int = 0,
    ) -> int:
        """插入文件审查记录"""
        await self._ensure_connection()
        created_at = int(datetime.now(timezone.utc).timestamp())
        return await self.db.insert_file_review_log(
            project_id=project_id,
            project_name=project_name,
            user_id=user_id,
            branch=branch,
            file_paths=file_paths,
            review_result=review_result,
            score=score,
            additions=additions,
            deletions=deletions,
            created_at=created_at,
        )

    async def get_file_review_logs(
        self,
        project_id: int | None = None,
        user_id: str | None = None,
        branch: str | None = None,
        status: str | None = None,
        project_names: list[str] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """获取文件审查记录"""
        await self._ensure_connection()
        return await self.db.get_file_review_logs(
            project_id=project_id,
            user_id=user_id,
            branch=branch,
            status=status,
            project_names=project_names,
            limit=limit,
            offset=offset,
        )

    async def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
        """获取审查记录详情"""
        await self._ensure_connection()
        return await self.db.get_review_log_detail(review_type, log_id)

    async def update_review_log_status(
        self, review_type: str, log_id: int, status: str, processed_by: str, process_note: str | None = None
    ) -> bool:
        """更新审查日志的处理状态"""
        await self._ensure_connection()
        return await self.db.update_review_log_status(
            review_type=review_type, log_id=log_id, status=status, processed_by=processed_by, process_note=process_note
        )
