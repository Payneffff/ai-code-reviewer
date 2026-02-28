"""
审查反馈相关路由
Review Feedback Routes
"""

import time
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.service.feedback_service import FeedbackService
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
        service = FeedbackService()
        await service.submit_feedback(
            issue_id=req.issue_id,
            status=req.status,
            note=req.note,
            author=current_user["username"],
        )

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
        service = FeedbackService()
        result = await service.get_feedback_accuracy(days=days)

        # 添加 false_positive_rate 计算
        total = result.get("total", 0)
        false_positive = result.get("false_positive", 0)
        false_positive_rate = (false_positive / total * 100) if total > 0 else 0

        result["false_positive_rate"] = round(false_positive_rate, 2)

        return AppResponseModel.success(result, "查询成功")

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
        service = FeedbackService()
        trend_data = await service.get_feedback_trend(days=days)
        return AppResponseModel.success(trend_data, "查询成功")

    except Exception as e:
        logger.error(f"获取趋势数据失败: {e}")
        return handle_exception(e)
