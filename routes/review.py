"""
审查日志相关路由
"""
from datetime import datetime, timezone
from typing import Optional, List

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.middleware.permission import get_accessible_projects_filter
from src.service.review_service import ReviewService
from src.service.trend_service import TrendService
from src.utils.log import logger
from src.utils.pandas_helper import clean_dataframe_for_json
from src.utils.exceptions import (
    DatabaseError, RecordNotFoundError, ValidationError,
    AuthenticationError, GitPlatformError, ReviewError, ConfigurationError
)
from src.utils.error_handler import handle_exception
from routes.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, MIN_PAGE_SIZE, DEFAULT_DAYS, MAX_DAYS, MIN_DAYS, DEFAULT_LIMIT, MAX_LIMIT

router = APIRouter()


# ==================== 请求/响应模型 ====================

class ReviewLogsResponse(BaseModel):
    """审查日志响应模型"""
    data: List[dict] = Field(default=[], description="审查日志列表")
    total: int = Field(..., description="总记录数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页大小")
    total_pages: int = Field(..., description="总页数")
    average_score: float = Field(..., description="平均分数")


class ReviewLogDetailResponse(BaseModel):
    """审查日志详情响应模型"""
    log: dict = Field(..., description="审查日志详情")


class UpdateReviewLogStatusRequest(BaseModel):
    """更新审查日志状态请求模型"""
    type: str = Field(..., description="审查类型 (mr/push/file)")
    status: str = Field(..., description="状态 (pending/processed)")
    process_note: str = Field(default="", description="处理备注")


class UpdateReviewLogStatusResponse(BaseModel):
    """更新审查日志状态响应模型"""
    message: str = Field(..., description="响应消息")
    log_id: int = Field(..., description="日志 ID")
    status: str = Field(..., description="状态")
    processed_by: str = Field(..., description="处理人")


class ReviewStatsResponse(BaseModel):
    """审查统计响应模型"""
    project_counts: List[dict] = Field(default=[], description="项目提交次数")
    project_scores: List[dict] = Field(default=[], description="项目平均分数")
    author_counts: List[dict] = Field(default=[], description="人员提交次数")
    author_scores: List[dict] = Field(default=[], description="人员平均分数")
    author_code_lines: List[dict] = Field(default=[], description="人员代码行数")


class TrendAnalysisResponse(BaseModel):
    """趋势分析响应模型"""
    data: dict = Field(..., description="趋势数据")


class QualitySummaryResponse(BaseModel):
    """质量摘要响应模型"""
    data: dict = Field(..., description="质量摘要数据")


class AuthorPerformanceResponse(BaseModel):
    """作者绩效响应模型"""
    data: dict = Field(..., description="作者绩效数据")


class FilterOptionsResponse(BaseModel):
    """筛选选项响应模型"""
    authors: List[str] = Field(default=[], description="作者列表")
    project_names: List[str] = Field(default=[], description="项目名称列表")


class StatisticsResponse(BaseModel):
    """统计分析响应模型"""
    dimension: str = Field(..., description="分析维度")
    days: int = Field(..., description="天数")
    data: dict = Field(..., description="统计数据")


# ==================== API 路由 ====================

