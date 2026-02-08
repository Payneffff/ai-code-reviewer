"""
统一 API 响应格式

提供所有 API 端点使用的通用响应模型，确保 API 响应格式的一致性。
"""
from typing import Optional, Any, List
from pydantic import BaseModel, Field


class ApiResponse(BaseModel):
    """统一 API 响应格式

    所有 API 端点应使用此响应格式或继承此类的自定义格式。

    Attributes:
        success: 请求是否成功
        data: 响应数据
        message: 响应消息
        error: 错误信息（仅在失败时）

    Examples:
        >>> # 成功响应
        ApiResponse(success=True, data={"id": 1}, message="操作成功")
        >>> # 失败响应
        ApiResponse(success=False, error="参数错误", message="操作失败")
    """
    success: bool = Field(..., description="请求是否成功")
    data: Optional[Any] = Field(None, description="响应数据")
    message: str = Field("", description="响应消息")
    error: Optional[str] = Field(None, description="错误信息")


class PaginatedResponse(BaseModel):
    """分页响应格式

    用于返回分页数据的 API 端点。

    Attributes:
        success: 请求是否成功
        data: 数据列表
        total: 总记录数
        page: 当前页码
        page_size: 每页大小
        message: 响应消息

    Examples:
        >>> PaginatedResponse(
        ...     success=True,
        ...     data=[{"id": 1}, {"id": 2}],
        ...     total=100,
        ...     page=1,
        ...     page_size=10
        ... )
    """
    success: bool = Field(..., description="请求是否成功")
    data: List[Any] = Field(default_factory=list, description="数据列表")
    total: int = Field(..., description="总记录数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页大小")
    message: str = Field("", description="响应消息")


def success_response(data: Any = None, message: str = "操作成功") -> dict:
    """创建成功响应

    Args:
        data: 响应数据
        message: 响应消息

    Returns:
        符合统一格式的成功响应字典

    Examples:
        >>> success_response({"id": 1}, "创建成功")
        {"success": True, "data": {"id": 1}, "message": "创建成功"}
    """
    return {
        "success": True,
        "data": data,
        "message": message,
        "error": None
    }


def error_response(error: str, message: str = "操作失败") -> dict:
    """创建错误响应

    Args:
        error: 错误信息
        message: 响应消息

    Returns:
        符合统一格式的错误响应字典

    Examples:
        >>> error_response("参数错误", "请求失败")
        {"success": False, "data": None, "message": "请求失败", "error": "参数错误"}
    """
    return {
        "success": False,
        "data": None,
        "message": message,
        "error": error
    }


def paginated_response(
    data: List[Any],
    total: int,
    page: int,
    page_size: int,
    message: str = "查询成功"
) -> dict:
    """创建分页响应

    Args:
        data: 数据列表
        total: 总记录数
        page: 当前页码
        page_size: 每页大小
        message: 响应消息

    Returns:
        符合统一格式的分页响应字典

    Examples:
        >>> paginated_response([{"id": 1}], 100, 1, 10)
        {
            "success": True,
            "data": [{"id": 1}],
            "total": 100,
            "page": 1,
            "page_size": 10,
            "message": "查询成功"
        }
    """
    return {
        "success": True,
        "data": data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "message": message
    }
