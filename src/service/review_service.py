import asyncio
from datetime import datetime, timezone

import pandas as pd

from src.database import DatabaseFactory, MergeRequestReviewData, PushReviewData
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
        """在新的事件循环中运行异步协程

        注意：这个方法不会创建真正的子进程，只是在新的事件循环中运行协程。
        它会在当前线程中创建新的数据库连接，避免与主事件循环冲突。

        Args:
            coro_factory: 返回协程的函数，接受 db 参数
        """
        import os

        from src.database.unified_impl import UnifiedDatabase

        required_vars = {
            "MYSQL_HOST": os.getenv("MYSQL_HOST"),
            "MYSQL_PORT": os.getenv("MYSQL_PORT"),
            "MYSQL_USERNAME": os.getenv("MYSQL_USERNAME"),
            "MYSQL_PASSWORD": os.getenv("MYSQL_PASSWORD"),
            "MYSQL_DATABASE": os.getenv("MYSQL_DATABASE"),
        }

        host = required_vars["MYSQL_HOST"]
        port = required_vars["MYSQL_PORT"]
        username = required_vars["MYSQL_USERNAME"]
        password = required_vars["MYSQL_PASSWORD"]
        database = required_vars["MYSQL_DATABASE"]

        database_url = f"mysql+aiomysql://{username}:{password}@{host}:{port}/{database}?charset=utf8mb4"

        async def _run():
            # 创建新的数据库实例，不使用单例（避免影响主进程）
            db = UnifiedDatabase(database_url=database_url)
            try:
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
            finally:
                await db.disconnect()

        try:
            return asyncio.run(_run())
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

    def insert_push_review_log(self, data: PushReviewData | dict) -> int:
        """插入推送审核日志，返回新插入记录的 ID"""

        async def _insert(db) -> int:
            return await db.insert_push_review_log(data)

        return self._run_in_subprocess(_insert)

    def update_push_review_log(self, log_id: int, updates: dict) -> bool:
        """更新 Push 审查记录"""

        async def _update(db):
            return await db.update_push_review_log(log_id, updates)

        return self._run_in_subprocess(_update)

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
