"""
审查日志相关路由
"""

from typing import Any

import pandas as pd
from api_exception import APIException
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from routes.constants import (
    DEFAULT_DAYS,
    DEFAULT_LIMIT,
    DEFAULT_PAGE_SIZE,
    MAX_DAYS,
    MAX_LIMIT,
    MAX_PAGE_SIZE,
    MIN_DAYS,
    MIN_PAGE_SIZE,
)
from src.middleware.permission import get_accessible_projects_filter
from src.service.review_service import ReviewService
from src.service.trend_service import TrendService
from src.utils.api_response import AppResponseModel
from src.utils.error_codes import InvalidRequest, NotFound, UnknownError
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    AuthenticationError,
    ConfigurationError,
    DatabaseError,
    GitPlatformError,
    RecordNotFoundError,
    ReviewError,
    ValidationError,
)
from src.utils.log import logger
from src.utils.messaging.dingtalk_markdown import DingTalkMarkdownCleaner
from src.utils.pandas_helper import clean_dataframe_for_json

router = APIRouter()


# ==================== 请求模型 ====================


class UpdateReviewLogStatusRequest(BaseModel):
    """更新审查日志状态请求模型"""

    type: str = Field(..., description="审查类型 (mr/push/file)")
    status: str = Field(..., description="状态 (pending/processed)")
    process_note: str = Field(default="", description="处理备注")


# ==================== API 路由 ====================