@router.get("/api/review/logs", response_model=ReviewLogsResponse, summary="获取审查日志")
async def get_review_logs(
    type: str = Query(default="push", description="审查类型 (push/mr/file)"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="每页大小"),
    authors: Optional[List[str]] = Query(default=None, description="作者列表"),
    project_names: Optional[List[str]] = Query(default=None, description="项目名称列表"),
    user_ids: Optional[List[str]] = Query(default=None, description="用户 ID 列表（仅文件审查）"),
    status: Optional[str] = Query(default=None, description="状态 (pending/processed)"),
    updated_at_gte: Optional[int] = Query(default=None, description="更新时间起始（时间戳）"),
    updated_at_lte: Optional[int] = Query(default=None, description="更新时间结束（时间戳）"),
    current_user: dict = Depends(get_current_user_async)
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
        if type not in ['push', 'mr', 'file']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid review type"
            )

        # 验证状态参数
        if status and status not in ['pending', 'processed']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid status parameter"
            )

        # 获取用户可访问的项目列表（数据权限隔离）
        accessible_project_ids = await get_accessible_projects_filter(current_user)

        # 如果用户不是管理员且没有可访问的项目，返回空结果
        if accessible_project_ids is not None and len(accessible_project_ids) == 0:
            return ReviewLogsResponse(
                data=[],
                total=0,
                page=page,
                page_size=page_size,
                total_pages=0,
                average_score=0.0
            )

        offset = (page - 1) * page_size

        # 根据类型获取数据
        if type == 'push':
            df, total = ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset
            )
        elif type == 'mr':
            df, total = ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset
            )
        else:  # file
            df, total = ReviewService().get_file_review_logs(
                user_id=user_ids[0] if user_ids else None,
                status=status,
                limit=page_size,
                offset=offset
            )

        # 转换数据格式
        if df.empty:
            return {
                'data': [],
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': 0,
                'average_score': 0
            }

        # 格式化时间戳（使用 UTC 时间）
        timestamp_column = 'created_at' if type == 'file' else 'updated_at'
        if timestamp_column in df.columns:
            df[timestamp_column] = df[timestamp_column].apply(
                lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(ts, (int, float)) and ts > 0 else ts
            )

        # 数据权限过滤：如果用户不是管理员，过滤无权访问的项目
        if accessible_project_ids is not None and 'project_id' in df.columns:
            # 根据可访问的项目 ID 过滤数据
            df = df[df['project_id'].isin(accessible_project_ids)].copy()
            # 更新总数（过滤后）
            total = len(df)

        # 格式化代码变更
        if 'additions' in df.columns and 'deletions' in df.columns:
            df['delta'] = df.apply(
                lambda row: f"+{int(row['additions'])}  -{int(row['deletions'])}"
                if not pd.isna(row['additions']) and not pd.isna(row['deletions'])
                else "",
                axis=1
            )

        # 清洗数据
        records = clean_dataframe_for_json(df)

        # 计算统计信息
        average_score = df['score'].mean() if 'score' in df.columns and not df.empty else 0

        # 计算总页数
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        return {
            'data': records,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': total_pages,
            'average_score': float(average_score) if not pd.isna(average_score) else 0
        }

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取审查日志")
    except Exception as e:
        logger.error(f"Failed to get review logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取审查日志失败"
        )


@router.get("/api/review/logs/{log_id}", response_model=ReviewLogDetailResponse, summary="获取审查日志详情")
async def get_review_log_detail(
    log_id: int,
    type: str = Query(default="mr", description="审查类型 (mr/push/file)"),
    current_user: str = Depends(get_current_user_async)
) -> ReviewLogDetailResponse:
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
        if type not in ['mr', 'push', 'file']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid review type"
            )

        service = ReviewService()
        detail = service.get_review_log_detail(type, log_id)

        if not detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Review log not found"
            )

        # 格式化时间戳
        if 'updated_at' in detail and detail['updated_at']:
            detail['updated_at'] = datetime.fromtimestamp(
                detail['updated_at'], tz=timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")

        if 'created_at' in detail and detail['created_at']:
            detail['created_at'] = datetime.fromtimestamp(
                detail['created_at'], tz=timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")

        # 解析 file_paths JSON（如果是文件审查）
        if type == 'file' and 'file_paths' in detail:
            try:
                import json
                detail['file_paths'] = json.loads(detail['file_paths'])
            except:
                detail['file_paths'] = []

        return {"log": detail}

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取审查日志详情")
    except Exception as e:
        logger.error(f"Failed to get review log detail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取审查日志详情失败"
        )


@router.put("/api/review/logs/{log_id}/status", response_model=UpdateReviewLogStatusResponse, summary="更新审查日志状态")
async def update_review_log_status(
    log_id: int,
    request_data: UpdateReviewLogStatusRequest,
    current_user: str = Depends(get_current_user_async)
) -> UpdateReviewLogStatusResponse:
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
        if review_type not in ['mr', 'push', 'file']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid review type"
            )

        # 验证状态
        if status_value not in ['pending', 'processed']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Invalid status. Must be "pending" or "processed"'
            )

        # 更新状态
        success = ReviewService().update_review_log_status(
            review_type=review_type,
            log_id=log_id,
            status=status_value,
            processed_by=current_user,
            process_note=process_note
        )

        if success:
            return {
                "message": "Status updated successfully",
                "log_id": log_id,
                "status": status_value,
                "processed_by": current_user
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Failed to update status or log not found"
            )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "更新审查日志状态")
    except Exception as e:
        logger.error(f"Failed to update review log status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新审查日志状态失败"
        )


