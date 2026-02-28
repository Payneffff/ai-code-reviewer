"""
问题管理服务
Issue Management Service

提供审查问题的 CRUD 操作
"""

from typing import Any

import pandas as pd

from routes.constants import UNLIMITED
from src.database.factory import DatabaseFactory
from src.utils.log import logger


class IssueService:
    """问题管理服务"""

    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    async def get_issues(
        self,
        review_log_id: int | None = None,
        issue_type: str | None = None,
        severity: str | None = None,
        is_false_positive: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """获取问题列表"""
        return await self.db.get_review_issues(
            review_log_id=review_log_id,
            issue_type=issue_type,
            severity=severity,
            is_false_positive=is_false_positive,
            limit=limit,
            offset=offset,
        )

    async def get_issue_by_id(self, issue_id: int) -> dict | None:
        """根据ID获取问题"""
        df, _ = await self.db.get_review_issues(limit=UNLIMITED)
        if df.empty:
            return None
        issue = df[df["id"] == issue_id]
        if issue.empty:
            return None
        return issue.iloc[0].to_dict()

    async def get_issue_for_false_positive(self, issue_id: int) -> dict | None:
        """获取问题用于创建误报规则（带完整数据）"""
        return await self.get_issue_by_id(issue_id)

    async def mark_as_false_positive(
        self,
        issue_id: int,
        project_id: int | None,
        rule_id: str,
        file_pattern: str,
        line_pattern: str,
        created_by: int,
    ) -> bool:
        """标记问题为误报"""
        rule_data = {
            "project_id": project_id,
            "rule_id": rule_id,
            "file_pattern": file_pattern,
            "line_pattern": line_pattern,
            "created_by": created_by,
        }
        success = await self.db.insert_false_positive_rule(rule_data)
        if success:
            logger.debug(f"问题 {issue_id} 已标记为误报")
        return success

    async def batch_update_issues(
        self,
        issue_ids: list[int],
        update_data: dict,
    ) -> int:
        """批量更新问题"""
        # 这里需要数据库支持批量更新，暂时逐个更新
        updated_count = 0
        for issue_id in issue_ids:
            success = await self.db.update_review_issue(issue_id, update_data)
            if success:
                updated_count += 1
        logger.debug(f"批量更新问题完成: {updated_count}/{len(issue_ids)}")
        return updated_count

    async def batch_delete_issues(self, issue_ids: list[int]) -> int:
        """批量删除问题"""
        deleted_count = 0
        for issue_id in issue_ids:
            success = await self.db.delete_review_issue(issue_id)
            if success:
                deleted_count += 1
        logger.debug(f"批量删除问题完成: {deleted_count}/{len(issue_ids)}")
        return deleted_count

    async def get_review_info(self, review_log_id: int) -> dict[str, Any] | None:
        """
        获取审查记录的关联信息

        Args:
            review_log_id: 审查记录 ID

        Returns:
            审查记录信息或 None
        """
        try:
            # 先尝试从 push_review_log 查询
            query = "SELECT project_name, author, branch, 'push' as review_type FROM push_review_log WHERE id = :log_id"
            result = await self.db.database.fetch_one(query, {"log_id": review_log_id})
            if result:
                return dict(result)

            # 再尝试从 mr_review_log 查询
            query = "SELECT project_name, author, source_branch as branch, 'mr' as review_type FROM mr_review_log WHERE id = :log_id"
            result = await self.db.database.fetch_one(query, {"log_id": review_log_id})
            if result:
                return dict(result)

            # 最后尝试从 file_review_log 查询
            query = "SELECT project_id, user_id as author, branch, 'file' as review_type FROM file_review_log WHERE id = :log_id"
            result = await self.db.database.fetch_one(query, {"log_id": review_log_id})
            if result:
                # 获取项目名称
                project_id = result.get("project_id")
                if project_id:
                    project = await self.db.get_project(project_id)
                    return {
                        "project_name": project.name if project else None,
                        "author": result.get("author"),
                        "branch": result.get("branch"),
                        "review_type": "file",
                    }

            return None
        except Exception as e:
            logger.error(f"获取审查记录信息失败: {e}")
            return None

    async def get_issue_statistics(
        self,
        project_id: int | None = None,
        days: int = 30,
    ) -> dict:
        """获取问题统计信息"""
        from src.service.quality_analytics_service import QualityAnalyticsService

        analytics = QualityAnalyticsService()
        return await analytics.get_issue_distribution(days=days)
