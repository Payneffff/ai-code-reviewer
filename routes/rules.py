"""
自定义审查规则管理 API
智能策略系统 - 自定义审查规则 CRUD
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

router = APIRouter(tags=["规则管理"])


# ==================== 请求模型 ====================


class CreateRuleRequest(BaseModel):
    """创建规则请求"""

    name: str = Field(..., min_length=1, max_length=255, description="规则名称")
    rule_type: str = Field(
        ...,
        description="规则类型 (security/quality/performance/logic/custom)",
    )
    keywords: list[str] = Field(default_factory=list, description="触发关键词列表")
    prompt_template: str = Field(..., min_length=1, description="提示词模板（支持 Jinja2）")
    file_patterns: list[str] = Field(default_factory=list, description="文件匹配模式列表")
    priority: int = Field(default=5, ge=0, le=10, description="优先级（0-10，数字越大优先级越高）")
    project_id: int | None = Field(None, description="项目ID（null表示全局规则）")
    enabled: bool = Field(default=True, description="是否启用")
    description: str | None = Field(None, description="规则描述")


class UpdateRuleRequest(BaseModel):
    """更新规则请求"""

    name: str | None = Field(None, min_length=1, max_length=255, description="规则名称")
    rule_type: str | None = Field(None, description="规则类型")
    keywords: list[str] | None = Field(None, description="触发关键词列表")
    prompt_template: str | None = Field(None, min_length=1, description="提示词模板")
    file_patterns: list[str] | None = Field(None, description="文件匹配模式列表")
    priority: int | None = Field(None, ge=0, le=10, description="优先级")
    enabled: bool | None = Field(None, description="是否启用")
    description: str | None = Field(None, description="规则描述")


# ==================== 响应模型 ====================


class RuleResponse(BaseModel):
    """规则响应模型"""

    id: int
    name: str
    rule_type: str
    keywords: str  # JSON 字符串
    prompt_template: str
    priority: int
    project_id: int | None
    enabled: bool
    description: str | None
    created_at: int
    updated_at: int | None
    file_patterns: list[str]  # 展开的文件模式列表


# ==================== 辅助函数 ====================


def _convert_rule_to_response(rule: dict, file_patterns: list[str]) -> dict:
    """将数据库规则转换为响应格式"""
    return {
        "id": rule["id"],
        "name": rule["name"],
        "rule_type": rule["rule_type"],
        "keywords": rule["keywords"],  # JSON 字符串
        "prompt_template": rule["prompt_template"],
        "priority": rule["priority"],
        "project_id": rule.get("project_id"),
        "enabled": bool(rule.get("enabled", 1)),
        "description": rule.get("description"),
        "created_at": rule["created_at"],
        "updated_at": rule.get("updated_at"),
        "file_patterns": file_patterns,
    }


# ==================== API 路由 ====================


@router.post("/", summary="创建自定义规则")
async def create_rule(
    req: CreateRuleRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    创建自定义审查规则

    Args:
        req: 规则创建请求
        current_user: 当前用户

    Returns:
        创建的规则信息
    """
    try:
        db = DatabaseFactory.create_database()

        # 构建规则数据
        rule_data = {
            "name": req.name,
            "rule_type": req.rule_type,
            "keywords": json.dumps(req.keywords),
            "prompt_template": req.prompt_template,
            "priority": req.priority,
            "project_id": req.project_id,
            "enabled": 1 if req.enabled else 0,
            "description": req.description,
        }

        # 保存规则
        rule_id = await db.save_review_rule(rule_data)

        # 保存文件模式关联
        for pattern in req.file_patterns:
            if pattern.strip():
                await db.save_rule_file_pattern(rule_id, pattern.strip())

        # 获取创建的规则
        rules = await db.get_review_rules(rule_id=rule_id)
        if not rules:
            raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)

        rule = rules[0]
        file_patterns = await db.get_rule_file_patterns(rule_id)

        logger.info(f"用户 {current_user['username']} 创建规则: {req.name} (ID: {rule_id})")

        return AppResponseModel.success(
            _convert_rule_to_response(rule, file_patterns), "规则创建成功"
        )

    except (DatabaseError, ValidationError, AuthenticationError, ConfigurationError) as e:
        raise handle_exception(e, "创建规则")
    except Exception as e:
        logger.error(f"创建规则失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/", summary="获取规则列表")