@router.get("/api/review/stats", response_model=ReviewStatsResponse, summary="获取统计数据")
async def get_review_stats(
    type: str = Query(default="push", description="审查类型 (push/mr)"),
    authors: Optional[List[str]] = Query(default=None, description="作者列表"),
    project_names: Optional[List[str]] = Query(default=None, description="项目名称列表"),
    updated_at_gte: Optional[int] = Query(default=None, description="更新时间起始"),
    updated_at_lte: Optional[int] = Query(default=None, description="更新时间结束"),
    current_user: str = Depends(get_current_user_async)
) -> ReviewStatsResponse:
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
        if updated_at_gte:
            updated_at_gte = int(updated_at_gte)
        else:
            updated_at_gte = None

        if updated_at_lte:
            updated_at_lte = int(updated_at_lte)
        else:
            updated_at_lte = None

        if type == 'push':
            df, _ = ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte
            )
        else:
            df, _ = ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte
            )

        if df.empty:
            return {
                'project_counts': [],
                'project_scores': [],
                'author_counts': [],
                'author_scores': [],
                'author_code_lines': []
            }

        # 项目提交次数
        project_counts = df['project_name'].value_counts().reset_index()
        project_counts.columns = ['name', 'count']

        # 项目平均分数
        project_scores = df.groupby('project_name')['score'].mean().reset_index()
        project_scores.columns = ['name', 'average_score']

        # 人员提交次数
        author_counts = df['author'].value_counts().reset_index()
        author_counts.columns = ['name', 'count']

        # 人员平均分数
        author_scores = df.groupby('author')['score'].mean().reset_index()
        author_scores.columns = ['name', 'average_score']

        # 人员代码行数
        author_code_lines = []
        if 'additions' in df.columns and 'deletions' in df.columns:
            df['total_lines'] = df['additions'] + df['deletions']
            author_code_lines_df = df.groupby('author')['total_lines'].sum().reset_index()
            author_code_lines_df.columns = ['name', 'code_lines']
            author_code_lines = clean_dataframe_for_json(author_code_lines_df)

        return {
            'project_counts': clean_dataframe_for_json(project_counts),
            'project_scores': clean_dataframe_for_json(project_scores),
            'author_counts': clean_dataframe_for_json(author_counts),
            'author_scores': clean_dataframe_for_json(author_scores),
            'author_code_lines': author_code_lines
        }

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取统计数据")
    except Exception as e:
        logger.error(f"Failed to get review stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取统计数据失败"
        )


@router.get("/api/review/trends", response_model=TrendAnalysisResponse, summary="获取审查趋势")
async def get_review_trends(
    project_names: Optional[List[str]] = Query(default=None, description="项目名称列表"),
    days: int = Query(default=DEFAULT_DAYS, ge=MIN_DAYS, le=MAX_DAYS, description="天数"),
    interval: str = Query(default="daily", description="时间间隔 (daily/weekly)"),
    current_user: str = Depends(get_current_user_async)
) -> TrendAnalysisResponse:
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
        if interval not in ['daily', 'weekly']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid interval. Must be daily or weekly"
            )

        trend_service = TrendService()
        data = trend_service.get_review_trends(
            project_names=project_names,
            days=days,
            interval=interval
        )

        return {"data": data}

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取审查趋势")
    except Exception as e:
        logger.error(f"Failed to get review trends: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取审查趋势失败"
        )


