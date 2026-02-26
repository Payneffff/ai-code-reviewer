"""
审查趋势分析服务

提供代码审查趋势统计和分析功能
"""

from datetime import datetime, timedelta, timezone

import pandas as pd

from routes.constants import TREND_UNLIMITED
from src.service.review_service import ReviewService
from src.utils.log import logger


class TrendService:
    """审查趋势分析服务 (Async)"""

    def __init__(self):
        self.review_service = ReviewService()

    async def get_statistics_overview(self, days: int = 30) -> dict:
        """获取仪表盘概览数据"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                mr_df["review_type"] = "mr"
                all_records.append(mr_df)
            if not push_df.empty:
                push_df["review_type"] = "push"
                all_records.append(push_df)

            if not all_records:
                return {
                    "total_reviews": 0,
                    "avg_score": 0,
                    "total_additions": 0,
                    "total_deletions": 0,
                    "active_projects": 0,
                    "active_authors": 0,
                }

            combined_df = pd.concat(all_records, ignore_index=True)

            return {
                "total_reviews": len(combined_df),
                "avg_score": float(combined_df["score"].mean()) if not combined_df.empty else 0,
                "total_additions": int(combined_df["additions"].sum()),
                "total_deletions": int(combined_df["deletions"].sum()),
                "active_projects": combined_df["project_name"].nunique(),
                "active_authors": combined_df["author"].nunique(),
            }
        except Exception as e:
            logger.error(f"Error getting statistics overview: {e}")
            return {
                "total_reviews": 0,
                "avg_score": 0,
                "total_additions": 0,
                "total_deletions": 0,
                "active_projects": 0,
                "active_authors": 0,
            }

    async def get_score_distribution(self, days: int = 30) -> dict:
        """获取分数分布数据"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                all_records.append(mr_df)
            if not push_df.empty:
                all_records.append(push_df)

            if not all_records:
                return {"distribution": {"excellent": 0, "good": 0, "medium": 0, "poor": 0}, "total": 0}

            combined_df = pd.concat(all_records, ignore_index=True)

            excellent = len(combined_df[combined_df["score"] >= 80])
            good = len(combined_df[(combined_df["score"] >= 60) & (combined_df["score"] < 80)])
            medium = len(combined_df[(combined_df["score"] >= 40) & (combined_df["score"] < 60)])
            poor = len(combined_df[combined_df["score"] < 40])

            return {
                "distribution": {"excellent": excellent, "good": good, "medium": medium, "poor": poor},
                "total": len(combined_df),
            }
        except Exception as e:
            logger.error(f"Error getting score distribution: {e}")
            return {"distribution": {"excellent": 0, "good": 0, "medium": 0, "poor": 0}, "total": 0}

    async def get_review_types_stats(self, days: int = 30) -> dict:
        """获取审查类型统计"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, mr_total = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, push_total = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            file_df, _ = await self.review_service.get_file_review_logs(limit=TREND_UNLIMITED, offset=0)

            file_count = len(file_df) if not file_df.empty else 0
            total = mr_total + push_total + file_count

            return {
                "types": {
                    "mr": {"count": mr_total, "percentage": round(mr_total / total * 100, 1) if total > 0 else 0},
                    "push": {"count": push_total, "percentage": round(push_total / total * 100, 1) if total > 0 else 0},
                    "file": {"count": file_count, "percentage": round(file_count / total * 100, 1) if total > 0 else 0},
                },
                "total": total,
            }
        except Exception as e:
            logger.error(f"Error getting review types stats: {e}")
            return {
                "types": {
                    "mr": {"count": 0, "percentage": 0},
                    "push": {"count": 0, "percentage": 0},
                    "file": {"count": 0, "percentage": 0},
                },
                "total": 0,
            }

    async def get_project_rankings(self, days: int = 30, limit: int = 10) -> dict:
        """获取项目排行榜"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                mr_df["review_type"] = "mr"
                all_records.append(mr_df)
            if not push_df.empty:
                push_df["review_type"] = "push"
                all_records.append(push_df)

            if not all_records:
                return {"by_count": [], "by_score": []}

            combined_df = pd.concat(all_records, ignore_index=True)

            count_stats = (
                combined_df.groupby("project_name")
                .agg({"score": "mean", "project_name": "count"})
                .rename(columns={"project_name": "count"})
                .reset_index()
            )

            by_count = count_stats.nlargest(limit, "count").to_dict(orient="records")
            by_score = count_stats.nlargest(limit, "score").to_dict(orient="records")

            return {"by_count": by_count, "by_score": by_score}
        except Exception as e:
            logger.error(f"Error getting project rankings: {e}")
            return {"by_count": [], "by_score": []}

    async def get_developer_rankings(self, days: int = 30, limit: int = 10) -> dict:
        """获取开发者排行榜"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                all_records.append(mr_df)
            if not push_df.empty:
                all_records.append(push_df)

            if not all_records:
                return {"by_count": [], "by_score": [], "by_code": []}

            combined_df = pd.concat(all_records, ignore_index=True)

            combined_df["total_lines"] = combined_df["additions"] + combined_df["deletions"]

            stats = (
                combined_df.groupby("author")
                .agg({"score": "mean", "project_name": "count", "total_lines": "sum"})
                .reset_index()
            )
            stats.columns = ["author", "avg_score", "review_count", "code_lines"]

            by_count = stats.nlargest(limit, "review_count").to_dict(orient="records")
            by_score = stats.nlargest(limit, "avg_score").to_dict(orient="records")
            by_code = stats.nlargest(limit, "code_lines").to_dict(orient="records")

            return {"by_count": by_count, "by_score": by_score, "by_code": by_code}
        except Exception as e:
            logger.error(f"Error getting developer rankings: {e}")
            return {"by_count": [], "by_score": [], "by_code": []}

    async def get_branch_stats(self, days: int = 30, limit: int = 10) -> dict:
        """获取分支统计"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            if push_df.empty:
                return {"by_activity": [], "by_score": []}

            stats = push_df.groupby("branch").agg({"score": "mean", "project_name": "count"}).reset_index()
            stats.columns = ["branch", "avg_score", "review_count"]

            by_activity = stats.nlargest(limit, "review_count").to_dict(orient="records")
            by_score = stats.nlargest(limit, "avg_score").to_dict(orient="records")

            return {"by_activity": by_activity, "by_score": by_score}
        except Exception as e:
            logger.error(f"Error getting branch stats: {e}")
            return {"by_activity": [], "by_score": []}

    async def get_time_analysis(self, days: int = 30) -> dict:
        """获取时间维度分析"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                all_records.append(mr_df)
            if not push_df.empty:
                all_records.append(push_df)

            if not all_records:
                return {
                    "by_hour": [{"hour": i, "count": 0} for i in range(24)],
                    "by_day": [{"day": i, "count": 0} for i in range(7)],
                }

            combined_df = pd.concat(all_records, ignore_index=True)

            combined_df["hour"] = pd.to_datetime(combined_df["updated_at"], unit="s").dt.hour
            combined_df["dayofweek"] = pd.to_datetime(combined_df["updated_at"], unit="s").dt.dayofweek

            hour_counts = combined_df.groupby("hour").size()
            by_hour = [{"hour": i, "count": int(hour_counts.get(i, 0))} for i in range(24)]

            day_counts = combined_df.groupby("dayofweek").size()
            days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
            by_day = [{"day": days[i], "count": int(day_counts.get(i, 0))} for i in range(7)]

            return {"by_hour": by_hour, "by_day": by_day}
        except Exception as e:
            logger.error(f"Error getting time analysis: {e}")
            return {
                "by_hour": [{"hour": i, "count": 0} for i in range(24)],
                "by_day": [{"day": i, "count": 0} for i in range(7)],
            }

    async def get_code_trends(self, days: int = 30, interval: str = "daily") -> dict:
        """获取代码增删趋势"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                mr_df["review_type"] = "mr"
                all_records.append(mr_df)
            if not push_df.empty:
                push_df["review_type"] = "push"
                all_records.append(push_df)

            if not all_records:
                return {"interval": interval, "data": [], "total_additions": 0, "total_deletions": 0}

            combined_df = pd.concat(all_records, ignore_index=True)

            if interval == "daily":
                combined_df["date"] = pd.to_datetime(combined_df["updated_at"], unit="s").dt.date
                group_col = "date"
            else:
                combined_df["week"] = pd.to_datetime(combined_df["updated_at"], unit="s").dt.to_period("W")
                group_col = "week"

            trend_data = (
                combined_df.groupby(group_col)
                .agg({"additions": "sum", "deletions": "sum", "project_name": "count"})
                .reset_index()
            )
            trend_data.columns = ["period", "additions", "deletions", "count"]

            trend_data["period"] = trend_data["period"].apply(lambda x: str(x) if hasattr(x, "strftime") else x)

            return {
                "interval": interval,
                "data": trend_data.to_dict(orient="records"),
                "total_additions": int(combined_df["additions"].sum()),
                "total_deletions": int(combined_df["deletions"].sum()),
            }
        except Exception as e:
            logger.error(f"Error getting code trends: {e}")
            return {"interval": interval, "data": [], "total_additions": 0, "total_deletions": 0}

    async def get_review_trends(
        self, project_names: list[str] | None = None, days: int = 30, interval: str = "daily"
    ) -> dict:
        """获取审查趋势数据（兼容旧接口）"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, mr_total = await self.review_service.get_mr_review_logs(
                project_names=project_names,
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=TREND_UNLIMITED,
                offset=0,
            )

            push_df, push_total = await self.review_service.get_push_review_logs(
                project_names=project_names,
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=TREND_UNLIMITED,
                offset=0,
            )

            all_records = []

            if not mr_df.empty:
                mr_df["review_type"] = "mr"
                all_records.append(mr_df)

            if not push_df.empty:
                push_df["review_type"] = "push"
                all_records.append(push_df)

            if not all_records:
                return self._empty_trend_data(days, interval)

            combined_df = pd.concat(all_records, ignore_index=True)

            if interval == "daily":
                combined_df["date"] = pd.to_datetime(combined_df["updated_at"], unit="s").dt.date
                groupby_col = "date"
            else:
                combined_df["week"] = pd.to_datetime(combined_df["updated_at"], unit="s").dt.to_period("W")
                groupby_col = "week"

            trend_data = (
                combined_df.groupby(groupby_col)
                .agg({"score": ["mean", "count", "min", "max"], "additions": "sum", "deletions": "sum"})
                .reset_index()
            )

            trend_data.columns = [
                "period",
                "avg_score",
                "review_count",
                "min_score",
                "max_score",
                "total_additions",
                "total_deletions",
            ]

            trend_data["period"] = trend_data["period"].apply(lambda x: str(x) if hasattr(x, "strftime") else x)

            type_stats = (
                combined_df.groupby([groupby_col, "review_type"])
                .agg({"score": "mean", "project_name": "count"})
                .reset_index()
            )
            type_stats.columns = ["period", "review_type", "avg_score", "count"]
            type_stats["period"] = type_stats["period"].apply(lambda x: str(x) if hasattr(x, "strftime") else x)

            return {
                "interval": interval,
                "days": days,
                "total_reviews": len(combined_df),
                "trend_data": trend_data.to_dict(orient="records"),
                "type_stats": type_stats.to_dict(orient="records"),
                "overall_avg_score": float(combined_df["score"].mean()) if not combined_df.empty else 0,
                "total_additions": int(combined_df["additions"].sum()),
                "total_deletions": int(combined_df["deletions"].sum()),
            }

        except Exception as e:
            logger.error(f"Error getting review trends: {e}")
            return self._empty_trend_data(days, interval)

    def _empty_trend_data(self, days: int, interval: str) -> dict:
        """返回空的趋势数据"""
        return {
            "interval": interval,
            "days": days,
            "total_reviews": 0,
            "trend_data": [],
            "type_stats": [],
            "overall_avg_score": 0,
            "total_additions": 0,
            "total_deletions": 0,
        }

    async def get_project_quality_summary(self, project_name: str, days: int = 30) -> dict:
        """获取项目质量摘要"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                project_names=[project_name],
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=TREND_UNLIMITED,
                offset=0,
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                project_names=[project_name],
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=TREND_UNLIMITED,
                offset=0,
            )

            all_records = []
            if not mr_df.empty:
                mr_df["review_type"] = "mr"
                all_records.append(mr_df)
            if not push_df.empty:
                push_df["review_type"] = "push"
                all_records.append(push_df)

            if not all_records:
                return {
                    "project_name": project_name,
                    "total_reviews": 0,
                    "avg_score": 0,
                    "quality_trend": "stable",
                    "top_contributors": [],
                    "recent_activity": [],
                }

            combined_df = pd.concat(all_records, ignore_index=True)

            avg_score = float(combined_df["score"].mean())

            if len(combined_df) >= 2:
                recent_scores = combined_df.nlargest(10, "updated_at")["score"].mean()
                older_scores = combined_df.nsmallest(max(1, len(combined_df) - 10), "updated_at")["score"].mean()
                if recent_scores > older_scores + 5:
                    quality_trend = "improving"
                elif recent_scores < older_scores - 5:
                    quality_trend = "declining"
                else:
                    quality_trend = "stable"
            else:
                quality_trend = "stable"

            contributors = (
                combined_df.groupby("author")
                .agg({"score": "mean", "project_name": "count"})
                .nlargest(5, "project_name")
            )
            top_contributors = [
                {"author": author, "avg_score": float(row["score"]), "review_count": int(row["project_name"])}
                for author, row in contributors.iterrows()
            ]

            recent_df = combined_df.nlargest(5, "updated_at")
            recent_activity = []
            for _, row in recent_df.iterrows():
                recent_activity.append(
                    {
                        "type": row["review_type"],
                        "author": row["author"] if "author" in row else row.get("author", "Unknown"),
                        "score": float(row["score"]),
                        "updated_at": int(row["updated_at"]),  # 返回时间戳，由前端格式化
                    }
                )

            return {
                "project_name": project_name,
                "total_reviews": len(combined_df),
                "avg_score": avg_score,
                "quality_trend": quality_trend,
                "top_contributors": top_contributors,
                "recent_activity": recent_activity,
            }

        except Exception as e:
            logger.error(f"Error getting project quality summary: {e}")
            return {"project_name": project_name, "error": str(e)}

    async def get_author_performance(self, author: str, days: int = 30) -> dict:
        """获取作者绩效统计"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            mr_df, _ = await self.review_service.get_mr_review_logs(
                authors=[author], updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            push_df, _ = await self.review_service.get_push_review_logs(
                authors=[author], updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            all_records = []
            if not mr_df.empty:
                all_records.append(mr_df)
            if not push_df.empty:
                all_records.append(push_df)

            if not all_records:
                return {
                    "author": author,
                    "total_reviews": 0,
                    "avg_score": 0,
                    "total_additions": 0,
                    "total_deletions": 0,
                    "projects": [],
                }

            combined_df = pd.concat(all_records, ignore_index=True)

            project_stats = (
                combined_df.groupby("project_name")
                .agg({"score": ["mean", "count"], "additions": "sum", "deletions": "sum"})
                .reset_index()
            )
            project_stats.columns = ["project_name", "avg_score", "review_count", "additions", "deletions"]

            return {
                "author": author,
                "total_reviews": len(combined_df),
                "avg_score": float(combined_df["score"].mean()),
                "total_additions": int(combined_df["additions"].sum()),
                "total_deletions": int(combined_df["deletions"].sum()),
                "projects": project_stats.to_dict(orient="records"),
            }

        except Exception as e:
            logger.error(f"Error getting author performance: {e}")
            return {"author": author, "error": str(e)}

    async def get_issue_overview(self, days: int = 30) -> dict:
        """获取问题概览统计"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            file_df, _ = await self.review_service.get_file_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            if file_df.empty:
                return {
                    "total_issues": 0,
                    "critical_count": 0,
                    "false_positive_count": 0,
                    "fix_rate": 0,
                }

            return {
                "total_issues": len(file_df),
                "critical_count": 0,
                "false_positive_count": 0,
                "fix_rate": 0,
            }
        except Exception as e:
            logger.error(f"Error getting issue overview: {e}")
            return {
                "total_issues": 0,
                "critical_count": 0,
                "false_positive_count": 0,
                "fix_rate": 0,
            }

    async def get_issue_trends(self, days: int = 30) -> dict:
        """获取问题趋势数据"""
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

            file_df, _ = await self.review_service.get_file_review_logs(
                updated_at_gte=start_time, updated_at_lte=end_time, limit=TREND_UNLIMITED, offset=0
            )

            if file_df.empty:
                return {
                    "dates": [],
                    "counts": [],
                    "type_distribution": {},
                    "severity_distribution": {},
                    "top_files": [],
                }

            file_df["date"] = pd.to_datetime(file_df["updated_at"], unit="s").dt.date

            daily_counts = file_df.groupby("date").size()
            dates = [str(d) for d in daily_counts.index]
            counts = daily_counts.values.tolist()

            type_distribution = {}
            severity_distribution = {}

            file_stats = file_df.groupby("file_path").size().reset_index(name="issue_count")
            top_files = file_stats.nlargest(10, "issue_count").to_dict(orient="records")

            return {
                "dates": dates,
                "counts": counts,
                "type_distribution": type_distribution,
                "severity_distribution": severity_distribution,
                "top_files": top_files,
            }
        except Exception as e:
            logger.error(f"Error getting issue trends: {e}")
            return {
                "dates": [],
                "counts": [],
                "type_distribution": {},
                "severity_distribution": {},
                "top_files": [],
            }
