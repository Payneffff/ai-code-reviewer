"""
用户管理相关路由
User management routes
"""

from typing import Any

from api_exception import APIException
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dependencies import create_access_token, get_current_user_async
from src.service.user_service import get_user_service
from src.utils.api_response import AppResponseModel
from src.utils.error_codes import (
    InvalidCredentials,
    InvalidRequest,
    PermissionDenied,
    UnknownError,
    UserNotFound,
)
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    AuthenticationError,
    ConfigurationError,
    DatabaseError,
    GitPlatformError,
    ReviewError,
    ValidationError,
)
from src.utils.log import logger

router = APIRouter()

# ==================== 请求模型 ====================


class LoginRequest(BaseModel):
    """登录请求"""

    username: str = Field(..., min_length=1, max_length=100, description="用户名")
    password: str = Field(..., min_length=1, max_length=100, description="密码")


class ChangePasswordRequest(BaseModel):
    """修改密码请求"""

    old_password: str = Field(..., min_length=1, description="旧密码")
    new_password: str = Field(
        ..., min_length=6, max_length=100, description="新密码（至少6位）"
    )


# ==================== 认证相关接口 ====================


@router.post("/api/auth/login", summary="用户登录")
async def login(credentials: LoginRequest):
    """
    用户登录（支持数据库用户和配置文件用户）

    优先验证数据库用户，如果不存在则回退到配置文件用户（兼容旧版本）
    """
    try:
        user_service = get_user_service()

        user = await user_service.authenticate_user(
            credentials.username, credentials.password
        )

        if user:
            access_token = create_access_token(
                username=user["username"], role=user["role"], user_id=user["id"]
            )
            logger.info(f"Database user logged in: {user['username']}")

            need_change_password = user.get("password_changed_at") is None

            return AppResponseModel.success(
                {
                    "access_token": access_token,
                    "username": user["username"],
                    "role": user["role"],
                    "user_id": user["id"],
                    "need_change_password": need_change_password,
                },
                "登录成功",
            )

        import os

        config_username = os.environ.get("DASHBOARD_USER", "admin")
        config_password = os.environ.get("DASHBOARD_PASSWORD", "1234QWer!")

        if (
            credentials.username == config_username
            and credentials.password == config_password
        ):
            access_token = create_access_token(
                username=config_username,
                role="admin",
                user_id=0,
            )
            logger.info(f"Config user logged in: {config_username}")

            return AppResponseModel.success(
                {
                    "access_token": access_token,
                    "username": config_username,
                    "role": "admin",
                    "user_id": 0,
                    "need_change_password": False,
                },
                "登录成功",
            )

        logger.warning(f"Login failed for user: {credentials.username}")
        raise APIException(
            error_code=InvalidCredentials.INVALID_CREDENTIALS,
            http_status_code=401,
            message="用户名或密码错误",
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
    ) as e:
        raise handle_exception(e, "用户登录") from e
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


