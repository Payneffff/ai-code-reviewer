"""
质量分析服务
质量分析系统 - 数据洞察与质量分析

提供代码质量分析、团队效能洞察、趋势预测等功能
"""

from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from routes.constants import DEFAULT_DAILY_COMMIT_RATE, ONE_MONTH_DAYS, UNLIMITED
from src.database.factory import DatabaseFactory
from src.utils.log import logger

SEVERITY_WEIGHTS = {"critical": -20, "high": -10, "medium": -5, "low": -2, "info": 0}
RISK_SCORE_WEIGHTS = {"critical": 5, "high": 3, "medium": 1}
ALL_SEVERITY_LEVELS = ["critical", "high", "medium", "low", "info"]


class DataFrameFilter:
    """DataFrame 过滤工具类"""

    @staticmethod
    def filter_by_days(df: pd.DataFrame, timestamp_column: str, days: int) -> pd.DataFrame:
        """按天数过滤 DataFrame"""
        if df.empty or timestamp_column not in df.columns:
            return df

        df = df.copy()
        df["date"] = pd.to_datetime(df[timestamp_column], unit="s", utc=True)
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        return df[df["date"] > cutoff]

    @staticmethod
    def filter_non_empty(df: pd.DataFrame, column: str) -> pd.DataFrame:
        """过滤掉指定列为空的行"""
        if df.empty or column not in df.columns:
            return pd.DataFrame()
        return df[df[column].notna()].copy()


class FileAnalyzer:
    """文件分析工具类"""

    def __init__(self, severity_weights: dict = None, risk_weights: dict = None):
        self.severity_weights = severity_weights or SEVERITY_WEIGHTS
        self.risk_weights = risk_weights or RISK_SCORE_WEIGHTS

    def analyze_files(self, df: pd.DataFrame, limit: int = 20) -> list[dict[str, Any]]:
        """分析文件问题分布"""
        df_files = DataFrameFilter.filter_non_empty(df, "file_path")
        if df_files.empty:
            return []

        file_stats = self._aggregate_file_stats(df_files)
        return self._format_results(file_stats, limit)

    def _aggregate_file_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """聚合文件统计"""
        # 基础统计
        file_stats = df.groupby("file_path").agg(
            issue_count=("id", "count")
        ).reset_index()

        # 为每个严重程度添加计数
        for severity in ALL_SEVERITY_LEVELS:
            severity_df = df[df["severity"] == severity].groupby("file_path").size()
            file_stats = file_stats.merge(
                severity_df.rename(f"{severity}_count"),
                on="file_path",
                how="left"
            )
            file_stats[f"{severity}_count"] = file_stats[f"{severity}_count"].fillna(0).astype(int)

        # 计算风险评分
        file_stats["risk_score"] = sum(
            file_stats[f"{s}_count"] * self.risk_weights.get(s, 0)
            for s in ALL_SEVERITY_LEVELS
        ) / file_stats["issue_count"].clip(lower=1)

        return file_stats.sort_values(["risk_score", "issue_count"], ascending=False)

    def _format_results(self, file_stats: pd.DataFrame, limit: int) -> list[dict]:
        """格式化结果"""
        results = []
        for _, row in file_stats.head(limit).iterrows():
            result = {
                "file_path": row["file_path"],
                "issue_count": int(row["issue_count"]),
                "risk_score": round(float(row["risk_score"]), 2),
            }
            for s in ALL_SEVERITY_LEVELS:
                if f"{s}_count" in row:
                    result[f"{s}_count"] = int(row[f"{s}_count"])
            results.append(result)
        return results


