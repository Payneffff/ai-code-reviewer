"""
报告数据收集服务
"""

import pandas as pd
from datetime import datetime, timedelta, timezone

from routes.constants import UNLIMITED
from src.database.factory import DatabaseFactory
from src.utils.log import logger

DATA_SOURCE_MR = "mr"
DATA_SOURCE_PUSH = "push"
DATA_SOURCE_ISSUES = "issues"
DATA_SOURCE_QUALITY = "quality"

TYPE_DAILY = "daily"
TYPE_WEEKLY = "weekly"
TYPE_MONTHLY = "monthly"


class ReportService:
    """报告数据收集服务"""

    def __init__(self):
        """初始化报告服务"""
        self.db = DatabaseFactory.get_instance()

    async def get_latest_report(self, report_type: str) -> dict | None:
        """获取指定类型的最新报告"""
        return await self.db.get_latest_report(report_type)

    async def get_report(self, report_id: int) -> dict | None:
        """获取报告详情"""
        return await self.db.get_report_record(report_id)

    async def list_reports(
        self,
        report_type: str | None = None,
        start_time_gte: int | None = None,
        start_time_lte: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """获取报告列表"""
        return await self.db.get_report_records(
            report_type=report_type,
            start_time_gte=start_time_gte,
            start_time_lte=start_time_lte,
            limit=limit,
            offset=offset,
        )

    async def save_report(self, report_data: dict) -> int:
        """保存报告"""
        report_id = await self.db.insert_report_record(report_data)
        logger.debug(f"报告保存成功: {report_data.get('report_title')} (ID: {report_id})")
        return report_id

    async def update_report(
        self,
        report_id: int,
        report_content: str | None = None,
        status: str | None = None,
    ) -> bool:
        """更新报告"""
        update_data = {}
        if report_content is not None:
            update_data["report_content"] = report_content
        if status is not None:
            update_data["status"] = status

        success = await self.db.update_report_record(report_id, update_data)
        if success:
            logger.debug(f"报告更新成功: ID {report_id}")
        return success

    async def delete_report(self, report_id: int) -> bool:
        """删除报告"""
        success = await self.db.delete_report_record(report_id)
        if success:
            logger.debug(f"报告删除成功: ID {report_id}")
        return success

    async def collect_report_data(
        self, report_type: str, start_time: int, end_time: int, data_sources: list[str]
    ) -> dict:
        """
        收集报告所需的数据

        Args:
            report_type: 报告类型 (daily/weekly/monthly)
            start_time: 统计开始时间戳
            end_time: 统计结束时间戳
            data_sources: 数据来源列表 (mr, push, issues, quality)

        Returns:
            Dict: 收集的数据
        """
        logger.debug(f"开始收集 {report_type} 报告数据，时间范围: {start_time} - {end_time}")

        data = {
            "report_type": report_type,
            "start_time": start_time,
            "end_time": end_time,
            "data_sources": data_sources,
        }

        if DATA_SOURCE_MR in data_sources:
            data["mr_data"] = await self._collect_mr_data(start_time, end_time)

        if DATA_SOURCE_PUSH in data_sources:
            data["push_data"] = await self._collect_push_data(start_time, end_time)

        if DATA_SOURCE_ISSUES in data_sources:
            data["issues_data"] = await self._collect_issues_data(start_time, end_time)

        if DATA_SOURCE_QUALITY in data_sources:
            data["quality_data"] = await self._collect_quality_data(start_time, end_time)

        logger.debug("报告数据收集完成")
        return data

    async def _collect_mr_data(self, start_time: int, end_time: int) -> dict:
        """
        收集 MR/PR 审查数据

        Args:
            start_time: 开始时间戳
            end_time: 结束时间戳

        Returns:
            Dict: MR 数据统计
        """
        try:
            df, total = await self.db.get_mr_review_logs(
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=UNLIMITED,  # 获取所有数据
            )

            if df.empty:
                return {
                    "total_count": 0,
                    "by_author": {},
                    "by_project": {},
                    "avg_score": 0,
                    "total_additions": 0,
                    "total_deletions": 0,
                }

            # 按作者统计
            by_author = {}
            for _, row in df.iterrows():
                author = row["author"]
                if author not in by_author:
                    by_author[author] = {"count": 0, "additions": 0, "deletions": 0, "total_score": 0}
                by_author[author]["count"] += 1
                by_author[author]["additions"] += row.get("additions", 0)
                by_author[author]["deletions"] += row.get("deletions", 0)
                by_author[author]["total_score"] += row.get("score", 0)

            # 计算平均分
            for author in by_author:
                if by_author[author]["count"] > 0:
                    by_author[author]["avg_score"] = by_author[author]["total_score"] / by_author[author]["count"]

            # 按项目统计
            by_project = df.groupby("project_name").size().to_dict()

            return {
                "total_count": len(df),
                "by_author": by_author,
                "by_project": by_project,
                "avg_score": df["score"].mean() if "score" in df.columns else 0,
                "total_additions": df["additions"].sum() if "additions" in df.columns else 0,
                "total_deletions": df["deletions"].sum() if "deletions" in df.columns else 0,
            }
        except Exception as e:
            logger.error(f"收集 MR 数据失败: {e}")
            return {
                "total_count": 0,
                "by_author": {},
                "by_project": {},
                "avg_score": 0,
                "total_additions": 0,
                "total_deletions": 0,
            }

    async def _collect_push_data(self, start_time: int, end_time: int) -> dict:
        """
        收集 Push 提交数据

        Args:
            start_time: 开始时间戳
            end_time: 结束时间戳

        Returns:
            Dict: Push 数据统计
        """
        try:
            df, total = await self.db.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=UNLIMITED
            )

            if df.empty:
                return {"total_count": 0, "by_author": {}, "by_project": {}, "total_additions": 0, "total_deletions": 0}

            # 按作者统计
            by_author = {}
            for _, row in df.iterrows():
                author = row["author"]
                if author not in by_author:
                    by_author[author] = {"count": 0, "additions": 0, "deletions": 0}
                by_author[author]["count"] += 1
                by_author[author]["additions"] += row.get("additions", 0)
                by_author[author]["deletions"] += row.get("deletions", 0)

            # 按项目统计
            by_project = df.groupby("project_name").size().to_dict()

            return {
                "total_count": len(df),
                "by_author": by_author,
                "by_project": by_project,
                "total_additions": df["additions"].sum() if "additions" in df.columns else 0,
                "total_deletions": df["deletions"].sum() if "deletions" in df.columns else 0,
            }
        except Exception as e:
            logger.error(f"收集 Push 数据失败: {e}")
            return {"total_count": 0, "by_author": {}, "by_project": {}, "total_additions": 0, "total_deletions": 0}

    async def _collect_issues_data(self, start_time: int, end_time: int) -> dict:
        """
        收集问题统计数据

        Args:
            start_time: 开始时间戳
            end_time: 结束时间戳

        Returns:
            Dict: 问题统计
        """
        try:
            df, total = await self.db.get_review_issues(limit=UNLIMITED)

            if df.empty:
                return {"total_count": 0, "by_type": {}, "by_severity": {}, "false_positive_count": 0}

            # 按类型统计
            by_type = df.groupby("issue_type").size().to_dict() if "issue_type" in df.columns else {}

            # 按严重程度统计
            by_severity = df.groupby("severity").size().to_dict() if "severity" in df.columns else {}

            # 误报数量
            false_positive_count = df[df.get("is_false_positive", False)].shape[0]

            return {
                "total_count": len(df),
                "by_type": by_type,
                "by_severity": by_severity,
                "false_positive_count": false_positive_count,
            }
        except Exception as e:
            logger.error(f"收集问题数据失败: {e}")
            return {"total_count": 0, "by_type": {}, "by_severity": {}, "false_positive_count": 0}

    async def _collect_quality_data(self, start_time: int, end_time: int) -> dict:
        """
        收集质量指标数据

        Args:
            start_time: 开始时间戳
            end_time: 结束时间戳

        Returns:
            Dict: 质量指标
        """
        try:
            # 合并 MR 和 Push 数据来计算质量指标
            mr_df, _ = await self.db.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=UNLIMITED
            )

            push_df, _ = await self.db.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=UNLIMITED
            )

            # 计算平均分数
            mr_avg_score = mr_df["score"].mean() if not mr_df.empty and "score" in mr_df.columns else 0
            push_avg_score = push_df["score"].mean() if not push_df.empty and "score" in push_df.columns else 0

            # 计算代码行数变化
            total_additions = 0
            total_deletions = 0

            if not mr_df.empty:
                total_additions += mr_df.get("additions", 0).sum()
                total_deletions += mr_df.get("deletions", 0).sum()

            if not push_df.empty:
                total_additions += push_df.get("additions", 0).sum()
                total_deletions += push_df.get("deletions", 0).sum()

            # 综合质量评分（0-100）
            overall_score = (mr_avg_score + push_avg_score) / 2 if mr_avg_score or push_avg_score else 0

            return {
                "overall_score": round(overall_score, 2),
                "mr_avg_score": round(mr_avg_score, 2),
                "push_avg_score": round(push_avg_score, 2),
                "total_additions": int(total_additions),
                "total_deletions": int(total_deletions),
                "net_changes": int(total_additions - total_deletions),
            }
        except Exception as e:
            logger.error(f"收集质量数据失败: {e}")
            return {
                "overall_score": 0,
                "mr_avg_score": 0,
                "push_avg_score": 0,
                "total_additions": 0,
                "total_deletions": 0,
                "net_changes": 0,
            }

    def get_time_range(self, report_type: str, base_date: datetime | None = None) -> tuple[int, int]:
        """
        根据报告类型获取时间范围

        Args:
            report_type: 报告类型
            base_date: 基准日期（默认为当前日期）

        Returns:
            Tuple[int, int]: (开始时间戳, 结束时间戳)
        """
        if base_date is None:
            base_date = datetime.now(timezone.utc)

        if report_type == TYPE_DAILY:
            start = base_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = base_date.replace(hour=23, minute=59, second=59, microsecond=0)

        elif report_type == TYPE_WEEKLY:
            start = base_date - timedelta(days=base_date.weekday())
            start = start.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=6)
            end = end.replace(hour=23, minute=59, second=59, microsecond=0)

        elif report_type == TYPE_MONTHLY:
            # 月报：本月 1 号 0 点到最后一天 23:59:59
            start = base_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # 获取下个月第一天，再减一天得到本月最后一天
            if base_date.month == 12:
                next_month = base_date.replace(year=base_date.year + 1, month=1, day=1)
            else:
                next_month = base_date.replace(month=base_date.month + 1, day=1)
            end = next_month - timedelta(days=1)
            end = end.replace(hour=23, minute=59, second=59, microsecond=0)

        else:
            raise ValueError(f"不支持的报告类型: {report_type}")

        return int(start.timestamp()), int(end.timestamp())
