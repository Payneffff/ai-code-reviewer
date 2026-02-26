"""
质量分析和趋势预测 API
Phase 3 - 数据洞察与质量分析
"""

from typing import Any

from api_exception import APIException
from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.service.quality_analytics_service import QualityAnalyticsService, TrendPredictor
from src.utils.api_response import AppResponseModel
from src.utils.error_codes import UnknownError
from src.utils.error_handler import handle_exception
from src.utils.exceptions import DatabaseError, ValidationError
from src.utils.log import logger

router = APIRouter()


# ==================== 响应模型 ====================


class QualitySummaryResponse(BaseModel):
    """质量概览响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: dict[str, Any] = Field(..., description="质量概览数据")


class QualityTrendsResponse(BaseModel):
    """质量趋势响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: dict[str, Any] = Field(..., description="趋势数据")


class TeamMetricsResponse(BaseModel):
    """团队效能响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: list[dict[str, Any]] = Field(..., description="团队成员效能数据")


class IssueDistributionResponse(BaseModel):
    """问题分布响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: dict[str, Any] = Field(..., description="问题分布数据")


class QualityAlertsResponse(BaseModel):
    """质量预警响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: list[dict[str, Any]] = Field(..., description="预警列表")


class FileAnalysisResponse(BaseModel):
    """文件质量分析响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: list[dict[str, Any]] = Field(..., description="高风险文件列表")


class CoverageRateResponse(BaseModel):
    """审查覆盖率响应模型"""

    success: bool = Field(..., description="请求是否成功")
    data: dict[str, Any] = Field(..., description="覆盖率数据")


# 服务实例
quality_service = QualityAnalyticsService()
trend_predictor = TrendPredictor()


@router.get("/summary", summary="获取质量概览")
async def get_quality_summary(days: int = 30, project_id: int | None = None):
    """
    获取质量概览

    Args:
        days: 统计天数（默认30天）
        project_id: 项目ID（可选，用于过滤）

    Returns:
        包含质量评分、问题统计、趋势数据的响应对象

    Raises:
        HTTPException: 当获取质量概览失败时抛出 500 错误
    """
    try:
        summary = quality_service.get_quality_summary(days=days)

        # 如果指定了项目，过滤数据
        if project_id:
            # TODO: 添加项目过滤逻辑
            pass

        return AppResponseModel.success(summary, "获取成功")
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取质量概览")
    except Exception as e:
        logger.error(f"获取质量概览失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/trends", summary="获取质量趋势")
async def get_quality_trends(days: int = 30, project_id: int | None = None):
    """
    获取质量趋势

    Args:
        days: 统计天数（默认30天）
        project_id: 项目ID（可选）

    Returns:
        包含趋势数据、预测结果的响应对象

    Raises:
        HTTPException: 当获取质量趋势失败时抛出 500 错误
    """
    try:
        # 获取历史数据
        historical_data = quality_service.get_bug_trend(days=days)

        # 预测未来趋势
        prediction = trend_predictor.predict_bug_trend(historical_data=historical_data, future_days=7)

        # 检测质量下降
        recent_scores = quality_service.get_recent_quality_scores(days=7)
        degradation = trend_predictor.detect_quality_degradation(recent_scores)

        return AppResponseModel.success(
            {"historical": historical_data, "prediction": prediction, "degradation": degradation}, "获取成功"
        )
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取质量趋势")
    except Exception as e:
        logger.error(f"获取质量趋势失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/team-metrics", summary="获取团队效能排行")
async def get_team_metrics(days: int = 30, limit: int = 10):
    """
    获取团队效能排行

    Args:
        days: 统计天数（默认30天）
        limit: 返回数量限制（默认10）

    Returns:
        包含团队成员效能排行的响应对象

    Raises:
        HTTPException: 当获取团队效能失败时抛出 500 错误
    """
    try:
        metrics = quality_service.get_team_metrics(days=days)

        # 限制返回数量
        metrics = metrics[:limit]

        return AppResponseModel.success(metrics, "获取成功")
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取团队效能")
    except Exception as e:
        logger.error(f"获取团队效能失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/issue-distribution", summary="获取问题分布")
