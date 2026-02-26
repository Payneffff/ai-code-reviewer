"""
FastAPI 依赖注入模块
用于 JWT 认证和共享依赖
"""

import os
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from src.utils.log import logger

# JWT 配置
SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 小时

# 安全检查：如果未配置 JWT 密钥，生成警告
if not SECRET_KEY:
    logger.warning("⚠️  JWT_SECRET_KEY 未配置！使用临时密钥，生产环境请立即配置！")
    logger.warning('⚠️  配置方法: python -c "import secrets; print(secrets.token_urlsafe(32))"')
    logger.warning("⚠️  然后在 config/.env 中设置: JWT_SECRET_KEY=<生成的密钥>")
    import secrets

    SECRET_KEY = secrets.token_urlsafe(32)

# HTTP Bearer 安全方案
security = HTTPBearer()


def create_access_token(
    username: str, role: str = "user", user_id: int = 0, expires_delta: timedelta | None = None
) -> str:
    """创建 JWT 访问令牌

    Args:
        username: 用户名
        role: 用户角色（admin/user）
        user_id: 用户 ID（0 表示配置文件用户）
        expires_delta: 过期时间增量，默认 24 小时

    Returns:
        JWT 令牌字符串
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"sub": username, "role": role, "user_id": user_id, "exp": expire}
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """验证 JWT 令牌并返回用户信息

    Args:
        credentials: HTTP Bearer 凭证

    Returns:
        包含用户信息的字典 {
            "username": str,
            "role": str,
            "user_id": int
        }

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
        role: str = payload.get("role", "user")
        user_id: int = payload.get("user_id", 0)

        if username is None:
            raise credentials_exception

        return {"username": username, "role": role, "user_id": user_id}

    except JWTError as e:
        logger.warning(f"JWT 验证失败: {e}")
        raise credentials_exception


def get_current_user_id(token: str) -> int | None:
    """从 token 中获取用户 ID（用于日志中间件）

    Args:
        token: JWT 令牌字符串

    Returns:
        用户 ID，如果解析失败则返回 None
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("user_id", 0)
        return user_id
    except JWTError:
        return None


def get_current_user(user_info: dict = Depends(verify_token)) -> str:
    """获取当前登录用户（仅返回用户名，兼容旧代码）

    Args:
        user_info: 从令牌中解析的用户信息

    Returns:
        用户名
    """
    return user_info["username"]


# 依赖注入快捷方式
async def get_current_user_async(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """获取当前登录用户（异步版本，返回完整信息）

    Args:
        credentials: HTTP Bearer 凭证

    Returns:
        包含用户信息的字典 {
            "username": str,
            "role": str,
            "user_id": int
        }
    """
    return verify_token(credentials)