async def get_rules(
    project_id: int | None = Query(None, description="项目ID过滤"),
    rule_type: str | None = Query(None, description="规则类型过滤"),
    enabled: bool | None = Query(None, description="是否启用过滤"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取自定义审查规则列表

    支持按项目ID、规则类型、启用状态过滤
    支持分页查询

    Args:
        project_id: 项目ID
        rule_type: 规则类型
        enabled: 是否启用
        page: 页码
        page_size: 每页数量
    """
    try:
        db = DatabaseFactory.create_database()

        # 获取所有匹配的规则（不分页，因为数据库方法不支持分页）
        all_rules = await db.get_review_rules(
            project_id=project_id,
            enabled=1 if enabled is True else (0 if enabled is False else None),
        )

        # 按类型过滤
        if rule_type:
            all_rules = [r for r in all_rules if r["rule_type"] == rule_type]

        # 为每个规则附加文件模式
        rules_with_patterns = []
        for rule in all_rules:
            file_patterns = await db.get_rule_file_patterns(rule["id"])
            rules_with_patterns.append(_convert_rule_to_response(rule, file_patterns))

        # 手动分页
        total = len(rules_with_patterns)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_rules = rules_with_patterns[start:end]

        logger.info(f"用户 {current_user['username']} 查询规则列表: 返回 {len(paginated_rules)}/{total} 条")

        return AppResponseModel.paginated(paginated_rules, total, page, page_size, "查询成功")

    except (DatabaseError, ValidationError, AuthenticationError, ConfigurationError) as e:
        raise handle_exception(e, "获取规则列表")
    except Exception as e:
        logger.error(f"获取规则列表失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/{rule_id}", summary="获取规则详情")
async def get_rule(
    rule_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取规则详情

    Args:
        rule_id: 规则ID

    Returns:
        规则详情
    """
    try:
        db = DatabaseFactory.create_database()

        rules = await db.get_review_rules(rule_id=rule_id)
        if not rules:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        rule = rules[0]
        file_patterns = await db.get_rule_file_patterns(rule_id)

        return AppResponseModel.success(_convert_rule_to_response(rule, file_patterns), "查询成功")

    except APIException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError, ConfigurationError) as e:
        raise handle_exception(e, "获取规则详情")
    except Exception as e:
        logger.error(f"获取规则详情失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.put("/{rule_id}", summary="更新规则")
async def update_rule(
    rule_id: int,
    req: UpdateRuleRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    更新自定义审查规则

    Args:
        rule_id: 规则ID
        req: 更新请求

    Returns:
        更新后的规则信息
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查规则是否存在
        rules = await db.get_review_rules(rule_id=rule_id)
        if not rules:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        # 构建更新数据（只更新提供的字段）
        update_data = {}
        if req.name is not None:
            update_data["name"] = req.name
        if req.rule_type is not None:
            update_data["rule_type"] = req.rule_type
        if req.keywords is not None:
            update_data["keywords"] = json.dumps(req.keywords)
        if req.prompt_template is not None:
            update_data["prompt_template"] = req.prompt_template
        if req.priority is not None:
            update_data["priority"] = req.priority
        if req.enabled is not None:
            update_data["enabled"] = 1 if req.enabled else 0
        if req.description is not None:
            update_data["description"] = req.description

        if update_data:
            update_data["id"] = rule_id
            await db.update_review_rule(rule_id, update_data)

        # 更新文件模式
        if req.file_patterns is not None:
            # 先删除旧的文件模式
            await db.delete_rule_file_patterns(rule_id)
            # 添加新的文件模式
            for pattern in req.file_patterns:
                if pattern.strip():
                    await db.save_rule_file_pattern(rule_id, pattern.strip())

        # 获取更新后的规则
        rules = await db.get_review_rules(rule_id=rule_id)
        rule = rules[0]
        file_patterns = await db.get_rule_file_patterns(rule_id)

        logger.info(f"用户 {current_user['username']} 更新规则: {rule_id}")

        return AppResponseModel.success(_convert_rule_to_response(rule, file_patterns), "规则更新成功")

    except APIException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError, ConfigurationError) as e:
        raise handle_exception(e, "更新规则")
    except Exception as e:
        logger.error(f"更新规则失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.delete("/{rule_id}", summary="删除规则")
async def delete_rule(
    rule_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    删除自定义审查规则

    Args:
        rule_id: 规则ID

    Returns:
        删除结果
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查规则是否存在
        rules = await db.get_review_rules(rule_id=rule_id)
        if not rules:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        # 删除规则（关联的文件模式会级联删除）
        await db.delete_review_rule(rule_id)

        logger.info(f"用户 {current_user['username']} 删除规则: {rule_id}")

        return AppResponseModel.success(None, "规则删除成功")

    except APIException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError, ConfigurationError) as e:
        raise handle_exception(e, "删除规则")
    except Exception as e:
        logger.error(f"删除规则失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.post("/{rule_id}/toggle", summary="切换规则启用状态")
async def toggle_rule(
    rule_id: int,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    切换规则的启用/禁用状态

    Args:
        rule_id: 规则ID

    Returns:
        更新后的规则信息
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查规则是否存在
        rules = await db.get_review_rules(rule_id=rule_id)
        if not rules:
            raise APIException(error_code=NotFound.NOT_FOUND, http_status_code=404)

        rule = rules[0]
        new_enabled = 0 if rule.get("enabled", 1) else 1

        # 更新启用状态
        await db.update_review_rule(rule_id, {"enabled": new_enabled})

        # 获取更新后的规则
        rules = await db.get_review_rules(rule_id=rule_id)
        rule = rules[0]
        file_patterns = await db.get_rule_file_patterns(rule_id)

        logger.info(f"用户 {current_user['username']} 切换规则状态: {rule_id} -> {'启用' if new_enabled else '禁用'}")

        return AppResponseModel.success(
            _convert_rule_to_response(rule, file_patterns), "规则状态已更新"
        )

    except APIException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError, ConfigurationError) as e:
        raise handle_exception(e, "切换规则状态")
    except Exception as e:
        logger.error(f"切换规则状态失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)
