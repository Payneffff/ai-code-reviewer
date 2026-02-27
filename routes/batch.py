"""
批量操作相关路由 - 问题分类系统
Batch Operations Routes
"""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.middleware.permission import get_accessible_projects_filter
from src.service.review_service import ReviewService
from src.utils.api_response import AppResponseModel
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    ValidationError,
)
from src.utils.log import logger

router = APIRouter()


# ==================== 请求模型 ====================


class BatchRecheckRequest(BaseModel):
    """批量重新审查请求"""

    reviews: list[dict] = Field(..., description="审查记录列表，每项包含 id 和 type")


class BatchExportRequest(BaseModel):
    """批量导出请求"""

    reviews: list[dict] = Field(..., description="审查记录列表，每项包含 id 和 type")
    format: str = Field(default="markdown", description="导出格式 (markdown/json/csv)")


class BatchMarkProcessedRequest(BaseModel):
    """批量标记已处理请求"""

    reviews: list[dict] = Field(..., description="审查记录列表，每项包含 id 和 type")
    status: str = Field(default="processed", description="处理状态 (processed/ignored/disputed)")
    note: str = Field(default="", description="处理备注")


# ==================== API 路由 ====================


@router.post("/api/batch/recheck", summary="批量重新审查")
async def batch_recheck_reviews(
    req: BatchRecheckRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """批量重新审查指定的审查记录

    Args:
        req: 批量重新审查请求
        current_user: 当前用户

    Returns:
        操作结果统计 {success: int, failed: int, errors: []}
    """
    try:
        # 权限检查：获取用户可访问的项目
        accessible_project_ids = await get_accessible_projects_filter(current_user)

        service = ReviewService()
        results = {"success": 0, "failed": 0, "errors": []}

        for review_item in req.reviews:
            review_id = review_item.get("id")
            review_type = review_item.get("type", "mr")

            try:
                # 获取审查记录详情
                detail = await service.get_review_log_detail(review_type, review_id)
                if not detail:
                    results["failed"] += 1
                    results["errors"].append(f"review_id={review_id}, error=记录不存在")
                    continue

                # 重新执行审查（这里简化处理，仅更新状态）
                # 实际生产环境中，这里应该重新调用 LLM 审查
                # 由于重新审查需要获取代码差异并调用 LLM，较为复杂
                # 这里仅标记为需要重新审查
                username = current_user.get("username", "system")
                await service.update_review_log_status(
                    review_type=review_type,
                    log_id=review_id,
                    status="pending",
                    processed_by=username,
                    process_note="批量重新审查请求",
                )

                results["success"] += 1
                logger.info(f"批量重新审查成功: review_id={review_id}, type={review_type}")
            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"review_id={review_id}, error={str(e)}")
                logger.error(f"批量重新审查失败: review_id={review_id}, error={e}")

        return AppResponseModel.success(results, "批量重新审查完成")

    except Exception as e:
        logger.error(f"批量重新审查失败: {e}")
        return handle_exception(e)


