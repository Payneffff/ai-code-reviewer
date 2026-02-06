"""
FastAPI 依赖注入模块
用于 JWT 认证和共享依赖
"""

import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from src.utils.log import logger

# JWT 配置
SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 小时

# 安全检查：如果未配置 JWT 密钥，生成警告
if not SECRET_KEY:
    logger.warning("⚠️  JWT_SECRET_KEY 未配置！使用临时密钥，生产环境请立即配置！")
    logger.warning(
        '⚠️  配置方法: python -c "import secrets; print(secrets.token_urlsafe(32))"'
    )
    logger.warning("⚠️  然后在 config/.env 中设置: JWT_SECRET_KEY=<生成的密钥>")
    import secrets

    SECRET_KEY = secrets.token_urlsafe(32)
    logger.warning(f"⚠️  当前临时密钥: {SECRET_KEY}")

# HTTP Bearer 安全方案
security = HTTPBearer()


def create_access_token(
    username: str, expires_delta: Optional[timedelta] = None
) -> str:
    """创建 JWT 访问令牌

    Args:
        username: 用户名
        expires_delta: 过期时间增量，默认 24 小时

    Returns:
        JWT 令牌字符串
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"sub": username, "exp": expire}
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """验证 JWT 令牌并返回用户名

    Args:
        credentials: HTTP Bearer 凭证

    Returns:
        用户名

    Raises:
        HTTPException: 令牌无效或过期
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")

        if username is None:
            raise credentials_exception

        return username

    except JWTError as e:
        logger.warning(f"JWT 验证失败: {e}")
        raise credentials_exception


def get_current_user(username: str = Depends(verify_token)) -> str:
    """获取当前登录用户

    Args:
        username: 从令牌中解析的用户名

    Returns:
        用户名
    """
    return username


# 依赖注入快捷方式
async def get_current_user_async(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    """获取当前登录用户（异步版本）

    Args:
        credentials: HTTP Bearer 凭证

    Returns:
        用户名
    """
    return verify_token(credentials)
