"""
用户管理相关路由
User management routes
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from dependencies import create_access_token, get_current_user_async
from src.service.user_service import get_user_service
from src.utils.log import logger
from src.utils.exceptions import DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError

router = APIRouter()

# ==================== 请求/响应模型 ====================

class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=1, max_length=100, description="用户名")
    password: str = Field(..., min_length=1, max_length=100, description="密码")


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    username: str
    role: str
    user_id: int


class ChangePasswordRequest(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., min_length=1, description="旧密码")
    new_password: str = Field(..., min_length=6, max_length=100, description="新密码（至少6位）")


class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    full_name: Optional[str]
    email: Optional[str]
    avatar_url: Optional[str]
    role: str
    is_active: bool
    created_at: int
    last_login_at: Optional[int]


class UserListResponse(BaseModel):
    """用户列表响应"""
    data: List[UserResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    """通用消息响应"""
    success: bool
    message: str


# ==================== 认证相关接口 ====================

@router.post("/api/auth/login", response_model=LoginResponse, summary="用户登录")
async def login(credentials: LoginRequest):
    """
    用户登录（支持数据库用户和配置文件用户）

    优先验证数据库用户，如果不存在则回退到配置文件用户（兼容旧版本）
    """
    try:
        user_service = get_user_service()

        # 尝试数据库用户验证
        user = user_service.authenticate_user(
            credentials.username,
            credentials.password
        )

        if user:
            # 数据库用户登录成功
            access_token = create_access_token(
                username=user['username'],
                role=user['role'],
                user_id=user['id']
            )
            logger.info(f"Database user logged in: {user['username']}")

            return LoginResponse(
                access_token=access_token,
                username=user['username'],
                role=user['role'],
                user_id=user['id']
            )

        # 回退到配置文件用户（兼容旧版本）
        import os
        config_username = os.environ.get("DASHBOARD_USER", "admin")
        config_password = os.environ.get("DASHBOARD_PASSWORD", "admin")

        if credentials.username == config_username and credentials.password == config_password:
            # 配置文件用户登录成功（默认为 admin）
            access_token = create_access_token(
                username=config_username,
                role="admin",
                user_id=0  # 配置文件用户的 ID 为 0
            )
            logger.info(f"Config user logged in: {config_username}")

            return LoginResponse(
                access_token=access_token,
                username=config_username,
                role="admin",
                user_id=0
            )

        # 登录失败
        logger.warning(f"Login failed for user: {credentials.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="登录失败"
        )


@router.get("/api/auth/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_current_user(
    current_user: dict = Depends(get_current_user_async)
):
    """获取当前登录用户的信息"""
    try:
        user_service = get_user_service()
        user_id = current_user.get("user_id")

        # 配置文件用户（user_id=0）
        if user_id == 0:
            return UserResponse(
                id=0,
                username=current_user.get("username"),
                full_name="Administrator",
                email=None,
                avatar_url=None,
                role="admin",
                is_active=True,
                created_at=0,
                last_login_at=None
            )

        # 数据库用户
        user = user_service.db.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        return UserResponse(**user)

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取用户信息失败"
        )


# ==================== 用户管理接口（管理员） ====================

@router.get("/api/users", response_model=UserListResponse, summary="获取用户列表")
async def get_users(
    page: int = 1,
    page_size: int = 20,
    include_inactive: bool = False,
    current_user: dict = Depends(get_current_user_async)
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
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="需要管理员权限"
            )

        user_service = get_user_service()
        offset = (page - 1) * page_size

        df, total = user_service.db.get_all_users(
            limit=page_size,
            offset=offset,
            include_inactive=include_inactive
        )

        users = [UserResponse(**row) for _, row in df.iterrows()]

        return UserListResponse(
            data=users,
            total=total,
            page=page,
            page_size=page_size
        )

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error getting users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取用户列表失败"
        )


@router.put("/api/users/{user_id}/disable", response_model=MessageResponse, summary="禁用用户")
async def disable_user(
    user_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """
    禁用用户（仅管理员）

    被禁用的用户无法登录系统
    """
    try:
        if current_user.get("role") != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="需要管理员权限"
            )

        # 不允许禁用自己
        if user_id == current_user.get("user_id"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能禁用自己"
            )

        user_service = get_user_service()
        success, message = user_service.toggle_user_active(user_id, False)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

        return MessageResponse(success=True, message=message)

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error disabling user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="禁用用户失败"
        )


@router.put("/api/users/{user_id}/enable", response_model=MessageResponse, summary="启用用户")
async def enable_user(
    user_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """
    启用用户（仅管理员）
    """
    try:
        if current_user.get("role") != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="需要管理员权限"
            )

        user_service = get_user_service()
        success, message = user_service.toggle_user_active(user_id, True)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

        return MessageResponse(success=True, message=message)

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error enabling user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启用用户失败"
        )


@router.put("/api/users/{user_id}/reset-password", response_model=MessageResponse, summary="重置用户密码")
async def reset_user_password(
    user_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """
    重置用户密码为默认密码 123456（仅管理员）
    """
    try:
        if current_user.get("role") != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="需要管理员权限"
            )

        user_service = get_user_service()
        success, message = user_service.reset_password(user_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

        return MessageResponse(success=True, message=message)

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error resetting password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="重置密码失败"
        )


# ==================== 用户个人接口 ====================

@router.put("/api/users/me/password", response_model=MessageResponse, summary="修改自己的密码")
async def change_my_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user_async)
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
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="配置文件用户无法修改密码"
            )

        user_service = get_user_service()
        success, message = user_service.change_password(
            user_id,
            request.old_password,
            request.new_password
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

        return MessageResponse(success=True, message=message)

    except HTTPException:
        raise
    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error changing password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="修改密码失败"
        )


@router.get("/api/users/me/projects", summary="获取我的项目列表")
async def get_my_projects(
    current_user: dict = Depends(get_current_user_async)
):
    """
    获取当前用户可访问的项目列表

    管理员可以访问所有项目，普通用户只能访问关联的项目
    """
    try:
        user_service = get_user_service()
        user_id = current_user.get("user_id")
        role = current_user.get("role", "user")

        projects = user_service.get_accessible_projects(user_id, role)

        return {
            "data": projects,
            "total": len(projects)
        }

    except (DatabaseError, RecordNotFoundError, AuthenticationError, ValidationError) as e:
        logger.error(f"操作失败: {e.message}")
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Error getting user projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目列表失败"
        )
