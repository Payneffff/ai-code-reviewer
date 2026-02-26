"""
审查反馈相关路由
Review Feedback Routes
"""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.database.factory import DatabaseFactory
from src.utils.api_response import AppResponseModel
from src.utils.error_handler import handle_exception
from src.utils.log import logger

router = APIRouter()


# ==================== 请求模型 ====================


class FeedbackRequest(BaseModel):
    """反馈请求"""

    issue_id: int = Field(..., description="问题ID")
    status: str = Field(..., description="反馈状态 (accepted/rejected/false_positive)")
    note: str = Field(default="", description="反馈说明")


# ==================== API 路由 ====================


@router.post("/api/feedback/submit", summary="提交审查反馈")
async def submit_feedback(
    req: FeedbackRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """提交对审查问题的反馈

    Args:
        req: 反馈请求
        current_user: 当前用户

    Returns:
        操作结果
    """
    try:
        db = DatabaseFactory.create_database()

        # 更新问题反馈状态
        # 注意: 这里使用原始SQL更新,因为review_issues表可能在数据库中
        # 在实际实现中,应该添加专门的数据库方法
        await db.execute_query(
            """
            UPDATE review_issues
            SET feedback_status = %s,
                feedback_note = %s,
                feedback_author = %s,
                feedback_time = UNIX_TIMESTAMP()
            WHERE id = %s
        """,
            (req.status, req.note, current_user["username"], req.issue_id),
        )

        logger.info(f"收到反馈: issue_id={req.issue_id}, status={req.status}")

        return AppResponseModel(success=True, data={"message": "反馈已提交"})

    except Exception as e:
        logger.error(f"提交反馈失败: {e}")
        return handle_exception(e)


@router.get("/api/feedback/accuracy", summary="获取反馈准确率")
async def get_feedback_accuracy(
    days: int = 30,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取审查准确率统计

    Args:
        days: 统计天数
        current_user: 当前用户

    Returns:
        准确率统计数据
    """
    try:
        db = DatabaseFactory.create_database()

        # 计算准确率
        stats = await db.execute_query(
            """
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN feedback_status = 'accepted' THEN 1 ELSE 0 END) as accepted,
                SUM(CASE WHEN feedback_status = 'rejected' THEN 1 ELSE 0 END) as rejected,
                SUM(CASE WHEN feedback_status = 'false_positive' THEN 1 ELSE 0 END) as false_positive
            FROM review_issues
            WHERE created_at >= UNIX_TIMESTAMP(DATE_SUB(NOW(), INTERVAL %s DAY))
        """,
            (days,),
        )

        if not stats or len(stats) == 0:
            return AppResponseModel(
                success=True,
                data={
                    "total": 0,
                    "accepted": 0,
                    "rejected": 0,
                    "false_positive": 0,
                    "accuracy": 0,
                    "false_positive_rate": 0,
                },
            )

        total = stats[0].get("total") or 0
        accepted = stats[0].get("accepted") or 0
        rejected = stats[0].get("rejected") or 0
        false_positive = stats[0].get("false_positive") or 0

        accuracy = (accepted / total * 100) if total > 0 else 0
        false_positive_rate = (false_positive / total * 100) if total > 0 else 0

        return AppResponseModel(
            success=True,
            data={
                "total": total,
                "accepted": accepted,
                "rejected": rejected,
                "false_positive": false_positive,
                "accuracy": round(accuracy, 2),
                "false_positive_rate": round(false_positive_rate, 2),
            },
        )

    except Exception as e:
        logger.error(f"获取准确率失败: {e}")
        return handle_exception(e)