class QualityAnalyticsService:
    """质量分析服务"""

    def __init__(self):
        self.db = DatabaseFactory.create_database()
        self.file_analyzer = FileAnalyzer()

    async def _ensure_connected(self):
        """确保数据库已连接"""
        if not self.db.database.is_connected:
            await self.db.connect()

    async def _filter_by_project_id(self, df: pd.DataFrame, project_id: int) -> pd.DataFrame:
        """根据项目ID过滤 DataFrame（通过 file_path 推断）"""
        if df.empty:
            return df

        try:
            project = await self.db.get_project(project_id)
            project_name = project.name if project else None

            if project_name and "file_path" in df.columns:
                filtered_df = df[df["file_path"].str.contains(project_name, na=False)]
                logger.info(f"按项目 '{project_name}' 过滤: {len(df)} -> {len(filtered_df)} 条记录")
                return filtered_df
        except Exception as e:
            logger.warning(f"项目过滤失败: {e}")

        return df

    async def get_quality_summary(self, project_id: int | None = None, days: int = 30) -> dict[str, Any]:
        """获取质量摘要"""
        try:
            await self._ensure_connected()
            df, total = await self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return self._empty_quality_summary()

            if project_id:
                df = await self._filter_by_project_id(df, project_id)
                if df.empty:
                    return self._empty_quality_summary()
                total = len(df)

            by_type = df["issue_type"].value_counts().to_dict()
            by_severity = df["severity"].value_counts().to_dict()
            quality_score = self._calculate_quality_score(df)
            false_positive_rate = df[df["is_false_positive"] == 1].shape[0] / total if total > 0 else 0

            # 合并 MR 和 Push 数据计算覆盖率和趋势
            df_mr, _ = await self.db.get_mr_review_logs(limit=UNLIMITED)
            df_push, _ = await self.db.get_push_review_logs(limit=UNLIMITED)

            df_list = []
            if not df_mr.empty:
                df_list.append(df_mr)
            if not df_push.empty:
                df_list.append(df_push)

            df_all = pd.concat(df_list, ignore_index=True) if df_list else pd.DataFrame()

            coverage_rate = self._calculate_coverage_rate(df_all)
            trend_rate = self._calculate_trend_rate(df_all)

            return {
                "total_issues": int(total),
                "by_type": by_type,
                "by_severity": by_severity,
                "quality_score": quality_score,
                "false_positive_rate": round(false_positive_rate * 100, 2),
                "coverage_rate": coverage_rate,
                "trend_rate": trend_rate,
                "period_days": days,
            }

        except Exception as e:
            logger.error(f"获取质量摘要失败: {e}")
            return self._empty_quality_summary()

    def _empty_quality_summary(self) -> dict[str, Any]:
        """返回空的质量摘要"""
        return {
            "total_issues": 0,
            "by_type": {},
            "by_severity": {},
            "quality_score": 100,
            "false_positive_rate": 0.0,
            "coverage_rate": 0.0,
            "trend_rate": 0.0,
            "period_days": 30,
        }

    def _calculate_coverage_rate(self, df_mr: pd.DataFrame) -> float:
        """计算审查覆盖率"""
        try:
            if df_mr.empty:
                return 0.0

            total_reviews = len(df_mr)
            if total_reviews == 0:
                return 0.0

            estimated_total_commits = ONE_MONTH_DAYS * DEFAULT_DAILY_COMMIT_RATE
            coverage_rate = min(100, (total_reviews / estimated_total_commits) * 100)

            return round(float(coverage_rate), 2)

        except Exception as e:
            logger.error(f"计算覆盖率失败: {e}")
            return 0.0

    def _calculate_trend_rate(self, df_mr: pd.DataFrame) -> float:
        """计算质量趋势率"""
        try:
            if df_mr.empty or "score" not in df_mr.columns:
                return 0.0

            df_mr = df_mr.sort_values("updated_at")
            recent_df = df_mr.tail(30)

            if len(recent_df) < 2:
                return 0.0

            mid = len(recent_df) // 2
            first_half_avg = recent_df.iloc[:mid]["score"].mean()
            second_half_avg = recent_df.iloc[mid:]["score"].mean()

            if pd.isna(first_half_avg) or pd.isna(second_half_avg):
                return 0.0

            trend_rate = (second_half_avg - first_half_avg) / first_half_avg * 100 if first_half_avg > 0 else 0.0

            return round(float(trend_rate), 2)

        except Exception as e:
            logger.error(f"计算趋势率失败: {e}")
            return 0.0

    def _calculate_quality_score(self, df: pd.DataFrame) -> int:
        """计算质量评分"""
        score = 100

        for severity, weight in SEVERITY_WEIGHTS.items():
            count = df[df["severity"] == severity].shape[0]
            score += count * weight

        return max(0, min(100, score))

    async def get_team_metrics(self, days: int = 30) -> list[dict[str, Any]]:
        """获取团队效能指标"""
        try:
            await self._ensure_connected()
            # 同时从 MR 和 Push 获取数据
            df_mr, mr_total = await self.db.get_mr_review_logs(limit=UNLIMITED)
            df_push, push_total = await self.db.get_push_review_logs(limit=UNLIMITED)

            # 合并数据（Push 数据也使用相同的字段）
            df_list = []
            if not df_mr.empty:
                df_list.append(df_mr)
            if not df_push.empty:
                # push_review_log 字段与 mr_review_log 兼容
                df_list.append(df_push)

            if not df_list:
                return []

            df = pd.concat(df_list, ignore_index=True)

            metrics = []

            for author in df["author"].unique():
                author_df = df[df["author"] == author]

                commit_count = len(author_df)
                avg_score = author_df["score"].mean() if "score" in author_df.columns else 0
                total_additions = author_df["additions"].sum() if "additions" in author_df.columns else 0
                total_deletions = author_df["deletions"].sum() if "deletions" in author_df.columns else 0

                metrics.append(
                    {
                        "author": author,
                        "commit_count": int(commit_count),
                        "avg_score": round(float(avg_score), 2),
                        "total_additions": int(total_additions),
                        "total_deletions": int(total_deletions),
                        "total_changes": int(total_additions + total_deletions),
                    }
                )

            metrics.sort(key=lambda x: x["commit_count"], reverse=True)

            return metrics

        except Exception as e:
            logger.error(f"获取团队指标失败: {e}")
            return []

    async def get_trend_data(self, project_id: int | None = None, days: int = 90) -> dict[str, Any]:
        """获取趋势数据（按严重程度分组）"""
        empty_result = {"dates": [], "series": {s: [] for s in ALL_SEVERITY_LEVELS}}

        try:
            await self._ensure_connected()
            df_issues, total = await self.db.get_review_issues(limit=UNLIMITED)

            if df_issues.empty:
                return empty_result

            df_issues = DataFrameFilter.filter_by_days(df_issues, "created_at", days)

            if df_issues.empty:
                return empty_result

            daily_severity = df_issues.groupby([df_issues["date"].dt.date, "severity"]).size().unstack(fill_value=0)

            if daily_severity.empty:
                return empty_result

            for severity in ALL_SEVERITY_LEVELS:
                if severity not in daily_severity.columns:
                    daily_severity[severity] = 0

            dates = [str(d) for d in daily_severity.index.tolist()]

            return {
                "dates": dates,
                "series": {s: daily_severity[s].tolist() for s in ALL_SEVERITY_LEVELS},
            }

        except Exception as e:
            logger.error(f"获取趋势数据失败: {e}")
            return empty_result

    async def get_bug_trend(self, days: int = 30) -> list[int]:
        """获取Bug数量趋势"""
        try:
            await self._ensure_connected()
            df, _ = await self.db.get_review_issues(limit=UNLIMITED)

            if df.empty:
                return []

            df_bug = df[df["issue_type"] == "bug"].copy()

            if df_bug.empty:
                return []

            df_bug = DataFrameFilter.filter_by_days(df_bug, "created_at", days)

            if df_bug.empty:
                return []

            return df_bug.groupby(df_bug["date"].dt.date).size().tolist()

        except Exception as e:
            logger.error(f"获取Bug趋势失败: {e}")
            return []

    async def get_recent_quality_scores(self, days: int = 7) -> list[float]:
        """获取最近的质量评分列表"""
        try:
            await self._ensure_connected()
            # 同时从 MR 和 Push 获取数据
            df_mr, _ = await self.db.get_mr_review_logs(limit=UNLIMITED)
            df_push, _ = await self.db.get_push_review_logs(limit=UNLIMITED)

            # 合并数据
            df_list = []
            if not df_mr.empty:
                df_list.append(df_mr)
            if not df_push.empty:
                df_list.append(df_push)

            if not df_list:
                return []

            df = pd.concat(df_list, ignore_index=True)

            if "score" not in df.columns:
                return []

            df = DataFrameFilter.filter_by_days(df, "updated_at", days)

            if df.empty:
                return []

            return df.groupby(df["date"].dt.date)["score"].mean().tolist()

        except Exception as e:
            logger.error(f"获取最近质量评分失败: {e}")
            return []

    async def get_issue_distribution(self, days: int = 30) -> dict[str, Any]:
        """获取问题分布"""
        try:
            await self._ensure_connected()
            df, total = await self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return {"by_type": {}, "by_severity": {}, "total": 0}

            by_type = df["issue_type"].value_counts().to_dict()
            by_severity = df["severity"].value_counts().to_dict()

            return {"by_type": by_type, "by_severity": by_severity, "total": int(total)}

        except Exception as e:
            logger.error(f"获取问题分布失败: {e}")
            return {"by_type": {}, "by_severity": {}, "total": 0}

    async def get_file_quality_analysis(self, project_id: int, days: int = 30) -> list[dict[str, Any]]:
        """获取文件质量分析"""
        try:
            await self._ensure_connected()
            df, total = await self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return []

            return self.file_analyzer.analyze_files(df, limit=20)

        except Exception as e:
            logger.error(f"获取文件质量分析失败: {e}")
            return []

    async def get_top_files(
        self, project_id: int | None = None, days: int = 30, limit: int = 10
    ) -> list[dict[str, Any]]:
        """获取Top问题文件"""
        try:
            await self._ensure_connected()
            df, total = await self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return []

            return self.file_analyzer.analyze_files(df, limit=limit)

        except Exception as e:
            logger.error(f"获取Top问题文件失败: {e}")
            return []


