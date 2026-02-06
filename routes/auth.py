"""
认证相关路由
"""

import os
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from dependencies import create_access_token, get_current_user_async
from src.utils.log import logger

router = APIRouter()


# 请求模型
class LoginRequest(BaseModel):
    """登录请求模型"""

    username: str = Field(..., min_length=1, max_length=100, description="用户名")
    password: str = Field(..., min_length=1, max_length=100, description="密码")


class LoginResponse(BaseModel):
    """登录响应模型"""

    access_token: str = Field(..., description="访问令牌")
    username: str = Field(..., description="用户名")


class VerifyResponse(BaseModel):
    """Token 验证响应模型"""

    valid: bool = Field(..., description="是否有效")
    username: str = Field(..., description="用户名")


@router.post("/api/auth/login", response_model=LoginResponse, summary="用户登录")
async def login(credentials: LoginRequest) -> Dict[str, str]:
    """用户登录

    Args:
        credentials: 登录凭据（用户名和密码）

    Returns:
        包含访问令牌和用户名的字典

    Raises:
        HTTPException: 登录失败时抛出 401 错误
    """
    try:
        username = credentials.username
        password = credentials.password

        # 从环境变量获取配置的用户名和密码
        config_username = os.environ.get("DASHBOARD_USER", "admin")
        config_password = os.environ.get("DASHBOARD_PASSWORD", "admin")

        # 验证用户名和密码
        if username == config_username and password == config_password:
            # 创建访问令牌
            access_token = create_access_token(username=username)
            logger.info(f"用户 {username} 登录成功")
            return {"access_token": access_token, "username": username}
        else:
            logger.warning(f"用户 {username} 登录失败：用户名或密码错误")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登录失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="登录失败"
        )


@router.get("/api/auth/verify", response_model=VerifyResponse, summary="验证 Token")
async def verify_token(
    current_user: str = Depends(get_current_user_async),
) -> Dict[str, Any]:
    """验证 Token 有效性

    Args:
        current_user: 当前登录用户（从依赖注入获取）

    Returns:
        包含验证状态和用户名的字典
    """
    try:
        return {"valid": True, "username": current_user}
    except Exception as e:
        logger.error(f"Token 验证失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 无效"
        )
