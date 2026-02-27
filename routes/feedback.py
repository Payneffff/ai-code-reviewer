"""
审查反馈相关路由
Review Feedback Routes
"""

import time
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.database.factory import DatabaseFactory
from src.utils.api_response import AppResponseModel
from src.utils.error_handler import handle_exception
from src.utils.log import logger

router = APIRouter()


class FeedbackRequest(BaseModel):
    """反馈请求"""

    issue_id: int = Field(..., description="问题ID")
    status: str = Field(..., description="反馈状态 (accepted/rejected/false_positive)")
    note: str = Field(default="", description="反馈说明")


@router.post("/api/feedback/submit", summary="提交审查反馈")
async def submit_feedback(
    req: FeedbackRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """提交对审查问题的反馈"""
    try:
        db = DatabaseFactory.get_instance()

        query = """
            UPDATE review_issues
            SET feedback_status = :status,
                feedback_note = :note,
                feedback_author = :author,
                feedback_time = :feedback_time,
                updated_at = :updated_at
            WHERE id = :issue_id
        """
        current_time = int(time.time())
        values = {
            "status": req.status,
            "note": req.note,
            "author": current_user["username"],
            "feedback_time": current_time,
            "updated_at": current_time,
            "issue_id": req.issue_id,
        }
        await db._execute(query, values)

        logger.info(f"收到反馈: issue_id={req.issue_id}, status={req.status}")

        return AppResponseModel.success({"message": "反馈已提交"}, "提交成功")

    except Exception as e:
        logger.error(f"提交反馈失败: {e}")
        return handle_exception(e)


@router.get("/api/feedback/accuracy", summary="获取反馈准确率")
async def get_feedback_accuracy(
    days: int = 30,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取审查准确率统计"""
    try:
        db = DatabaseFactory.get_instance()

        start_time = int(time.time()) - (days * 24 * 60 * 60)

        query = """
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN feedback_status = 'accepted' THEN 1 ELSE 0 END) as accepted,
                SUM(CASE WHEN feedback_status = 'rejected' THEN 1 ELSE 0 END) as rejected,
                SUM(CASE WHEN feedback_status = 'false_positive' THEN 1 ELSE 0 END) as false_positive
            FROM review_issues
            WHERE created_at >= :start_time
        """
        result = await db._fetch_one(query, {"start_time": start_time})

        if not result:
            return AppResponseModel.success(
                {
                    "total": 0,
                    "accepted": 0,
                    "rejected": 0,
                    "false_positive": 0,
                    "accuracy": 0,
                    "false_positive_rate": 0,
                },
                "查询成功",
            )

        total = result["total"] if result and "total" in result else 0
        accepted = result["accepted"] if result and "accepted" in result else 0
        rejected = result["rejected"] if result and "rejected" in result else 0
        false_positive = result["false_positive"] if result and "false_positive" in result else 0

        accuracy = (accepted / total * 100) if total > 0 else 0
        false_positive_rate = (false_positive / total * 100) if total > 0 else 0

        return AppResponseModel.success(
            {
                "total": total,
                "accepted": accepted,
                "rejected": rejected,
                "false_positive": false_positive,
                "accuracy": round(accuracy, 2),
                "false_positive_rate": round(false_positive_rate, 2),
            },
            "查询成功",
        )

    except Exception as e:
        logger.error(f"获取准确率失败: {e}")
        return handle_exception(e)


@router.get("/api/feedback/trend", summary="获取反馈趋势数据")
async def get_feedback_trend(
    days: int = 30,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取反馈趋势数据"""
    try:
        db = DatabaseFactory.get_instance()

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
        rows = await db._fetch_all(query, {"start_time": start_time})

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

        return AppResponseModel.success(trend_data, "查询成功")

    except Exception as e:
        logger.error(f"获取趋势数据失败: {e}")
        return handle_exception(e)
