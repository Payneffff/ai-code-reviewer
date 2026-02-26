"""
智能审查策略管理 API
智能策略系统 - 审查策略 CRUD
"""

import json
from typing import Any

from api_exception import APIException
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.database.factory import DatabaseFactory
from src.utils.api_response import AppResponseModel
from src.utils.error_codes import NotFound, UnknownError
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    AuthenticationError,
    ConfigurationError,
    DatabaseError,
    ValidationError,
)
from src.utils.log import logger

router = APIRouter(tags=["策略管理"])


# ==================== 请求模型 ====================


class TriggerConditions(BaseModel):
    """触发条件模型"""

    mr_types: list[str] | None = Field(None, description="MR 类型列表")
    branch_patterns: list[str] | None = Field(None, description="分支模式列表")
    max_files: int | None = Field(None, ge=0, description="最大文件数")
    max_lines: int | None = Field(None, ge=0, description="最大行数")


class CreateStrategyRequest(BaseModel):
    """创建策略请求"""

    name: str = Field(..., min_length=1, max_length=255, description="策略名称")
    description: str | None = Field(None, description="策略描述")
    trigger_conditions: TriggerConditions = Field(..., description="触发条件")
    review_depth: str = Field(
        "standard",
        description="审查深度 (quick/standard/thorough)",
    )
    focus_areas: list[str] = Field(default_factory=list, description="重点关注领域")
    strictness: int = Field(default=5, ge=1, le=10, description="严格程度（1-10）")
    project_id: int | None = Field(None, description="项目ID（null表示全局策略）")
    developer_level: str | None = Field(
        None, description="开发者级别 (junior/mid/senior)"
    )
    enabled: bool = Field(default=True, description="是否启用")


class UpdateStrategyRequest(BaseModel):
    """更新策略请求"""

    name: str | None = Field(None, min_length=1, max_length=255, description="策略名称")
    description: str | None = Field(None, description="策略描述")
    trigger_conditions: TriggerConditions | None = Field(None, description="触发条件")
    review_depth: str | None = Field(None, description="审查深度")
    focus_areas: list[str] | None = Field(None, description="重点关注领域")
    strictness: int | None = Field(None, ge=1, le=10, description="严格程度")
    developer_level: str | None = Field(None, description="开发者级别")
    enabled: bool | None = Field(None, description="是否启用")


# ==================== 响应模型 ====================


class StrategyResponse(BaseModel):
    """策略响应模型"""

    id: int
    name: str
    description: str | None
    trigger_conditions: str  # JSON 字符串
    review_depth: str
    focus_areas: str  # JSON 字符串
    strictness: int
    project_id: int | None
    developer_level: str | None
    enabled: bool
    created_at: int
    updated_at: int | None


# ==================== 辅助函数 ====================


def _convert_trigger_conditions_to_json(conditions: TriggerConditions) -> str:
    """将触发条件模型转换为 JSON 字符串"""
    return json.dumps(
        {
            "mr_types": conditions.mr_types,
            "branch_patterns": conditions.branch_patterns,
            "max_files": conditions.max_files,
            "max_lines": conditions.max_lines,
        }
    )


def _convert_strategy_to_response(strategy: dict) -> dict:
    """将数据库策略转换为响应格式"""
    return {
        "id": strategy["id"],
        "name": strategy["name"],
        "description": strategy.get("description"),
        "trigger_conditions": strategy["trigger_conditions"],  # JSON 字符串
        "review_depth": strategy["review_depth"],
        "focus_areas": strategy["focus_areas"],  # JSON 字符串
        "strictness": strategy["strictness"],
        "project_id": strategy.get("project_id"),
        "developer_level": strategy.get("developer_level"),
        "enabled": bool(strategy.get("enabled", 1)),
        "created_at": strategy["created_at"],
        "updated_at": strategy.get("updated_at"),
    }


# ==================== API 路由 ====================


