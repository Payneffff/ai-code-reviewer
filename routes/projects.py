"""
项目管理相关路由
"""
import os
import time
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.middleware.permission import get_accessible_projects_filter
from src.service.project_service import ProjectService
from src.service.review_service import ReviewService
from src.utils.log import logger
from src.utils.exceptions import (
    DatabaseError, RecordNotFoundError, ValidationError,
    AuthenticationError, GitPlatformError, ReviewError, ConfigurationError
)
from src.utils.error_handler import handle_exception
from routes.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, MIN_PAGE_SIZE

router = APIRouter()


# ==================== 请求/响应模型 ====================

class ProjectListResponse(BaseModel):
    """项目列表响应模型"""
    data: List[dict] = Field(default=[], description="项目列表")
    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页")
    page_size: int = Field(..., description="每页大小")


class UpdateProjectConfigRequest(BaseModel):
    """更新项目配置请求模型"""
    language: Optional[str] = Field(default=None, description="编程语言")
    architecture: Optional[str] = Field(default=None, description="架构类型")
    custom_system_prompt: Optional[str] = Field(default=None, description="自定义系统提示词")
    custom_user_prompt: Optional[str] = Field(default=None, description="自定义用户提示词")
    use_custom_prompt: Optional[bool] = Field(default=None, description="是否启用自定义提示词")


# ==================== API 路由 ====================

@router.get("/api/projects", response_model=ProjectListResponse, summary="获取项目列表")
async def get_projects(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="每页大小"),
    search: Optional[str] = Query(default=None, description="搜索关键词"),
    current_user: dict = Depends(get_current_user_async)
):
    """获取项目列表

    Args:
        page: 页码（从 1 开始）
        page_size: 每页大小（1-100）
        search: 搜索关键词
        current_user: 当前登录用户（dict，包含 username、role、user_id）

    Returns:
        项目列表和分页信息
    """
    try:
        # 获取用户可访问的项目 ID 列表（数据权限隔离）
        accessible_project_ids = await get_accessible_projects_filter(current_user)

        service = ProjectService()
        result = service.list_projects(
            page=page,
            page_size=page_size,
            search=search
        )

        # 权限过滤：如果不是管理员，过滤无权访问的项目
        if accessible_project_ids is not None:
            result['data'] = [
                p for p in result['data']
                if p['id'] in accessible_project_ids
            ]
            # 更新总数
            result['total'] = len(result['data'])

        # 批量获取项目统计信息（优化 N+1 查询）
        project_ids = [p['id'] for p in result['data']]
        stats_map = service.batch_get_project_statistics(project_ids)

        # 为每个项目添加统计信息
        for project in result['data']:
            stats = stats_map.get(project['id'], {})
            project['review_count'] = stats.get('review_count', 0)
            project['average_score'] = stats.get('average_score', 0)
            project['developer_count'] = stats.get('author_count', 0)

        return result

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取项目列表")
    except Exception as e:
        logger.error(f"Failed to get projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目列表失败"
        )


@router.get("/api/projects/{project_id}", summary="获取项目详情")
async def get_project_detail(
    project_id: int,
    current_user: dict = Depends(get_current_user_async)
) -> dict:
    """获取项目详情

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户（dict，包含 username、role、user_id）

    Returns:
        项目详情
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        # 权限检查：验证用户是否有权访问该项目
        user_service = __import__('src.service.user_service', fromlist=['get_user_service']).get_user_service()
        user_id = current_user.get('user_id', 0)
        role = current_user.get('role', 'user')

        has_access = user_service.check_project_access(
            user_id=user_id,
            project_id=project_id,
            role=role
        )

        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问该项目"
            )

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )

        # 添加统计信息
        stats = service.get_project_statistics(project_id)
        project['stats'] = stats

        return project

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取项目详情")
    except Exception as e:
        logger.error(f"Failed to get project detail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目详情失败"
        )


@router.get("/api/projects/{project_id}/stats", summary="获取项目统计信息")
async def get_project_statistics(
    project_id: int,
    current_user: str = Depends(get_current_user_async)
) -> dict:
    """获取项目统计信息

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户

    Returns:
        统计信息
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ProjectService()
        stats = service.get_project_statistics(project_id)

        if not stats:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在或无统计数据"
            )

        return stats

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取项目统计信息")
    except Exception as e:
        logger.error(f"Failed to get project statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目统计信息失败"
        )


@router.get("/api/projects/{project_id}/reviews", summary="获取项目审查日志")
async def get_project_reviews(
    project_id: int,
    type: str = Query(default="push", description="审查类型 (push/mr)"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="每页大小"),
    current_user: str = Depends(get_current_user_async)
) -> dict:
    """获取特定项目的审查日志

    Args:
        project_id: 项目 ID
        type: 审查类型 (push/mr)
        page: 页码
        page_size: 每页大小
        current_user: 当前登录用户

    Returns:
        审查日志列表
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        # 获取项目信息以获取项目名称
        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )

        # 计算偏移量
        offset = (page - 1) * page_size

        # 使用现有的 ReviewService 获取审查日志
        review_service = ReviewService()

        if type == 'mr':
            df, total = review_service.get_mr_review_logs(
                project_names=[project['name']],
                limit=page_size,
                offset=offset
            )
        else:
            df, total = review_service.get_push_review_logs(
                project_names=[project['name']],
                limit=page_size,
                offset=offset
            )

        # 清洗数据
        from src.utils.pandas_helper import clean_dataframe_for_json
        data = clean_dataframe_for_json(df) if not df.empty else []

        return {
            'data': data,
            'total': total,
            'page': page,
            'page_size': page_size
        }

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取项目审查日志")
    except Exception as e:
        logger.error(f"Failed to get project reviews: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目审查日志失败"
        )


@router.put("/api/projects/{project_id}/config", summary="更新项目配置")
async def update_project_config(
    project_id: int,
    request_data: UpdateProjectConfigRequest,
    current_user: str = Depends(get_current_user_async)
) -> dict:
    """更新项目配置（语言、架构等）

    Args:
        project_id: 项目 ID
        request_data: 更新请求数据
        current_user: 当前登录用户

    Returns:
        更新结果
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        # 获取现有项目信息
        service = ProjectService()
        project = service.db.get_project(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )

        # 更新可编辑的字段
        if request_data.language is not None:
            project.language = request_data.language

        if request_data.architecture is not None:
            project.architecture = request_data.architecture

        # 新增：更新自定义提示词字段
        if request_data.custom_system_prompt is not None:
            project.custom_system_prompt = request_data.custom_system_prompt

        if request_data.custom_user_prompt is not None:
            project.custom_user_prompt = request_data.custom_user_prompt

        if request_data.use_custom_prompt is not None:
            project.use_custom_prompt = request_data.use_custom_prompt

        project.updated_at = int(time.time())

        # 保存更新
        success = service.db.update_project(project)

        if success:
            logger.info(f"Project {project_id} config updated: language={project.language}, architecture={project.architecture}")
            return {
                'message': '项目配置更新成功',
                'project': project.to_dict()
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新失败"
            )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "更新项目配置")
    except Exception as e:
        logger.error(f"Failed to update project config: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新项目配置失败"
        )