class TrendPredictor:
    """趋势预测器"""

    def predict_bug_trend(self, historical_data: list[int], future_days: int = 30) -> dict[str, Any]:
        """预测Bug数量趋势"""
        if len(historical_data) < 3:
            return {"predicted": [], "trend": "insufficient_data", "confidence": 0.0}

        import numpy as np

        x = np.array(range(len(historical_data)))
        y = np.array(historical_data)

        slope, intercept = np.polyfit(x, y, 1)

        future_x = np.array(range(len(historical_data), len(historical_data) + future_days))
        predicted = slope * future_x + intercept
        predicted = np.maximum(predicted, 0)

        if slope > 0.1:
            trend = "increasing"
        elif slope < -0.1:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "predicted": [round(float(p), 2) for p in predicted],
            "trend": trend,
            "slope": round(float(slope), 4),
            "confidence": 0.7,
        }

    def detect_quality_degradation(self, recent_scores: list[float], threshold: float = 0.1) -> dict[str, Any]:
        """检测质量下降"""
        if len(recent_scores) < 2:
            return {"is_degrading": False, "degradation_rate": 0.0, "alert_level": "info"}

        mid = len(recent_scores) // 2
        first_half_avg = sum(recent_scores[:mid]) / mid if mid > 0 else 0
        second_half_avg = sum(recent_scores[mid:]) / (len(recent_scores) - mid)

        degradation = (first_half_avg - second_half_avg) / first_half_avg if first_half_avg > 0 else 0

        alert_level = ("critical" if degradation > 0.2 else "warning") if degradation > threshold else "info"

        return {
            "is_degrading": degradation > threshold,
            "degradation_rate": round(degradation * 100, 2),
            "alert_level": alert_level,
            "recent_avg": round(sum(recent_scores) / len(recent_scores), 2),
        }