@router.post("/", summary="创建审查策略")
async def create_strategy(
    req: CreateStrategyRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    创建智能审查策略

    Args:
        req: 策略创建请求
        current_user: 当前用户

    Returns:
        创建的策略信息
    """
    try:
        db = DatabaseFactory.create_database()

        # 构建策略数据
        strategy_data = {
            "name": req.name,
            "description": req.description,
            "trigger_conditions": _convert_trigger_conditions_to_json(
                req.trigger_conditions
            ),
            "review_depth": req.review_depth,
            "focus_areas": json.dumps(req.focus_areas),
            "strictness": req.strictness,
            "project_id": req.project_id,
            "developer_level": req.developer_level,
            "enabled": 1 if req.enabled else 0,
        }

        # 保存策略
        strategy_id = await db.save_review_strategy(strategy_data)

        # 获取创建的策略
        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        if not strategies:
            raise APIException(
                error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500
            )

        strategy = strategies[0]

        logger.info(
            f"用户 {current_user['username']} 创建策略: {req.name} (ID: {strategy_id})"
        )

        return AppResponseModel.success(
            _convert_strategy_to_response(strategy), "策略创建成功"
        )

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "创建策略")
    except Exception as e:
        logger.error(f"创建策略失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/", summary="获取策略列表")
async def get_strategies(
    project_id: int | None = Query(None, description="项目ID过滤"),
    enabled: bool | None = Query(None, description="是否启用过滤"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取智能审查策略列表

    支持按项目ID、启用状态过滤
    支持分页查询

    Args:
        project_id: 项目ID
        enabled: 是否启用
        page: 页码
        page_size: 每页数量
    """
    try:
        db = DatabaseFactory.create_database()

        # 获取所有匹配的策略（不分页）
        all_strategies = await db.get_review_strategies(
            project_id=project_id,
            enabled=1 if enabled is True else (0 if enabled is False else None),
        )

        # 转换为响应格式
        strategies_response = [_convert_strategy_to_response(s) for s in all_strategies]

        # 手动分页
        total = len(strategies_response)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_strategies = strategies_response[start:end]

        logger.info(
            f"用户 {current_user['username']} 查询策略列表: 返回 {len(paginated_strategies)}/{total} 条"
        )

        return AppResponseModel.paginated(
            paginated_strategies, total, page, page_size, "查询成功"
        )

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取策略列表")
    except Exception as e:
        logger.error(f"获取策略列表失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/{strategy_id}", summary="获取策略详情")
async def get_strategy(
    strategy_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取策略详情

    Args:
        strategy_id: 策略ID

    Returns:
        策略详情
    """
    try:
        db = DatabaseFactory.create_database()

        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        if not strategies:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        strategy = strategies[0]

        return AppResponseModel.success(
            _convert_strategy_to_response(strategy), "查询成功"
        )

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取策略详情")
    except Exception as e:
        logger.error(f"获取策略详情失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.put("/{strategy_id}", summary="更新策略")
async def update_strategy(
    strategy_id: int,
    req: UpdateStrategyRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    更新智能审查策略

    Args:
        strategy_id: 策略ID
        req: 更新请求

    Returns:
        更新后的策略信息
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查策略是否存在
        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        if not strategies:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        # 构建更新数据（只更新提供的字段）
        update_data = {}
        if req.name is not None:
            update_data["name"] = req.name
        if req.description is not None:
            update_data["description"] = req.description
        if req.trigger_conditions is not None:
            update_data["trigger_conditions"] = _convert_trigger_conditions_to_json(
                req.trigger_conditions
            )
        if req.review_depth is not None:
            update_data["review_depth"] = req.review_depth
        if req.focus_areas is not None:
            update_data["focus_areas"] = json.dumps(req.focus_areas)
        if req.strictness is not None:
            update_data["strictness"] = req.strictness
        if req.developer_level is not None:
            update_data["developer_level"] = req.developer_level
        if req.enabled is not None:
            update_data["enabled"] = 1 if req.enabled else 0

        if update_data:
            update_data["id"] = strategy_id
            await db.update_review_strategy(strategy_id, update_data)

        # 获取更新后的策略
        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        strategy = strategies[0]

        logger.info(f"用户 {current_user['username']} 更新策略: {strategy_id}")

        return AppResponseModel.success(
            _convert_strategy_to_response(strategy), "策略更新成功"
        )

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "更新策略")
    except Exception as e:
        logger.error(f"更新策略失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.delete("/{strategy_id}", summary="删除策略")
async def delete_strategy(
    strategy_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    删除智能审查策略

    Args:
        strategy_id: 策略ID

    Returns:
        删除结果
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查策略是否存在
        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        if not strategies:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        # 删除策略
        await db.delete_review_strategy(strategy_id)

        logger.info(f"用户 {current_user['username']} 删除策略: {strategy_id}")

        return AppResponseModel.success(None, "策略删除成功")

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "删除策略")
    except Exception as e:
        logger.error(f"删除策略失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.post("/{strategy_id}/toggle", summary="切换策略启用状态")
async def toggle_strategy(
    strategy_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    切换策略的启用/禁用状态

    Args:
        strategy_id: 策略ID

    Returns:
        更新后的策略信息
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查策略是否存在
        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        if not strategies:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        strategy = strategies[0]
        new_enabled = 0 if strategy.get("enabled", 1) else 1

        # 更新启用状态
        await db.update_review_strategy(strategy_id, {"enabled": new_enabled})

        # 获取更新后的策略
        strategies = await db.get_review_strategies(strategy_id=strategy_id)
        strategy = strategies[0]

        logger.info(
            f"用户 {current_user['username']} 切换策略状态: {strategy_id} -> {'启用' if new_enabled else '禁用'}"
        )

        return AppResponseModel.success(
            _convert_strategy_to_response(strategy), "策略状态已更新"
        )

    except APIException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "切换策略状态")
    except Exception as e:
        logger.error(f"切换策略状态失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)
