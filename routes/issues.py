"""
问题管理 API
Phase 1 - 智能问题分类与分级系统
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

from src.database.factory import DatabaseFactory
from dependencies import get_current_user
from src.utils.log import logger
from src.utils.exceptions import (
    DatabaseError, RecordNotFoundError, ValidationError,
    AuthenticationError, GitPlatformError, ReviewError, ConfigurationError
)
from src.utils.error_handler import handle_exception
from routes.constants import UNLIMITED

router = APIRouter(tags=["issues"])


class IssueResponse(BaseModel):
    """问题响应模型"""
    id: int
    review_log_id: int
    issue_type: str
    severity: str
    rule_id: Optional[str]
    title: str
    description: Optional[str]
    file_path: Optional[str]
    line_number: Optional[int]
    suggestion: Optional[str]
    confidence: Optional[float]
    is_false_positive: bool
    created_at: int


class MarkFalsePositiveRequest(BaseModel):
    """标记误报请求"""
    is_false_positive: bool
    reason: Optional[str] = None


class CreateFalsePositiveRuleRequest(BaseModel):
    """创建误报规则请求"""
    project_id: Optional[int]
    rule_id: str
    file_pattern: Optional[str] = None
    line_pattern: Optional[str] = None


class IssueStatsResponse(BaseModel):
    """问题统计响应"""
    total: int
    by_type: dict
    by_severity: dict
    false_positive_rate: float


@router.get("/", response_model=List[IssueResponse])
async def get_issues(
    review_log_id: Optional[int] = None,
    issue_type: Optional[str] = None,
    severity: Optional[str] = None,
    is_false_positive: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: str = Depends(get_current_user)
):
    """
    获取审查问题列表

    支持按审查记录ID、问题类型、严重程度、误报状态过滤
    支持分页查询

    Args:
        review_log_id: 审查记录ID
        issue_type: 问题类型 (bug/security/performance/code_smell/best_practice)
        severity: 严重程度 (critical/high/medium/low/info)
        is_false_positive: 是否误报
        page: 页码
        page_size: 每页数量
    """
    try:
        db = DatabaseFactory.create_database()

        offset = (page - 1) * page_size
        df, total = db.get_review_issues(
            review_log_id=review_log_id,
            issue_type=issue_type,
            severity=severity,
            is_false_positive=is_false_positive,
            limit=page_size,
            offset=offset
        )

        # 转换为响应模型
        issues = []
        for _, row in df.iterrows():
            issues.append(IssueResponse(
                id=int(row["id"]),
                review_log_id=int(row["review_log_id"]),
                issue_type=str(row["issue_type"]),
                severity=str(row["severity"]),
                rule_id=row.get("rule_id"),
                title=str(row["title"]),
                description=row.get("description"),
                file_path=row.get("file_path"),
                line_number=None if row.get("line_number") is None else int(row["line_number"]),
                suggestion=row.get("suggestion"),
                confidence=float(row["confidence"]) if row.get("confidence") else None,
                is_false_positive=bool(row.get("is_false_positive", 0)),
                created_at=int(row["created_at"])
            ))

        logger.info(f"用户 {current_user} 查询问题列表: 返回 {len(issues)}/{total} 条")
        return issues

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取问题列表")
    except Exception as e:
        logger.error(f"获取问题列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取问题列表失败")


@router.get("/{issue_id}", response_model=IssueResponse, summary="获取问题详情")
async def get_issue(
    issue_id: int,
    current_user: str = Depends(get_current_user)
) -> IssueResponse:
    """获取单个问题详情"""
    try:
        db = DatabaseFactory.create_database()
        df, total = db.get_review_issues(limit=1, offset=0)

        # 过滤指定ID
        df_filtered = df[df["id"] == issue_id]

        if len(df_filtered) == 0:
            raise HTTPException(status_code=404, detail="问题不存在")

        row = df_filtered.iloc[0]

        return IssueResponse(
            id=int(row["id"]),
            review_log_id=int(row["review_log_id"]),
            issue_type=str(row["issue_type"]),
            severity=str(row["severity"]),
            rule_id=row.get("rule_id"),
            title=str(row["title"]),
            description=row.get("description"),
            file_path=row.get("file_path"),
            line_number=None if row.get("line_number") is None else int(row["line_number"]),
            suggestion=row.get("suggestion"),
            confidence=float(row["confidence"]) if row.get("confidence") else None,
            is_false_positive=bool(row.get("is_false_positive", 0)),
            created_at=int(row["created_at"])
        )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取问题详情")
    except Exception as e:
        logger.error(f"获取问题详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取问题详情失败")


@router.put("/{issue_id}/false-positive", summary="标记误报")
async def mark_false_positive(
    issue_id: int,
    request: MarkFalsePositiveRequest,
    current_user: str = Depends(get_current_user)
) -> dict:
    """
    标记问题为误报

    需要登录
    """
    try:
        db = DatabaseFactory.create_database()

        db.mark_false_positive(issue_id, request.is_false_positive)

        logger.info(f"用户 {current_user} 标记问题 {issue_id} 为误报={request.is_false_positive}")

        return {
            "success": True,
            "message": "已标记为误报" if request.is_false_positive else "已取消误报标记"
        }

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "标记误报")
    except Exception as e:
        logger.error(f"标记误报失败: {e}")
        raise HTTPException(status_code=500, detail="标记误报失败")


@router.get("/stats/summary", response_model=IssueStatsResponse)
async def get_issue_stats(
    current_user: str = Depends(get_current_user)
):
    """
    获取问题统计摘要

    返回各类问题数量、严重程度分布、误报率等
    """
    try:
        db = DatabaseFactory.create_database()

        # 获取所有问题
        df, total = db.get_review_issues(limit=UNLIMITED, offset=0)

        if total == 0:
            return IssueStatsResponse(
                total=0,
                by_type={},
                by_severity={},
                false_positive_rate=0.0
            )

        # 按类型统计
        by_type = df["issue_type"].value_counts().to_dict()

        # 按严重程度统计
        by_severity = df["severity"].value_counts().to_dict()

        # 误报率
        false_positive_count = df[df["is_false_positive"] == True].shape[0]
        false_positive_rate = false_positive_count / total if total > 0 else 0.0

        logger.info(f"用户 {current_user} 查询问题统计: 总数={total}, 误报率={false_positive_rate:.2%}")

        return IssueStatsResponse(
            total=int(total),
            by_type=by_type,
            by_severity=by_severity,
            false_positive_rate=round(false_positive_rate * 100, 2)
        )

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取统计信息")
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取统计信息失败")


@router.post("/rules/false-positive", summary="创建误报规则")
async def create_false_positive_rule(
    request: CreateFalsePositiveRuleRequest,
    current_user: str = Depends(get_current_user)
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
        from src.entity.issue_entity import FalsePositiveRuleEntity

        db = DatabaseFactory.create_database()

        rule = FalsePositiveRuleEntity(
            project_id=request.project_id,
            rule_id=request.rule_id,
            file_pattern=request.file_pattern,
            line_pattern=request.line_pattern,
            created_by=0  # 配置文件用户 ID 为 0
        )

        rule_id = db.insert_false_positive_rule(rule)

        logger.info(f"用户 {current_user} 创建误报规则 {rule_id}: {request.rule_id}")

        return {
            "success": True,
            "rule_id": rule_id,
            "message": "误报规则创建成功"
        }

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "创建误报规则")
    except Exception as e:
        logger.error(f"创建误报规则失败: {e}")
        raise HTTPException(status_code=500, detail="创建误报规则失败")


@router.get("/rules/false-positive", summary="获取误报规则列表")
async def get_false_positive_rules(
    project_id: Optional[int] = None,
    rule_id: Optional[str] = None,
    current_user: str = Depends(get_current_user)
) -> dict:
    """获取误报规则列表"""
    try:
        db = DatabaseFactory.create_database()

        df = db.get_false_positive_rules(
            project_id=project_id,
            rule_id=rule_id
        )

        rules = []
        for _, row in df.iterrows():
            rules.append({
                "id": int(row["id"]),
                "project_id": row.get("project_id"),
                "rule_id": str(row["rule_id"]),
                "file_pattern": row.get("file_pattern"),
                "line_pattern": row.get("line_pattern"),
                "created_by": row.get("created_by"),
                "created_at": int(row["created_at"])
            })

        logger.info(f"用户 {current_user} 查询误报规则: 返回 {len(rules)} 条")

        return {
            "data": rules,
            "total": len(rules)
        }

    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取误报规则")
    except Exception as e:
        logger.error(f"获取误报规则失败: {e}")
        raise HTTPException(status_code=500, detail="获取误报规则失败")