class PersonalQualityReport:
    """个人质量报告生成器"""

    def __init__(self):
        self.db = DatabaseFactory.create_database()
        self.analytics = QualityAnalyticsService()

    async def _ensure_connected(self):
        """确保数据库已连接"""
        if not self.db.database.is_connected:
            await self.db.connect()

    async def generate_weekly_report(self, user_id: int, username: str) -> dict[str, Any]:
        """生成周报"""
        try:
            await self._ensure_connected()
            df, _ = await self.db.get_mr_review_logs(authors=[username], limit=1000)

            if df.empty:
                return self._empty_report(user_id, username)

            total_commits = len(df)
            avg_score = df["score"].mean() if "score" in df.columns else 100

            issues_df, _ = await self.db.get_review_issues(limit=100)

            top_issues = []
            if not issues_df.empty:
                by_type = issues_df["issue_type"].value_counts().head(5).to_dict()
                for issue_type, count in by_type.items():
                    top_issues.append({"type": issue_type, "count": count})

            suggestions = self._generate_suggestions(avg_score, top_issues)

            return {
                "user_id": user_id,
                "username": username,
                "period": "last_7_days",
                "summary": {
                    "total_commits": int(total_commits),
                    "total_reviews": int(total_commits),
                    "avg_quality_score": round(float(avg_score), 2),
                },
                "top_issues": top_issues,
                "improvement_suggestions": suggestions,
            }

        except Exception as e:
            logger.error(f"生成周报失败: {e}")
            return {"user_id": user_id, "username": username, "error": str(e)}

    def _empty_report(self, user_id: int, username: str) -> dict[str, Any]:
        """返回空报告"""
        return {
            "user_id": user_id,
            "username": username,
            "period": "last_7_days",
            "summary": {"total_commits": 0, "total_reviews": 0, "avg_quality_score": 100},
            "top_issues": [],
            "improvement_suggestions": [],
        }

    def _generate_suggestions(self, avg_score: float, top_issues: list[dict]) -> list[dict[str, Any]]:
        """生成改进建议"""
        suggestions = []

        if avg_score < 70:
            suggestions.append(
                {"type": "quality", "priority": "high", "suggestion": "代码质量评分较低,建议加强代码审查和单元测试"}
            )

        issue_types = [issue["type"] for issue in top_issues]

        issue_suggestions = {
            "security": {
                "type": "security",
                "priority": "critical",
                "suggestion": "发现安全问题,建议学习OWASP Top 10安全最佳实践",
            },
            "performance": {
                "type": "performance",
                "priority": "medium",
                "suggestion": "存在性能问题,建议关注数据库查询优化和缓存使用",
            },
            "code_smell": {
                "type": "code_smell",
                "priority": "low",
                "suggestion": "存在代码异味,建议重构重复代码和过长函数",
            },
        }

        for issue_type in issue_types:
            if issue_type in issue_suggestions:
                suggestions.append(issue_suggestions[issue_type])

        return suggestions