async def get_issue_distribution(days: int = 30, project_id: int | None = None):
    """
    获取问题分布

    Args:
        days: 统计天数（默认30天）
        project_id: 项目ID（可选）

    Returns:
        包含按类型和严重程度的分布数据的响应对象

    Raises:
        HTTPException: 当获取问题分布失败时抛出 500 错误
    """
    try:
        # 获取问题分布
        distribution = quality_service.get_issue_distribution(days=days)

        return AppResponseModel.success(distribution, "获取成功")
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取问题分布")
    except Exception as e:
        logger.error(f"获取问题分布失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/alerts", summary="获取质量预警")
async def get_quality_alerts(threshold: float = 10.0):
    """
    获取质量预警

    Args:
        threshold: 下降率阈值（百分比，默认10%）

    Returns:
        包含预警列表的响应对象

    Raises:
        HTTPException: 当获取质量预警失败时抛出 500 错误
    """
    try:
        alerts = []

        # 检测质量下降
        recent_scores = quality_service.get_recent_quality_scores(days=7)
        degradation = trend_predictor.detect_quality_degradation(recent_scores)

        if degradation["is_degrading"]:
            alerts.append(
                {
                    "level": "warning" if degradation["degradation_rate"] < 20 else "critical",
                    "title": "代码质量持续下降",
                    "description": f"最近7天质量评分下降{degradation['degradation_rate']:.1f}%，请关注代码审查质量",
                }
            )

        # 检测覆盖率不足
        summary = quality_service.get_quality_summary(days=30)
        coverage_rate = summary.get("coverage_rate", 0)

        if coverage_rate < 90:
            alerts.append(
                {
                    "level": "info",
                    "title": "审查覆盖率略低",
                    "description": f"当前审查覆盖率为{coverage_rate:.1f}%，建议提升至90%以上",
                }
            )

        # 检测误报率过高
        false_positive_rate = summary.get("false_positive_rate", 0)
        if false_positive_rate > 15:
            alerts.append(
                {
                    "level": "warning",
                    "title": "误报率偏高",
                    "description": f"当前误报率为{false_positive_rate:.1f}%，建议优化审查提示词或添加更多误报规则",
                }
            )

        return AppResponseModel.success(alerts, "获取成功")
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取质量预警")
    except Exception as e:
        logger.error(f"获取质量预警失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/file-analysis", summary="获取文件质量分析")
async def get_file_analysis(project_id: int, days: int = 30):
    """
    获取文件质量分析

    Args:
        project_id: 项目ID
        days: 统计天数（默认30天）

    Returns:
        包含高风险文件排行的响应对象

    Raises:
        HTTPException: 当获取文件分析失败时抛出 500 错误
    """
    try:
        # 获取文件级别的质量分析
        analysis = quality_service.get_file_quality_analysis(project_id=project_id, days=days)

        return AppResponseModel.success(analysis, "获取成功")
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取文件分析")
    except Exception as e:
        logger.error(f"获取文件分析失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/coverage-rate", summary="获取审查覆盖率")
async def get_coverage_rate(days: int = 30):
    """
    获取审查覆盖率

    Args:
        days: 统计天数（默认30天）

    Returns:
        包含覆盖率数据的响应对象

    Raises:
        HTTPException: 当获取覆盖率失败时抛出 500 错误
    """
    try:
        summary = quality_service.get_quality_summary(days=days)
        coverage_rate = summary.get("coverage_rate", 0)

        return AppResponseModel.success(
            {
                "coverage_rate": coverage_rate,
                "total_commits": summary.get("total_commits", 0),
                "reviewed_commits": summary.get("reviewed_commits", 0),
            },
            "获取成功",
        )
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取覆盖率")
    except Exception as e:
        logger.error(f"获取覆盖率失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/top-files", summary="获取Top问题文件")
async def get_top_files(days: int = 30, limit: int = 10, project_id: int | None = None):
    """
    获取Top问题文件

    Args:
        days: 统计天数（默认30天）
        limit: 返回数量限制（默认10）
        project_id: 项目ID（可选）

    Returns:
        包含Top问题文件的响应对象

    Raises:
        HTTPException: 当获取Top问题文件失败时抛出 500 错误
    """
    try:
        # 获取Top问题文件数据
        top_files = quality_service.get_top_files(days=days, limit=limit)

        return AppResponseModel.success(top_files, "获取成功")
    except (DatabaseError, ValidationError) as e:
        raise handle_exception(e, "获取Top问题文件")
    except Exception as e:
        logger.error(f"获取Top问题文件失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)