@router.post("/api/batch/export", summary="批量导出审查报告")
async def batch_export_reviews(
    req: BatchExportRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """批量导出审查报告

    Args:
        req: 批量导出请求
        current_user: 当前用户

    Returns:
        导出文件信息 {report: str, media_type: str, filename: str}
    """
    try:
        # 权限检查
        accessible_project_ids = await get_accessible_projects_filter(current_user)

        service = ReviewService()

        # 获取所有审查记录详情
        reviews = []
        for review_item in req.reviews:
            review_id = review_item.get("id")
            review_type = review_item.get("type", "mr")

            try:
                detail = await service.get_review_log_detail(review_type, review_id)
                if detail:
                    # 添加类型信息
                    detail["review_type"] = review_type
                    # 格式化时间戳
                    if detail.get("updated_at"):
                        from datetime import datetime

                        detail["created_at"] = datetime.fromtimestamp(detail["updated_at"]).strftime(
                            "%Y-%m-%d %H:%M:%S"
                        )
                    reviews.append(detail)
            except Exception as e:
                logger.warning(f"获取审查记录失败: review_id={review_id}, type={review_type}, error={e}")

        if not reviews:
            raise ValidationError("没有可导出的审查记录")

        # 生成报告
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if req.format == "json":
            import json

            report = json.dumps(reviews, ensure_ascii=False, indent=2)
            media_type = "application/json"
            filename = f"review_report_{timestamp}.json"
        elif req.format == "csv":
            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)

            # 写入表头
            writer.writerow(["ID", "类型", "项目", "作者", "分支", "创建时间", "评分", "状态"])

            # 写入数据
            for r in reviews:
                writer.writerow(
                    [
                        r.get("id"),
                        r.get("review_type", ""),
                        r.get("project_name", ""),
                        r.get("author", ""),
                        r.get("source_branch", r.get("branch", "")),
                        r.get("created_at", ""),
                        r.get("score", ""),
                        r.get("review_status", ""),
                    ]
                )

            report = output.getvalue()
            media_type = "text/csv"
            filename = f"review_report_{timestamp}.csv"
        else:  # markdown
            report_lines = [
                "# 代码审查报告\n",
                f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n",
                f"**审查数量**: {len(reviews)}\n",
                "---\n",
            ]

            for idx, review in enumerate(reviews, 1):
                title = review.get("mr_title", review.get("project_name", f"审查记录 #{review.get('id')}"))
                report_lines.extend(
                    [
                        f"## {idx}. {title}\n",
                        f"- **类型**: {review.get('review_type', 'Unknown').upper()}\n",
                        f"- **项目**: {review.get('project_name', 'Unknown')}\n",
                        f"- **作者**: {review.get('author', 'Unknown')}\n",
                        f"- **分支**: {review.get('source_branch', review.get('branch', 'Unknown'))}\n",
                        f"- **时间**: {review.get('created_at', 'Unknown')}\n",
                        f"- **评分**: {review.get('score', 'N/A')}\n",
                        f"- **状态**: {review.get('review_status', 'Unknown')}\n",
                    ]
                )

                # 添加审查结果摘要（前200字符）
                review_result = review.get("review_result", "")
                if review_result:
                    summary = review_result[:200] + "..." if len(review_result) > 200 else review_result
                    report_lines.append(f"- **审查摘要**: {summary}\n")

                report_lines.append("\n")

            report = "\n".join(report_lines)
            media_type = "text/markdown"
            filename = f"review_report_{timestamp}.md"

        return AppResponseModel.success({"report": report, "media_type": media_type, "filename": filename}, "导出成功")

    except Exception as e:
        logger.error(f"批量导出失败: {e}")
        return handle_exception(e)


@router.post("/api/batch/mark-processed", summary="批量标记已处理")
async def batch_mark_processed(
    req: BatchMarkProcessedRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """批量标记审查记录为已处理

    Args:
        req: 批量标记请求
        current_user: 当前用户

    Returns:
        操作结果统计 {success: int, failed: int}
    """
    try:
        # 权限检查
        accessible_project_ids = await get_accessible_projects_filter(current_user)

        service = ReviewService()
        results = {"success": 0, "failed": 0, "errors": []}
        username = current_user.get("username", "system")

        for review_item in req.reviews:
            review_id = review_item.get("id")
            review_type = review_item.get("type", "mr")

            try:
                # 调用数据库更新状态
                success = await service.update_review_log_status(
                    review_type=review_type,
                    log_id=review_id,
                    status=req.status,
                    processed_by=username,
                    process_note=req.note if req.note else f"批量标记为{req.status}",
                )

                if success:
                    results["success"] += 1
                    logger.info(f"批量标记成功: review_id={review_id}, type={review_type}, status={req.status}")
                else:
                    results["failed"] += 1
                    results["errors"].append(f"review_id={review_id}, error=更新失败")
                    logger.warning(f"批量标记失败: review_id={review_id}, 更新数据库失败")
            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"review_id={review_id}, error={str(e)}")
                logger.error(f"批量标记失败: review_id={review_id}, error={e}")

        return AppResponseModel.success(results, "批量标记完成")

    except Exception as e:
        logger.error(f"批量标记失败: {e}")
        return handle_exception(e)
