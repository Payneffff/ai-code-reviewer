"""
问题管理 API
问题分类系统 - 智能问题分类与分级
"""

from typing import Any

from api_exception import APIException
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from dependencies import get_current_user_async
from routes.constants import UNLIMITED
from src.database.factory import DatabaseFactory
from src.utils.api_response import AppResponseModel
from src.utils.error_codes import NotFound, UnknownError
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

router = APIRouter(tags=["issues"])


def _safe_int(value, default=None):
    """安全地转换为整数，处理 NaN 和 None"""
    if value is None:
        return default
    if isinstance(value, float):
        if value != value:  # NaN 检查
            return default
        # 检查是否可以安全转换
        if not float("-inf") < value < float("inf"):
            return default
        return int(value)
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def _safe_str(value, default=""):
    """安全地转换为字符串，处理 NaN 和 None"""
    if value is None:
        return default
    if isinstance(value, float) and value != value:  # NaN 检查
        return default
    return str(value) if value is not None else default


def _safe_float(value, default=None):
    """安全地转换为浮点数，处理 NaN 和 None"""
    if value is None:
        return default
    if isinstance(value, float) and value != value:  # NaN 检查
        return default
    return float(value) if value is not None else default


async def _get_review_info(db, review_log_id: int) -> dict[str, Any]:
    """获取审查记录的关联信息"""
    try:
        # 先尝试从 push_review_log 查询
        query = "SELECT project_name, author, 'push' as review_type FROM push_review_log WHERE id = :log_id"
        result = await db.database.fetch_one(query, {"log_id": review_log_id})
        if result:
            return dict(result)

        # 再尝试从 mr_review_log 查询
        query = "SELECT project_name, author, 'mr' as review_type FROM mr_review_log WHERE id = :log_id"
        result = await db.database.fetch_one(query, {"log_id": review_log_id})
        if result:
            return dict(result)

        # 最后尝试从 file_review_log 查询
        query = "SELECT project_id, user_id as author, 'file' as review_type FROM file_review_log WHERE id = :log_id"
        result = await db.database.fetch_one(query, {"log_id": review_log_id})
        if result:
            # 获取项目名称
            project_id = result.get("project_id")
            if project_id:
                project = await db.get_project(project_id)
                return {
                    "project_name": project.name if project else None,
                    "author": result.get("author"),
                    "review_type": "file",
                }

        return {}
    except Exception as e:
        logger.warning(f"获取审查记录 {review_log_id} 信息失败: {e}")
        return {}


class IssueResponse(BaseModel):
    """问题响应模型"""

    id: int
    review_log_id: int
    issue_type: str
    severity: str
    rule_id: str | None = None
    title: str
    description: str | None = None
    file_path: str | None = None
    line_number: int | None = None
    suggestion: str | None = None
    confidence: float | None = None
    is_false_positive: bool
    created_at: int
    # 扩展字段
    project_name: str | None = None
    author: str | None = None
    review_type: str | None = None  # push/mr/file


class MarkFalsePositiveRequest(BaseModel):
    """标记误报请求"""

    is_false_positive: bool
    reason: str | None = None


class CreateFalsePositiveRuleRequest(BaseModel):
    """创建误报规则请求"""

    project_id: int | None
    rule_id: str
    file_pattern: str | None = None
    line_pattern: str | None = None


class IssueStatsResponse(BaseModel):
    """问题统计响应"""

    total: int
    by_type: dict
    by_severity: dict
    false_positive_rate: float


