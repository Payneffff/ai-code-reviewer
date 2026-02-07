"""
权限检查中间件
Permission middleware for data isolation
"""
from functools import wraps
from typing import List, Optional

from fastapi import HTTPException, status, Depends

from dependencies import get_current_user_async
from src.service.user_service import get_user_service
from src.utils.log import logger


def require_project_access(func):
    """
    装饰器：验证用户是否有权限访问指定项目

    使用方法：
    ```python
    @router.get("/api/review/logs")
    async def get_review_logs(
        project_id: Optional[int] = None,
        current_user: dict = Depends(get_current_user_async)
    ):
        # 如果指定了 project_id，会自动检查权限
        ...
    ```

    管理员可以访问所有项目，普通用户只能访问关联的项目
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # 尝试从 kwargs 中获取 project_id
        project_id = kwargs.get('project_id')

        # 如果有 project_id 参数，检查权限
        if project_id is not None:
            current_user = kwargs.get('current_user')

            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="未登录"
                )

            user_service = get_user_service()
            user_id = current_user.get('user_id', 0)
            role = current_user.get('role', 'user')

            # 检查项目访问权限
            has_access = user_service.check_project_access(
                user_id=user_id,
                project_id=project_id,
                role=role
            )

            if not has_access:
                logger.warning(
                    f"User {user_id} ({role}) denied access to project {project_id}"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="无权访问该项目"
                )

        # 调用原函数
        return await func(*args, **kwargs)

    return wrapper


def filter_projects_by_permission(func):
    """
    装饰器：过滤用户可访问的项目

    用于获取项目列表的 API，自动过滤用户无权访问的项目
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        current_user = kwargs.get('current_user')

        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="未登录"
            )

        # 如果是管理员，直接调用原函数
        if current_user.get('role') == 'admin':
            return await func(*args, **kwargs)

        # 普通用户，需要过滤项目
        user_service = get_user_service()
        user_id = current_user.get('user_id', 0)

        # 获取用户可访问的项目 ID 列表
        accessible_project_ids = user_service.get_accessible_project_ids(
            user_id=user_id,
            role=current_user.get('role', 'user')
        )

        # 将可访问的项目 ID 列表添加到 kwargs
        kwargs['_accessible_project_ids'] = accessible_project_ids

        return await func(*args, **kwargs)

    return wrapper


async def get_accessible_projects_filter(current_user: dict) -> Optional[List[int]]:
    """
    获取当前用户可访问的项目 ID 列表

    Args:
        current_user: 当前用户信息

    Returns:
        项目 ID 列表，管理员返回 None（表示可访问所有项目）
    """
    if current_user.get('role') == 'admin':
        return None  # 管理员可访问所有项目

    user_service = get_user_service()
    user_id = current_user.get('user_id', 0)

    return user_service.get_accessible_project_ids(
        user_id=user_id,
        role=current_user.get('role', 'user')
    )