@router.get("/api/projects/{project_name}/quality-summary", response_model=QualitySummaryResponse, summary="获取项目质量摘要")
async def get_project_quality_summary(
    project_name: str,
    days: int = Query(default=30, ge=1, description="天数"),
    current_user: str = Depends(get_current_user_async)
) -> QualitySummaryResponse:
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
        data = trend_service.get_project_quality_summary(
            project_name=project_name,
            days=days
        )

        return {"data": data}

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取项目质量摘要")
    except Exception as e:
        logger.error(f"Failed to get project quality summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目质量摘要失败"
        )


@router.get("/api/authors/{author}/performance", response_model=AuthorPerformanceResponse, summary="获取作者绩效")
async def get_author_performance(
    author: str,
    days: int = Query(default=30, ge=1, description="天数"),
    current_user: str = Depends(get_current_user_async)
) -> AuthorPerformanceResponse:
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
        data = trend_service.get_author_performance(
            author=author,
            days=days
        )

        return {"data": data}

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取作者绩效")
    except Exception as e:
        logger.error(f"Failed to get author performance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取作者绩效失败"
        )


@router.get("/api/review/filter-options", response_model=FilterOptionsResponse, summary="获取筛选选项")
async def get_filter_options(
    type: str = Query(default="push", description="审查类型 (push/mr/file)"),
    current_user: str = Depends(get_current_user_async)
) -> FilterOptionsResponse:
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
        if type == 'push':
            df, _ = ReviewService().get_push_review_logs()
        elif type == 'mr':
            df, _ = ReviewService().get_mr_review_logs()
        else:  # file
            df, _ = ReviewService().get_file_review_logs()

        # 提取唯一的用户名和项目名
        authors = []
        project_names = []

        if not df.empty:
            # 文件审查使用 user_id，其他使用 author
            if type == 'file':
                authors = sorted(df['user_id'].dropna().unique().tolist())
            else:
                authors = sorted(df['author'].dropna().unique().tolist())
            project_names = sorted(df['project_name'].dropna().unique().tolist())

        return {
            'authors': authors,
            'project_names': project_names
        }

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取筛选选项")
    except Exception as e:
        logger.error(f"Failed to get filter options: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取筛选选项失败"
        )


@router.get("/api/review/statistics", response_model=StatisticsResponse, summary="获取统计分析")
async def get_statistics(
    dimension: str = Query(default="overview", description="分析维度"),
    days: int = Query(default=DEFAULT_DAYS, ge=MIN_DAYS, le=MAX_DAYS, description="天数"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=MIN_PAGE_SIZE, le=MAX_LIMIT, description="限制数量"),
    interval: str = Query(default="daily", description="时间间隔 (daily/weekly)"),
    current_user: str = Depends(get_current_user_async)
) -> StatisticsResponse:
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
        if interval not in ['daily', 'weekly']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid interval. Must be daily or weekly"
            )

        trend_service = TrendService()

        if dimension == 'overview':
            data = trend_service.get_statistics_overview(days=days)
        elif dimension == 'score_distribution':
            data = trend_service.get_score_distribution(days=days)
        elif dimension == 'review_types':
            data = trend_service.get_review_types_stats(days=days)
        elif dimension == 'projects':
            data = trend_service.get_project_rankings(days=days, limit=limit)
        elif dimension == 'developers':
            data = trend_service.get_developer_rankings(days=days, limit=limit)
        elif dimension == 'branches':
            data = trend_service.get_branch_stats(days=days, limit=limit)
        elif dimension == 'time':
            data = trend_service.get_time_analysis(days=days)
        elif dimension == 'code_trends':
            data = trend_service.get_code_trends(days=days, interval=interval)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'Invalid dimension: {dimension}'
            )

        return {
            'dimension': dimension,
            'days': days,
            'data': data
        }

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取统计分析")
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取统计分析失败"
        )