@router.get("/api/auth/me", summary="获取当前用户信息")
async def get_current_user(
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取当前登录用户的信息"""
    try:
        user_service = get_user_service()
        user_id = current_user.get("user_id")

        # 配置文件用户（user_id=0）
        if user_id == 0:
            return AppResponseModel.success(
                {
                    "id": 0,
                    "username": current_user.get("username"),
                    "full_name": "Administrator",
                    "email": None,
                    "avatar_url": None,
                    "role": "admin",
                    "is_active": True,
                    "created_at": 0,
                    "last_login_at": None,
                },
                "获取成功",
            )

        # 数据库用户
        user = await user_service.db.get_user_by_id(user_id)
        if not user:
            raise APIException(
                error_code=UserNotFound.USER_NOT_FOUND, http_status_code=404
            )

        return AppResponseModel.success(user, "获取成功")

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
        logger.error(f"Error getting current user: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


@router.get("/api/auth/verify", summary="验证Token有效性")
async def verify_token(
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    验证当前Token是否有效

    返回用户基本信息和Token状态
    """
    try:
        return AppResponseModel.success(
            {
                "valid": True,
                "username": current_user.get("username"),
                "role": current_user.get("role"),
                "user_id": current_user.get("user_id"),
            },
            "Token有效",
        )

    except Exception as e:
        logger.error(f"Error verifying token: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


# ==================== 用户管理接口（管理员） ====================


@router.get("/api/users", summary="获取用户列表")
async def get_users(
    page: int = 1,
    page_size: int = 20,
    include_inactive: bool = False,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取用户列表（仅管理员）

    - **page**: 页码（从 1 开始）
    - **page_size**: 每页数量
    - **include_inactive**: 是否包含禁用的用户
    """
    try:
        # 权限检查
        if current_user.get("role") != "admin":
            raise APIException(
                error_code=PermissionDenied.PERMISSION_DENIED, http_status_code=403
            )

        user_service = get_user_service()
        offset = (page - 1) * page_size

        df, total = await user_service.db.get_all_users(
            limit=page_size, offset=offset, include_inactive=include_inactive
        )

        users = [dict(row) for _, row in df.iterrows()]

        return AppResponseModel.paginated(users, total, page, page_size, "查询成功")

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
        logger.error(f"Error getting users: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


@router.put("/api/users/{user_id}/disable", summary="禁用用户")
async def disable_user(
    user_id: int, current_user: dict[str, Any] = Depends(get_current_user_async)
):
    """
    禁用用户（仅管理员）

    被禁用的用户无法登录系统
    """
    try:
        if current_user.get("role") != "admin":
            raise APIException(
                error_code=PermissionDenied.PERMISSION_DENIED, http_status_code=403
            )

        # 不允许禁用自己
        if user_id == current_user.get("user_id"):
            raise APIException(
                error_code=InvalidRequest.INVALID_REQUEST, http_status_code=400
            )

        user_service = get_user_service()
        success, message = await user_service.toggle_user_active(user_id, False)

        if not success:
            raise APIException(
                error_code=InvalidRequest.INVALID_REQUEST, http_status_code=400
            )

        return AppResponseModel.success(None, message)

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
        logger.error(f"Error disabling user: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


@router.put("/api/users/{user_id}/enable", summary="启用用户")
async def enable_user(
    user_id: int, current_user: dict[str, Any] = Depends(get_current_user_async)
):
    """
    启用用户（仅管理员）
    """
    try:
        if current_user.get("role") != "admin":
            raise APIException(
                error_code=PermissionDenied.PERMISSION_DENIED, http_status_code=403
            )

        user_service = get_user_service()
        success, message = await user_service.toggle_user_active(user_id, True)

        if not success:
            raise APIException(
                error_code=InvalidRequest.INVALID_REQUEST, http_status_code=400
            )

        return AppResponseModel.success(None, message)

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
        logger.error(f"Error enabling user: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


@router.put("/api/users/{user_id}/reset-password", summary="重置用户密码")
async def reset_user_password(
    user_id: int, current_user: dict[str, Any] = Depends(get_current_user_async)
):
    """
    重置用户密码为默认密码 123456（仅管理员）
    """
    try:
        if current_user.get("role") != "admin":
            raise APIException(
                error_code=PermissionDenied.PERMISSION_DENIED, http_status_code=403
            )

        user_service = get_user_service()
        success, message = await user_service.reset_password(user_id)

        if not success:
            raise APIException(
                error_code=InvalidRequest.INVALID_REQUEST, http_status_code=400
            )

        return AppResponseModel.success(None, message)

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
        logger.error(f"Error resetting password: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


# ==================== 用户个人接口 ====================


@router.put("/api/users/me/password", summary="修改自己的密码")
async def change_my_password(
    request: ChangePasswordRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    修改当前用户的密码

    - **old_password**: 旧密码
    - **new_password**: 新密码（至少 6 位）
    """
    try:
        user_id = current_user.get("user_id")

        # 配置文件用户无法修改密码
        if user_id == 0:
            raise APIException(
                error_code=InvalidRequest.INVALID_REQUEST, http_status_code=400
            )

        user_service = get_user_service()
        success, message = await user_service.change_password(
            user_id, request.old_password, request.new_password
        )

        if not success:
            raise APIException(
                error_code=InvalidRequest.INVALID_REQUEST, http_status_code=400
            )

        return AppResponseModel.success(None, message)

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
        logger.error(f"Error changing password: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e


@router.get("/api/users/me/projects", summary="获取我的项目列表")
async def get_my_projects(
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取当前用户可访问的项目列表

    管理员可以访问所有项目，普通用户只能访问关联的项目
    """
    try:
        user_service = get_user_service()
        user_id = current_user.get("user_id")
        role = current_user.get("role", "user")

        projects = await user_service.get_accessible_projects(user_id, role)

        return AppResponseModel.success(
            {"data": projects, "total": len(projects)}, "查询成功"
        )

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
        logger.error(f"Error getting user projects: {e}")
        raise APIException(
            error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
        ) from e