@router.get("/", summary="获取问题列表")
async def get_issues(
    review_log_id: int | None = None,
    issue_type: str | None = None,
    severity: str | None = None,
    is_false_positive: bool | None = None,
    project_name: str | None = None,
    author: str | None = None,
    created_at_gte: int | None = None,
    created_at_lte: int | None = None,
    page: int = 1,
    page_size: int = 20,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """
    获取审查问题列表

    支持按审查记录ID、问题类型、严重程度、误报状态、项目名、作者、时间范围过滤
    支持分页查询

    Args:
        review_log_id: 审查记录ID
        issue_type: 问题类型 (bug/security/performance/code_smell/best_practice)
        severity: 严重程度 (critical/high/medium/low/info)
        is_false_positive: 是否误报
        project_name: 项目名称
        author: 作者
        created_at_gte: 创建时间起始（时间戳）
        created_at_lte: 创建时间结束（时间戳）
        page: 页码
        page_size: 每页数量
    """
    try:
        db = DatabaseFactory.create_database()

        # 检查是否有客户端过滤条件（需要关联查询的字段）
        has_client_filters = project_name or author or created_at_gte or created_at_lte

        if has_client_filters:
            # 有客户端过滤条件：获取所有数据（不应用数据库分页）
            df, db_total = await db.get_review_issues(
                review_log_id=review_log_id,
                issue_type=issue_type,
                severity=severity,
                is_false_positive=is_false_positive,
                limit=10000,  # 获取更多数据用于客户端过滤
                offset=0,
            )
        else:
            # 没有客户端过滤条件：使用数据库分页
            offset = (page - 1) * page_size
            df, db_total = await db.get_review_issues(
                review_log_id=review_log_id,
                issue_type=issue_type,
                severity=severity,
                is_false_positive=is_false_positive,
                limit=page_size,
                offset=offset,
            )

        # 转换为响应模型
        issues = []
        for _, row in df.iterrows():
            issue_response = IssueResponse(
                id=_safe_int(row["id"]),
                review_log_id=_safe_int(row["review_log_id"]),
                issue_type=_safe_str(row["issue_type"]),
                severity=_safe_str(row["severity"]),
                rule_id=_safe_str(row.get("rule_id")) or None,
                title=_safe_str(row["title"]),
                description=_safe_str(row.get("description")) or None,
                file_path=_safe_str(row.get("file_path")) or None,
                line_number=_safe_int(row.get("line_number")),
                suggestion=_safe_str(row.get("suggestion")) or None,
                confidence=_safe_float(row.get("confidence")),
                is_false_positive=bool(row.get("is_false_positive", 0)),
                created_at=_safe_int(row["created_at"]),
                review_type=_safe_str(row.get("review_type")) or None,
            )

            # 关联查询审查记录信息（项目名称、作者）
            review_info = await _get_review_info(db, row["review_log_id"])
            issue_response.project_name = review_info.get("project_name")
            issue_response.author = review_info.get("author")
            # 如果数据库中没有 review_type，则使用关联查询的结果
            if not issue_response.review_type:
                issue_response.review_type = review_info.get("review_type")

            issues.append(issue_response)

        # 客户端过滤（由于数据库层不支持这些筛选）
        filtered_issues = issues
        if project_name:
            filtered_issues = [
                i for i in filtered_issues if i.project_name and project_name.lower() in i.project_name.lower()
            ]
        if author:
            filtered_issues = [i for i in filtered_issues if i.author and author.lower() in i.author.lower()]
        if created_at_gte:
            filtered_issues = [i for i in filtered_issues if i.created_at >= created_at_gte]
        if created_at_lte:
            filtered_issues = [i for i in filtered_issues if i.created_at <= created_at_lte]

        # 计算正确的总数
        total = len(filtered_issues)

        # 应用分页到过滤后的结果
        if has_client_filters:
            # 有客户端过滤：在内存中分页
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            paginated_issues = filtered_issues[start_idx:end_idx]
        else:
            # 没有客户端过滤：使用数据库分页结果
            paginated_issues = filtered_issues
            total = db_total  # 使用数据库返回的总数

        logger.info(f"用户 {current_user} 查询问题列表: 返回 {len(paginated_issues)}/{total} 条")

        # 统一分页格式
        return AppResponseModel.paginated(paginated_issues, total, page, page_size, "查询成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取问题列表")
    except Exception as e:
        logger.error(f"获取问题列表失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/{issue_id}", summary="获取问题详情")
async def get_issue(issue_id: int, current_user: dict[str, Any] = Depends(get_current_user_async)):
    """获取单个问题详情"""
    try:
        db = DatabaseFactory.create_database()
        df, total = await db.get_review_issues(limit=1, offset=0)

        # 过滤指定ID
        df_filtered = df[df["id"] == issue_id]

        if len(df_filtered) == 0:
            raise APIException(error_code=NotFound(), http_status_code=404)

        row = df_filtered.iloc[0]

        response = IssueResponse(
            id=_safe_int(row["id"]),
            review_log_id=_safe_int(row["review_log_id"]),
            issue_type=_safe_str(row["issue_type"]),
            severity=_safe_str(row["severity"]),
            rule_id=_safe_str(row.get("rule_id")) or None,
            title=_safe_str(row["title"]),
            description=_safe_str(row.get("description")) or None,
            file_path=_safe_str(row.get("file_path")) or None,
            line_number=_safe_int(row.get("line_number")),
            suggestion=_safe_str(row.get("suggestion")) or None,
            confidence=_safe_float(row.get("confidence")),
            is_false_positive=bool(row.get("is_false_positive", 0)),
            created_at=_safe_int(row["created_at"]),
        )

        return AppResponseModel.success(response, "获取成功")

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
        raise handle_exception(e, "获取问题详情")
    except Exception as e:
        logger.error(f"获取问题详情失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.put("/{issue_id}/false-positive", summary="标记误报")
async def mark_false_positive(
    issue_id: int, request: MarkFalsePositiveRequest, current_user: dict[str, Any] = Depends(get_current_user_async)
) -> dict:
    """
    标记问题为误报

    需要登录
    """
    try:
        db = DatabaseFactory.create_database()

        await db.mark_false_positive(issue_id, request.is_false_positive)

        logger.info(f"用户 {current_user} 标记问题 {issue_id} 为误报={request.is_false_positive}")

        return AppResponseModel.success(
            {"is_false_positive": request.is_false_positive},
            "已标记为误报" if request.is_false_positive else "已取消误报标记",
        )

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "标记误报")
    except Exception as e:
        logger.error(f"标记误报失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/stats/summary", summary="获取问题统计")
async def get_issue_stats(current_user: dict[str, Any] = Depends(get_current_user_async)):
    """
    获取问题统计摘要

    返回各类问题数量、严重程度分布、误报率等
    """
    try:
        db = DatabaseFactory.create_database()

        # 获取所有问题
        df, total = await db.get_review_issues(limit=UNLIMITED, offset=0)

        if total == 0:
            return AppResponseModel.success(
                {"total": 0, "by_type": {}, "by_severity": {}, "false_positive_rate": 0.0}, "查询成功"
            )

        # 按类型统计
        by_type = df["issue_type"].value_counts().to_dict()

        # 按严重程度统计
        by_severity = df["severity"].value_counts().to_dict()

        # 误报率
        false_positive_count = df[df["is_false_positive"] == 1].shape[0]
        false_positive_rate = false_positive_count / total if total > 0 else 0.0

        logger.info(f"用户 {current_user} 查询问题统计: 总数={total}, 误报率={false_positive_rate:.2%}")

        return AppResponseModel.success(
            {
                "total": int(total),
                "by_type": by_type,
                "by_severity": by_severity,
                "false_positive_rate": round(false_positive_rate * 100, 2),
            },
            "查询成功",
        )

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取统计信息")
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.post("/rules/false-positive", summary="创建误报规则")
async def create_false_positive_rule(
    request: CreateFalsePositiveRuleRequest, current_user: dict[str, Any] = Depends(get_current_user_async)
) -> dict:
    """
    创建误报规则

    规则生效后,匹配的问题将自动标记为误报

    Args:
        request: 误报规则请求

    Returns:
        创建的规则信息
    """
    try:
        from src.database import FalsePositiveRuleEntity

        db = DatabaseFactory.create_database()

        rule = FalsePositiveRuleEntity(
            project_id=request.project_id,
            rule_id=request.rule_id,
            file_pattern=request.file_pattern,
            line_pattern=request.line_pattern,
            created_by=0,  # 配置文件用户 ID 为 0
        )

        rule_id = await db.insert_false_positive_rule(rule)

        logger.info(f"用户 {current_user} 创建误报规则 {rule_id}: {request.rule_id}")

        return AppResponseModel.success({"rule_id": rule_id}, "误报规则创建成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "创建误报规则")
    except Exception as e:
        logger.error(f"创建误报规则失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)


@router.get("/rules/false-positive", summary="获取误报规则列表")
async def get_false_positive_rules(
    project_id: int | None = None,
    rule_id: str | None = None,
    current_user: dict[str, Any] = Depends(get_current_user_async),
) -> dict:
    """获取误报规则列表"""
    try:
        db = DatabaseFactory.create_database()

        df = await db.get_false_positive_rules(project_id=project_id, rule_id=rule_id)

        rules = []
        for _, row in df.iterrows():
            rules.append(
                {
                    "id": int(row["id"]),
                    "project_id": row.get("project_id"),
                    "rule_id": str(row["rule_id"]),
                    "file_pattern": row.get("file_pattern"),
                    "line_pattern": row.get("line_pattern"),
                    "created_by": row.get("created_by"),
                    "created_at": int(row["created_at"]),
                }
            )

        logger.info(f"用户 {current_user} 查询误报规则: 返回 {len(rules)} 条")

        return AppResponseModel.success({"data": rules, "total": len(rules)}, "查询成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取误报规则")
    except Exception as e:
        logger.error(f"获取误报规则失败: {e}")
        raise APIException(error_code=UnknownError.UNKNOWN_ERROR, http_status_code=500)