@router.get("/api/review/logs", summary="获取审查日志")
async def get_review_logs(
    type: str = Query(default="push", description="审查类型 (push/mr/file)"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=MIN_PAGE_SIZE,
        le=MAX_PAGE_SIZE,
        description="每页大小",
    ),
    authors: list[str] | None = Query(default=None, description="作者列表"),
    project_names: list[str] | None = Query(default=None, description="项目名称列表"),
    user_ids: list[str] | None = Query(default=None, description="用户 ID 列表（仅文件审查）"),
    status: str | None = Query(default=None, description="状态 (pending/processed)"),
    updated_at_gte: int | None = Query(default=None, description="更新时间起始（时间戳）"),
    updated_at_lte: int | None = Query(default=None, description="更新时间结束（时间戳）"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取审查日志数据（支持分页）

    Args:
        type: 审查类型 (push/mr/file)
        page: 页码（从 1 开始）
        page_size: 每页大小（最大 100）
        authors: 作者筛选列表
        project_names: 项目名称筛选列表
        user_ids: 用户 ID 筛选列表（仅文件审查使用）
        status: 状态筛选
        updated_at_gte: 更新时间起始（Unix 时间戳）
        updated_at_lte: 更新时间结束（Unix 时间戳）
        current_user: 当前登录用户（dict，包含 username、role、user_id）

    Returns:
        包含审查日志列表和分页信息的响应对象

    Raises:
        HTTPException: 当审查类型无效时抛出 400 错误
        HTTPException: 当获取审查日志失败时抛出 500 错误
    """
    try:
        # 验证审查类型
        if type not in ["push", "mr", "file"]:
            raise APIException(error_code=InvalidRequest(), http_status_code=400)

        # 验证状态参数
        if status and status not in ["pending", "processed"]:
            raise APIException(error_code=InvalidRequest(), http_status_code=400)

        # 获取用户可访问的项目列表（数据权限隔离）
        accessible_project_ids = await get_accessible_projects_filter(current_user)

        # 如果用户不是管理员且没有可访问的项目，返回空结果
        if accessible_project_ids is not None and len(accessible_project_ids) == 0:
            return AppResponseModel.paginated_with_stats(
                data=[],
                total=0,
                page=page,
                page_size=page_size,
                stats={
                    "total_pages": 0,
                    "average_score": 0.0,
                },
                message="查询成功",
            )

        offset = (page - 1) * page_size

        # 根据类型获取数据
        if type == "push":
            df, total = await ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset,
            )
        elif type == "mr":
            df, total = await ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset,
            )
        else:  # file
            df, total = await ReviewService().get_file_review_logs(
                user_id=user_ids[0] if user_ids else None,
                status=status,
                project_names=project_names,
                limit=page_size,
                offset=offset,
            )

        # 转换数据格式
        if df.empty:
            return AppResponseModel.paginated_with_stats(
                data=[],
                total=total,
                page=page,
                page_size=page_size,
                stats={
                    "total_pages": 0,
                    "average_score": 0,
                },
                message="查询成功",
            )

        # 时间戳直接返回，不格式化（由前端使用 dayjs 处理）

        # 数据权限过滤：如果用户不是管理员，过滤无权访问的项目
        if accessible_project_ids is not None and "project_id" in df.columns:
            # 根据可访问的项目 ID 过滤数据
            df = df[df["project_id"].isin(accessible_project_ids)].copy()
            # 更新总数（过滤后）
            total = len(df)

        # 格式化代码变更
        if "additions" in df.columns and "deletions" in df.columns:
            df["delta"] = df.apply(
                lambda row: (
                    f"+{int(row['additions'])}  -{int(row['deletions'])}"
                    if not pd.isna(row["additions"]) and not pd.isna(row["deletions"])
                    else ""
                ),
                axis=1,
            )

        # 清洗数据
        records = clean_dataframe_for_json(df)

        # 计算统计信息
        average_score = df["score"].mean() if "score" in df.columns and not df.empty else 0

        # 计算总页数
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        return AppResponseModel.paginated_with_stats(
            data=records,
            total=total,
            page=page,
            page_size=page_size,
            stats={
                "total_pages": total_pages,
                "average_score": (float(average_score) if not pd.isna(average_score) else 0),
            },
            message="查询成功",
        )

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ):
        raise
    except Exception as e:
        logger.error(f"Failed to get review logs: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/api/review/logs/{log_id}", summary="获取审查日志详情")
async def get_review_log_detail(
    log_id: int,
    type: str = Query(default="mr", description="审查类型 (mr/push/file)"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取审查记录详情

    Args:
        log_id: 日志 ID
        type: 审查类型 (mr/push/file)
        current_user: 当前登录用户

    Returns:
        包含审查日志详情的响应对象

    Raises:
        HTTPException: 当审查类型无效时抛出 400 错误
        HTTPException: 当审查日志不存在时抛出 404 错误
        HTTPException: 当获取详情失败时抛出 500 错误
    """
    try:
        if type not in ["mr", "push", "file"]:
            raise APIException(
                error_code=InvalidRequest(),
                http_status_code=400,
                message="Invalid review type",
            )

        service = ReviewService()
        detail = await service.get_review_log_detail(type, log_id)

        if not detail:
            raise APIException(
                error_code=NotFound(),
                http_status_code=404,
                message="Review log not found",
            )

        # 时间戳直接返回，不格式化（由前端使用 dayjs 处理）

        # 解析 file_paths JSON（如果是文件审查）
        if type == "file" and "file_paths" in detail:
            try:
                import json

                detail["file_paths"] = json.loads(detail["file_paths"])
            except (json.JSONDecodeError, TypeError, KeyError):
                detail["file_paths"] = []

        # 清理 review_result 中的 JSON 结构化数据，只保留 Markdown 报告
        if detail.get("review_result"):
            detail["review_result"] = DingTalkMarkdownCleaner.extract_markdown_for_dingtalk(
                detail["review_result"]
            )

        return AppResponseModel.success(detail, "查询成功")

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ):
        raise
    except Exception as e:
        logger.error(f"Failed to get review log detail: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.put("/api/review/logs/{log_id}/status", summary="更新审查日志状态")
async def update_review_log_status(
    log_id: int,
    request_data: UpdateReviewLogStatusRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    更新审查日志的处理状态

    Args:
        log_id: 日志 ID
        request_data: 更新请求数据
        current_user: 当前登录用户（作为处理人）

    Returns:
        包含更新结果的响应对象

    Raises:
        HTTPException: 当审查类型无效时抛出 400 错误
        HTTPException: 当状态无效时抛出 400 错误
        HTTPException: 当更新失败或日志不存在时抛出 404 错误
        HTTPException: 当更新状态失败时抛出 500 错误
    """
    try:
        review_type = request_data.type
        status_value = request_data.status
        process_note = request_data.process_note

        # 验证审查类型
        if review_type not in ["mr", "push", "file"]:
            raise APIException(
                error_code=InvalidRequest(),
                http_status_code=400,
                message="Invalid review type",
            )

        # 验证状态
        if status_value not in ["pending", "processed"]:
            raise APIException(
                error_code=InvalidRequest(),
                http_status_code=400,
                message='Invalid status. Must be "pending" or "processed"',
            )

        # 更新状态
        success = await ReviewService().update_review_log_status(
            review_type=review_type,
            log_id=log_id,
            status=status_value,
            processed_by=current_user["username"],
            process_note=process_note,
        )

        if success:
            return AppResponseModel.success(
                {
                    "message": "Status updated successfully",
                    "log_id": log_id,
                    "status": status_value,
                    "processed_by": current_user["username"],
                },
                "更新成功",
            )
        else:
            raise APIException(error_code=NotFound(), http_status_code=404)

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ):
        raise
    except Exception as e:
        logger.error(f"Failed to update review log status: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/api/review/stats", summary="获取统计数据")
async def get_review_stats(
    type: str = Query(default="push", description="审查类型 (push/mr)"),
    authors: list[str] | None = Query(default=None, description="作者列表"),
    project_names: list[str] | None = Query(default=None, description="项目名称列表"),
    updated_at_gte: int | None = Query(default=None, description="更新时间起始"),
    updated_at_lte: int | None = Query(default=None, description="更新时间结束"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取统计数据用于图表

    Args:
        type: 审查类型
        authors: 作者筛选
        project_names: 项目筛选
        updated_at_gte: 更新时间起始
        updated_at_lte: 更新时间结束
        current_user: 当前登录用户

    Returns:
        包含统计数据的响应对象

    Raises:
        HTTPException: 当获取统计数据失败时抛出 500 错误
    """
    try:
        updated_at_gte = int(updated_at_gte) if updated_at_gte else None

        updated_at_lte = int(updated_at_lte) if updated_at_lte else None

        if type == "push":
            df, _ = await ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
            )
        else:
            df, _ = await ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
            )

        if df.empty:
            return AppResponseModel.success(
                {
                    "project_counts": [],
                    "project_scores": [],
                    "author_counts": [],
                    "author_scores": [],
                    "author_code_lines": [],
                },
                "查询成功",
            )

        # 项目提交次数
        project_counts = df["project_name"].value_counts().reset_index()
        project_counts.columns = ["name", "count"]

        # 项目平均分数
        project_scores = df.groupby("project_name")["score"].mean().reset_index()
        project_scores.columns = ["name", "average_score"]

        # 人员提交次数
        author_counts = df["author"].value_counts().reset_index()
        author_counts.columns = ["name", "count"]

        # 人员平均分数
        author_scores = df.groupby("author")["score"].mean().reset_index()
        author_scores.columns = ["name", "average_score"]

        # 人员代码行数
        author_code_lines = []
        if "additions" in df.columns and "deletions" in df.columns:
            df["total_lines"] = df["additions"] + df["deletions"]
            author_code_lines_df = df.groupby("author")["total_lines"].sum().reset_index()
            author_code_lines_df.columns = ["name", "code_lines"]
            author_code_lines = clean_dataframe_for_json(author_code_lines_df)

        return AppResponseModel.success(
            {
                "project_counts": clean_dataframe_for_json(project_counts),
                "project_scores": clean_dataframe_for_json(project_scores),
                "author_counts": clean_dataframe_for_json(author_counts),
                "author_scores": clean_dataframe_for_json(author_scores),
                "author_code_lines": author_code_lines,
            },
            "查询成功",
        )

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取统计数据")
    except Exception as e:
        logger.error(f"Failed to get review stats: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500, message="获取统计数据失败")


@router.get("/api/review/trends", summary="获取审查趋势")
async def get_review_trends(
    project_names: list[str] | None = Query(default=None, description="项目名称列表"),
    days: int = Query(default=DEFAULT_DAYS, ge=MIN_DAYS, le=MAX_DAYS, description="天数"),
    interval: str = Query(default="daily", description="时间间隔 (daily/weekly)"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取审查趋势分析数据

    Args:
        project_names: 项目名称列表
        days: 天数（最多 365 天）
        interval: 时间间隔 (daily/weekly)
        current_user: 当前登录用户

    Returns:
        包含趋势分析数据的响应对象

    Raises:
        HTTPException: 当时间间隔无效时抛出 400 错误
        HTTPException: 当获取趋势分析失败时抛出 500 错误
    """
    try:
        # 参数验证
        if interval not in ["daily", "weekly"]:
            raise APIException(
                error_code=InvalidRequest(),
                http_status_code=400,
                message="Invalid interval. Must be daily or weekly",
            )

        trend_service = TrendService()
        data = await trend_service.get_review_trends(project_names=project_names, days=days, interval=interval)

        return AppResponseModel.success(data, "查询成功")

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取审查趋势")
    except Exception as e:
        logger.error(f"Failed to get review trends: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500, message="获取审查趋势失败")


@router.get("/api/projects/{project_name}/quality-summary", summary="获取项目质量摘要")
async def get_project_quality_summary(
    project_name: str,
    days: int = Query(default=30, ge=1, description="天数"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取项目质量摘要

    Args:
        project_name: 项目名称
        days: 天数
        current_user: 当前登录用户

    Returns:
        包含质量摘要数据的响应对象

    Raises:
        HTTPException: 当获取项目质量摘要失败时抛出 500 错误
    """
    try:
        trend_service = TrendService()
        data = await trend_service.get_project_quality_summary(project_name=project_name, days=days)

        return AppResponseModel.success(data, "查询成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取项目质量摘要")
    except Exception as e:
        logger.error(f"Failed to get project quality summary: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR,
            http_status_code=500,
            message="获取项目质量摘要失败",
        )


@router.get("/api/authors/{author}/performance", summary="获取作者绩效")
async def get_author_performance(
    author: str,
    days: int = Query(default=30, ge=1, description="天数"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取作者绩效统计

    Args:
        author: 作者名称
        days: 天数
        current_user: 当前登录用户

    Returns:
        包含作者绩效数据的响应对象

    Raises:
        HTTPException: 当获取作者绩效失败时抛出 500 错误
    """
    try:
        trend_service = TrendService()
        data = await trend_service.get_author_performance(author=author, days=days)

        return AppResponseModel.success(data, "查询成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取作者绩效")
    except Exception as e:
        logger.error(f"Failed to get author performance: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500, message="获取作者绩效失败")


@router.get("/api/review/filter-options", summary="获取筛选选项")
async def get_filter_options(
    type: str = Query(default="push", description="审查类型 (push/mr/file)"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取所有可用的筛选选项（用户名和项目名）

    Args:
        type: 审查类型
        current_user: 当前登录用户

    Returns:
        包含筛选选项列表的响应对象

    Raises:
        HTTPException: 当获取筛选选项失败时抛出 500 错误
    """
    try:
        # 获取所有数据（不应用任何筛选条件）
        if type == "push":
            df, _ = await ReviewService().get_push_review_logs()
        elif type == "mr":
            df, _ = await ReviewService().get_mr_review_logs()
        else:  # file
            df, _ = await ReviewService().get_file_review_logs()

        # 提取唯一的用户名和项目名
        authors = []
        project_names = []

        if not df.empty:
            # 统一使用 author 字段（file_review_log 的 user_id 已别名为 author）
            authors = sorted(df["author"].dropna().unique().tolist())
            project_names = sorted(df["project_name"].dropna().unique().tolist())

        return AppResponseModel.success({"authors": authors, "project_names": project_names}, "查询成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取筛选选项")
    except Exception as e:
        logger.error(f"Failed to get filter options: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500, message="获取筛选选项失败")


@router.get("/api/review/statistics", summary="获取统计分析")
async def get_statistics(
    dimension: str = Query(default="overview", description="分析维度"),
    days: int = Query(default=DEFAULT_DAYS, ge=MIN_DAYS, le=MAX_DAYS, description="天数"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=MIN_PAGE_SIZE, le=MAX_LIMIT, description="限制数量"),
    interval: str = Query(default="daily", description="时间间隔 (daily/weekly)"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取多维度统计分析数据

    Args:
        dimension: 分析维度
        days: 天数（最多 365）
        limit: 限制数量（最多 100）
        interval: 时间间隔 (daily/weekly)
        current_user: 当前登录用户

    Returns:
        包含统计数据的响应对象

    Raises:
        HTTPException: 当时间间隔无效时抛出 400 错误
        HTTPException: 当分析维度无效时抛出 400 错误
        HTTPException: 当获取统计数据失败时抛出 500 错误
    """
    try:
        if interval not in ["daily", "weekly"]:
            raise APIException(
                error_code=InvalidRequest(),
                http_status_code=400,
                message="Invalid interval. Must be daily or weekly",
            )

        trend_service = TrendService()

        if dimension == "overview":
            data = await trend_service.get_statistics_overview(days=days)
        elif dimension == "score_distribution":
            data = await trend_service.get_score_distribution(days=days)
        elif dimension == "review_types":
            data = await trend_service.get_review_types_stats(days=days)
        elif dimension == "projects":
            data = await trend_service.get_project_rankings(days=days, limit=limit)
        elif dimension == "developers":
            data = await trend_service.get_developer_rankings(days=days, limit=limit)
        elif dimension == "branches":
            data = await trend_service.get_branch_stats(days=days, limit=limit)
        elif dimension == "time":
            data = await trend_service.get_time_analysis(days=days)
        elif dimension == "code_trends":
            data = await trend_service.get_code_trends(days=days, interval=interval)
        elif dimension == "issue_overview":
            data = await trend_service.get_issue_overview(days=days)
        elif dimension == "issue_trends":
            data = await trend_service.get_issue_trends(days=days)
        else:
            raise APIException(
                error_code=InvalidRequest(),
                http_status_code=400,
                message=f"Invalid dimension: {dimension}",
            )

        # 展开统计数据，避免 data.data 嵌套
        result = {"dimension": dimension, "days": days}
        if isinstance(data, dict):
            result.update(data)
        else:
            result["data"] = data

        return AppResponseModel.success(result, "查询成功")

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取统计分析")
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500, message="获取统计分析失败")


# ==================== 问题分类系统: 高级筛选 API ====================


@router.get("/api/reviews/filter", summary="高级筛选审查记录")
async def filter_review_logs(
    # 现有筛选条件
    type: str = Query(default="merge", description="审查类型"),
    status: str | None = Query(default=None, description="状态"),
    project_id: int | None = Query(default=None, description="项目ID"),
    author: str | None = Query(default=None, description="作者"),
    # 新增高级筛选条件
    start_date: str | None = Query(default=None, description="开始日期 (YYYY-MM-DD)"),
    end_date: str | None = Query(default=None, description="结束日期 (YYYY-MM-DD)"),
    issue_type: str | None = Query(default=None, description="问题类型"),
    severity: str | None = Query(default=None, description="严重程度"),
    has_critical: bool | None = Query(default=None, description="是否包含严重问题"),
    # 搜索条件
    search_keyword: str | None = Query(default=None, description="搜索关键词"),
    # 排序条件
    sort_by: str = Query(default="created_at", description="排序字段"),
    sort_order: str = Query(default="desc", description="排序方向"),
    # 分页
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="每页大小"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """高级筛选审查记录 - 问题分类系统 Task 3

    支持多维度筛选：日期范围、问题类型、严重程度、关键词搜索等

    Args:
        type: 审查类型
        status: 状态
        project_id: 项目ID
        author: 作者
        start_date: 开始日期
        end_date: 结束日期
        issue_type: 问题类型
        severity: 严重程度
        has_critical: 是否包含严重问题
        search_keyword: 搜索关键词
        sort_by: 排序字段
        sort_order: 排序方向
        page: 页码
        page_size: 每页大小
        current_user: 当前用户

    Returns:
        筛选结果 {data: [], total: 0, page: 1, page_size: 20}

    Raises:
        HTTPException: 当筛选参数无效时抛出 400 错误
    """
    try:
        service = ReviewService()

        # 计算时间戳
        updated_at_gte = None
        updated_at_lte = None

        if start_date:
            try:
                from datetime import datetime, timezone

                dt = datetime.strptime(start_date, "%Y-%m-%d")
                updated_at_gte = int(dt.replace(tzinfo=timezone.utc).timestamp())
            except ValueError:
                raise ValidationError("开始日期格式错误，请使用 YYYY-MM-DD 格式")

        if end_date:
            try:
                from datetime import datetime, timezone

                dt = datetime.strptime(end_date, "%Y-%m-%d")
                # 设置为当天结束时间 23:59:59
                dt = dt.replace(hour=23, minute=59, second=59)
                updated_at_lte = int(dt.replace(tzinfo=timezone.utc).timestamp())
            except ValueError:
                raise ValidationError("结束日期格式错误，请使用 YYYY-MM-DD 格式")

        # 获取审查记录
        offset = (page - 1) * page_size

        if type == "merge":
            df, total = await service.get_mr_review_logs(
                authors=[author] if author else None,
                project_names=None,  # 需要通过 project_id 获取项目名称
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset,
            )
        elif type == "push":
            df, total = await service.get_push_review_logs(
                authors=[author] if author else None,
                project_names=None,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset,
            )
        elif type == "file":
            df, total = await service.get_file_review_logs(
                project_id=project_id,
                user_id=author,
                status=status,
                limit=page_size,
                offset=offset,
            )
        else:
            raise ValidationError(f"不支持的审查类型: {type}")

        # 在内存中应用高级筛选
        if not df.empty:
            # 问题类型筛选
            if issue_type:
                # 这里需要关联问题数据，暂时跳过
                # 实际生产中应该在数据库层面通过 JOIN 实现
                pass

            # 严重程度筛选
            if severity or has_critical is not None:
                # 同样需要关联问题数据
                pass

            # 关键词搜索
            if search_keyword:
                # 搜索标题、作者、项目名称等字段
                searchable_fields = ["project_name", "author", "mr_title", "source_branch", "target_branch"]
                mask = (
                    df[searchable_fields]
                    .fillna("")
                    .astype(str)
                    .apply(lambda row: any(search_keyword.lower() in str(val).lower() for val in row), axis=1)
                )
                df = df[mask]
                total = len(df)  # 更新总数

            # 排序
            if sort_by in df.columns:
                ascending = sort_order == "asc"
                df = df.sort_values(by=sort_by, ascending=ascending)

        # 转换为列表格式
        data = df.to_dict("records") if not df.empty else []

        return AppResponseModel.success(
            {"data": data, "total": total, "page": page, "page_size": page_size}, "筛选成功"
        )

    except RecordNotFoundError:
        raise
    except Exception as e:
        logger.error(f"高级筛选失败: {e}")
        return handle_exception(e)


# ==================== 误报规则管理 API ====================


@router.post("/api/issues/{issue_id}/false-positive", summary="标记问题为误报")
async def mark_issue_as_false_positive(
    issue_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    标记问题为误报，并自动创建过滤规则

    Args:
        issue_id: 问题 ID
        current_user: 当前登录用户

    Returns:
        操作结果，包含创建的规则 ID

    Raises:
        RecordNotFoundError: 当问题不存在时抛出 404 错误
        HTTPException: 当操作失败时抛出 500 错误
    """
    try:
        from src.database.factory import DatabaseFactory
        from src.service.false_positive_service import FalsePositiveService

        db = DatabaseFactory.create_database()
        if not db.database.is_connected:
            await db.connect()

        fp_service = FalsePositiveService()

        df_issue, _ = await db.get_review_issues(limit=1000)

        if df_issue.empty:
            raise RecordNotFoundError("Issue", issue_id)

        issue = df_issue[df_issue["id"] == issue_id]

        if issue.empty:
            raise RecordNotFoundError("Issue", issue_id)

        issue_data = issue.iloc[0].to_dict()

        # 辅助函数：安全获取字段值，处理 NaN 和 None
        def safe_get(value, default=""):
            if value is None:
                return default
            if isinstance(value, float) and value != value:  # NaN 检查
                return default
            return str(value) if value else default

        # 2. 创建误报规则
        rule_id = await fp_service.create_rule_from_issue(
            issue_id=issue_id,
            user_id=current_user.get("user_id") or current_user.get("id", 0),
            project_id=int(issue_data.get("project_id") or 0),
            file_path=safe_get(issue_data.get("file_path")),
            suggestion=safe_get(issue_data.get("suggestion") or issue_data.get("description")),
        )

        logger.info(f"用户 {current_user.get('username')} 标记问题 {issue_id} 为误报，创建规则 {rule_id}")

        return AppResponseModel.success(
            {"rule_id": rule_id, "issue_id": issue_id},
            "已标记为误报并创建过滤规则",
        )

    except RecordNotFoundError:
        raise
    except Exception as e:
        logger.error(f"标记误报失败: {e}")
        return handle_exception(e)


@router.get("/api/false-positive/rules", summary="获取误报规则列表")
async def get_false_positive_rules(
    project_id: int | None = None,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取误报规则列表

    Args:
        project_id: 项目 ID（可选，用于筛选特定项目的规则）
        current_user: 当前登录用户

    Returns:
        误报规则列表

    Raises:
        HTTPException: 当获取规则失败时抛出 500 错误
    """
    try:
        from src.database.factory import DatabaseFactory

        db = DatabaseFactory.create_database()

        df_rules = await db.get_false_positive_rules(project_id=project_id)

        rules = df_rules.to_dict("records") if not df_rules.empty else []

        return AppResponseModel.success(rules, "获取成功")

    except Exception as e:
        logger.error(f"获取误报规则失败: {e}")
        return handle_exception(e)
