"""
统一响应模型封装

提供标准化的 API 响应格式，基于 APIException 库
"""
from typing import Any

from api_exception import ExceptionStatus


class AppResponseModel:
    """扩展的响应模型，兼容项目现有格式

    提供统一的响应格式：
    - 成功响应：{data, status: "success", message}
    - 分页响应：{data, status: "success", message, total, page, page_size}
    """

    @staticmethod
    def success(data: Any = None, message: str = "操作成功") -> dict:
        """创建成功响应

        Args:
            data: 响应数据
            message: 响应消息

        Returns:
            符合统一格式的成功响应字典

        Examples:
            >>> AppResponseModel.success({"id": 1}, "创建成功")
            {"data": {"id": 1}, "status": "success", "message": "创建成功"}
        """
        return {
            "data": data,
            "status": ExceptionStatus.SUCCESS.value,
            "message": message
        }

    @staticmethod
    def paginated(
        data: list[Any],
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
            >>> AppResponseModel.paginated([{"id": 1}], 100, 1, 10)
            {
                "data": [{"id": 1}],
                "status": "success",
                "message": "查询成功",
                "total": 100,
                "page": 1,
                "page_size": 10
            }
        """
        return {
            "data": data,
            "status": ExceptionStatus.SUCCESS.value,
            "message": message,
            "total": total,
            "page": page,
            "page_size": page_size
        }
