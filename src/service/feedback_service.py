"""
审查反馈服务
Review Feedback Service

处理用户对审查问题的反馈
"""

import time
from typing import Any

from src.database.factory import DatabaseFactory
from src.utils.log import logger


class FeedbackService:
    """审查反馈服务"""

    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    async def submit_feedback(
        self,
        issue_id: int,
        status: str,
        note: str,
        author: str,
    ) -> bool:
        """
        提交对审查问题的反馈

        Args:
            issue_id: 问题ID
            status: 反馈状态 (accepted/rejected/false_positive)
            note: 反馈说明
            author: 反馈作者

        Returns:
            是否提交成功
        """
        try:
            current_time = int(time.time())
            query = """
                UPDATE review_issues
                SET feedback_status = :status,
                    feedback_note = :note,
                    feedback_author = :author,
                    feedback_time = :feedback_time,
                    updated_at = :updated_at
                WHERE id = :issue_id
            """
            values = {
                "status": status,
                "note": note,
                "author": author,
                "feedback_time": current_time,
                "updated_at": current_time,
                "issue_id": issue_id,
            }
            await self.db.database.execute(query, values)
            logger.debug(f"收到反馈: issue_id={issue_id}, status={status}")
            return True
        except Exception as e:
            logger.error(f"提交反馈失败: {e}")
            raise

    async def get_feedback_accuracy(self, days: int = 30) -> dict[str, Any]:
        """
        获取审查准确率统计

        Args:
            days: 统计天数

        Returns:
            准确率统计数据
        """
        try:
            start_time = int(time.time()) - (days * 24 * 60 * 60)

            query = """
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN feedback_status = 'accepted' THEN 1 ELSE 0 END) as accepted,
                    SUM(CASE WHEN feedback_status = 'rejected' THEN 1 ELSE 0 END) as rejected,
                    SUM(CASE WHEN feedback_status = 'false_positive' THEN 1 ELSE 0 END) as false_positive
                FROM review_issues
                WHERE feedback_time >= :start_time
            """
            result = await self.db.database.fetch_one(query, {"start_time": start_time})

            if result and result["total"] > 0:
                accuracy = round((result["accepted"] / result["total"]) * 100, 2)
            else:
                accuracy = 0.0

            return {
                "total": result["total"] if result else 0,
                "accepted": result["accepted"] if result else 0,
                "rejected": result["rejected"] if result else 0,
                "false_positive": result["false_positive"] if result else 0,
                "accuracy": accuracy,
            }
        except Exception as e:
            logger.error(f"获取反馈准确率失败: {e}")
            raise

    async def get_feedback_trend(self, days: int = 30) -> list[dict]:
        """
        获取反馈趋势数据

        Args:
            days: 统计天数

        Returns:
            反馈趋势数据
        """
        try:
            import time

            start_time = int(time.time()) - (days * 24 * 60 * 60)

            query = """
                SELECT
                    DATE(FROM_UNIXTIME(created_at)) as date,
                    COUNT(*) as total_issues,
                    SUM(CASE WHEN feedback_status = 'accepted' THEN 1 ELSE 0 END) as accepted_issues,
                    SUM(CASE WHEN feedback_status = 'rejected' THEN 1 ELSE 0 END) as rejected_issues,
                    SUM(CASE WHEN feedback_status = 'false_positive' THEN 1 ELSE 0 END) as false_positive_issues
                FROM review_issues
                WHERE created_at >= :start_time
                GROUP BY DATE(FROM_UNIXTIME(created_at))
                ORDER BY date
            """
            rows = await self.db.database.fetch_all(query, {"start_time": start_time})

            trend_data = []
            if rows:
                for row in rows:
                    trend_data.append(
                        {
                            "date": str(row["date"] if "date" in row else ""),
                            "total_issues": row["total_issues"] if "total_issues" in row else 0,
                            "accepted_issues": row["accepted_issues"] if "accepted_issues" in row else 0,
                            "rejected_issues": row["rejected_issues"] if "rejected_issues" in row else 0,
                            "false_positive_issues": row["false_positive_issues"] if "false_positive_issues" in row else 0,
                        }
                    )

            return trend_data
        except Exception as e:
            logger.error(f"获取趋势数据失败: {e}")
            raise

    async def get_feedback_list(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        """
        获取反馈列表

        Args:
            limit: 限制数量
            offset: 偏移量

        Returns:
            反馈列表
        """
        try:
            query = """
                SELECT
                    id,
                    issue_type,
                    severity,
                    title,
                    feedback_status,
                    feedback_note,
                    feedback_author,
                    feedback_time
                FROM review_issues
                WHERE feedback_status IS NOT NULL
                ORDER BY feedback_time DESC
                LIMIT :limit OFFSET :offset
            """
            results = await self.db.database.fetch_all(query, {"limit": limit, "offset": offset})
            return [dict(row) for row in results] if results else []
        except Exception as e:
            logger.error(f"获取反馈列表失败: {e}")
            raise
