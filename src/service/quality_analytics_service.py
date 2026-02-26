"""
质量分析服务
Phase 3 - 数据洞察与质量分析

提供代码质量分析、团队效能洞察、趋势预测等功能
"""

from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from routes.constants import DEFAULT_DAILY_COMMIT_RATE, ONE_MONTH_DAYS, UNLIMITED
from src.database.factory import DatabaseFactory
from src.utils.log import logger


class QualityAnalyticsService:
    """
    质量分析服务

    功能:
    - 多维度质量仪表盘
    - 团队效能分析
    - 趋势预测
    """

    def __init__(self):
        """初始化服务"""
        self.db = DatabaseFactory.create_database()

    def get_quality_summary(self, project_id: int | None = None, days: int = 30) -> dict[str, Any]:
        """
        获取质量摘要

        Args:
            project_id: 项目ID
            days: 统计天数

        Returns:
            质量摘要数据
        """
        try:
            # 获取问题数据
            df, total = self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return self._empty_quality_summary()

            # 按类型统计
            by_type = df["issue_type"].value_counts().to_dict()

            # 按严重程度统计
            by_severity = df["severity"].value_counts().to_dict()

            # 计算质量评分 (0-100)
            quality_score = self._calculate_quality_score(df)

            # 误报率
            false_positive_rate = df[df["is_false_positive"]].shape[0] / total if total > 0 else 0

            # 计算覆盖率（基于审查记录）
            df_mr, mr_total = self.db.get_mr_review_logs(limit=UNLIMITED)
            coverage_rate = self._calculate_coverage_rate(df_mr)

            # 计算趋势率
            trend_rate = self._calculate_trend_rate(df_mr)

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
        """
        计算审查覆盖率

        Args:
            df_mr: 审查记录数据框

        Returns:
            覆盖率百分比
        """
        try:
            if df_mr.empty:
                return 0.0

            # 简单计算：有审查记录的提交占比
            # 实际应该基于所有提交数
            total_reviews = len(df_mr)

            # 这里简化处理，假设覆盖率基于审查次数
            # 实际应该从 Git API 获取总提交数
            if total_reviews == 0:
                return 0.0

            # 临时算法：基于最近30天的审查次数估算
            # 假设每天平均有 DEFAULT_DAILY_COMMIT_RATE 次提交需要审查
            estimated_total_commits = ONE_MONTH_DAYS * DEFAULT_DAILY_COMMIT_RATE
            coverage_rate = min(100, (total_reviews / estimated_total_commits) * 100)

            return round(float(coverage_rate), 2)

        except Exception as e:
            logger.error(f"计算覆盖率失败: {e}")
            return 0.0

    def _calculate_trend_rate(self, df_mr: pd.DataFrame) -> float:
        """
        计算质量趋势率

        Args:
            df_mr: 审查记录数据框

        Returns:
            趋势率（正数表示提升，负数表示下降）
        """
        try:
            if df_mr.empty or "score" not in df_mr.columns:
                return 0.0

            # 按时间排序
            df_mr = df_mr.sort_values("updated_at")

            # 取最近30条记录
            recent_df = df_mr.tail(30)

            if len(recent_df) < 2:
                return 0.0

            # 计算前半部分和后半部分的平均分
            mid = len(recent_df) // 2
            first_half_avg = recent_df.iloc[:mid]["score"].mean()
            second_half_avg = recent_df.iloc[mid:]["score"].mean()

            if pd.isna(first_half_avg) or pd.isna(second_half_avg):
                return 0.0

            # 计算变化率
            trend_rate = (second_half_avg - first_half_avg) / first_half_avg * 100 if first_half_avg > 0 else 0.0

            return round(float(trend_rate), 2)

        except Exception as e:
            logger.error(f"计算趋势率失败: {e}")
            return 0.0

    def _calculate_quality_score(self, df: pd.DataFrame) -> int:
        """
        计算质量评分

        算法:
        - Critical问题: -20分
        - High问题: -10分
        - Medium问题: -5分
        - Low问题: -2分
        - Info问题: -0分
        - 起始分: 100

        Args:
            df: 问题数据框

        Returns:
            质量评分 (0-100)
        """
        score = 100

        severity_weights = {"critical": -20, "high": -10, "medium": -5, "low": -2, "info": 0}

        for severity, weight in severity_weights.items():
            count = df[df["severity"] == severity].shape[0]
            score += count * weight

        return max(0, min(100, score))

    def get_team_metrics(self, days: int = 30) -> list[dict[str, Any]]:
        """
        获取团队效能指标

        Args:
            days: 统计天数

        Returns:
            团队成员指标列表
        """
        try:
            # 获取审查记录
            df_mr, _ = self.db.get_mr_review_logs(limit=UNLIMITED)

            if df_mr.empty:
                return []

            # 按作者统计
            metrics = []

            for author in df_mr["author"].unique():
                author_df = df_mr[df_mr["author"] == author]

                # 提交次数
                commit_count = len(author_df)

                # 平均分数
                avg_score = author_df["score"].mean() if "score" in author_df.columns else 0

                # 代码变更量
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

            # 按提交次数排序
            metrics.sort(key=lambda x: x["commit_count"], reverse=True)

            return metrics

        except Exception as e:
            logger.error(f"获取团队指标失败: {e}")
            return []

    def get_trend_data(self, project_id: int | None = None, days: int = 90) -> dict[str, Any]:
        """
        获取趋势数据（按严重程度分组）

        Args:
            project_id: 项目ID
            days: 统计天数

        Returns:
            趋势数据
        """
        try:
            # 获取问题数据
            df_issues, total = self.db.get_review_issues(limit=UNLIMITED)

            if df_issues.empty:
                return {"dates": [], "series": {"critical": [], "high": [], "medium": [], "low": [], "info": []}}

            # 按日期和严重程度分组
            df_issues["date"] = pd.to_datetime(df_issues["created_at"], unit="s")
            df_issues = df_issues[df_issues["date"] > (datetime.now(timezone.utc) - timedelta(days=days))]

            # 按日期和严重程度聚合
            daily_severity = df_issues.groupby([df_issues["date"].dt.date, "severity"]).size().unstack(fill_value=0)

            if daily_severity.empty:
                return {"dates": [], "series": {"critical": [], "high": [], "medium": [], "low": [], "info": []}}

            # 确保所有严重程度都存在
            for severity in ["critical", "high", "medium", "low", "info"]:
                if severity not in daily_severity.columns:
                    daily_severity[severity] = 0

            # 转换为前端需要的格式
            dates = [str(d) for d in daily_severity.index.tolist()]

            return {
                "dates": dates,
                "series": {
                    "critical": daily_severity["critical"].tolist(),
                    "high": daily_severity["high"].tolist(),
                    "medium": daily_severity["medium"].tolist(),
                    "low": daily_severity["low"].tolist(),
                    "info": daily_severity["info"].tolist(),
                },
            }

        except Exception as e:
            logger.error(f"获取趋势数据失败: {e}")
            return {"dates": [], "series": {"critical": [], "high": [], "medium": [], "low": [], "info": []}}

    def get_bug_trend(self, days: int = 30) -> list[int]:
        """
        获取Bug数量趋势

        Args:
            days: 统计天数

        Returns:
            每天的Bug数量列表
        """
        try:
            df, _ = self.db.get_review_issues(limit=UNLIMITED)

            if df.empty:
                return []

            # 只统计 bug 类型的问题
            df_bug = df[df["issue_type"] == "bug"].copy()

            if df_bug.empty:
                return []

            # 按日期分组
            df_bug["date"] = pd.to_datetime(df_bug["created_at"], unit="s")
            df_bug = df_bug[df_bug["date"] > (datetime.now(timezone.utc) - timedelta(days=days))]

            daily_counts = df_bug.groupby(df_bug["date"].dt.date).size().tolist()

            return daily_counts

        except Exception as e:
            logger.error(f"获取Bug趋势失败: {e}")
            return []

    def get_recent_quality_scores(self, days: int = 7) -> list[float]:
        """
        获取最近的质量评分列表

        Args:
            days: 统计天数

        Returns:
            质量评分列表
        """
        try:
            df_mr, _ = self.db.get_mr_review_logs(limit=UNLIMITED)

            if df_mr.empty or "score" not in df_mr.columns:
                return []

            # 按日期过滤
            df_mr["date"] = pd.to_datetime(df_mr["updated_at"], unit="s")
            df_mr = df_mr[df_mr["date"] > (datetime.now(timezone.utc) - timedelta(days=days))]

            # 按日期分组计算平均分
            daily_scores = df_mr.groupby(df_mr["date"].dt.date)["score"].mean().tolist()

            return daily_scores

        except Exception as e:
            logger.error(f"获取最近质量评分失败: {e}")
            return []

    def get_issue_distribution(self, days: int = 30) -> dict[str, Any]:
        """
        获取问题分布

        Args:
            days: 统计天数

        Returns:
            问题分布数据
        """
        try:
            df, total = self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return {"by_type": {}, "by_severity": {}, "total": 0}

            # 按类型统计
            by_type = df["issue_type"].value_counts().to_dict()

            # 按严重程度统计
            by_severity = df["severity"].value_counts().to_dict()

            return {"by_type": by_type, "by_severity": by_severity, "total": int(total)}

        except Exception as e:
            logger.error(f"获取问题分布失败: {e}")
            return {"by_type": {}, "by_severity": {}, "total": 0}

    def get_file_quality_analysis(self, project_id: int, days: int = 30) -> list[dict[str, Any]]:
        """
        获取文件质量分析

        Args:
            project_id: 项目ID
            days: 统计天数

        Returns:
            高风险文件列表
        """
        try:
            df, total = self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return []

            # 按文件路径统计
            df_files = df[df["file_path"].notna()].copy()

            if df_files.empty:
                return []

            # 按文件分组统计
            file_stats = (
                df_files.groupby("file_path")
                .agg({"id": "count", "severity": lambda x: (x == "critical").sum() + (x == "high").sum() * 0.5})
                .reset_index()
            )

            file_stats.columns = ["file_path", "issue_count", "severity_score"]
            file_stats = file_stats.sort_values(["severity_score", "issue_count"], ascending=False)

            # 转换为列表
            result = []
            for _, row in file_stats.head(20).iterrows():
                result.append(
                    {
                        "file_path": row["file_path"],
                        "issue_count": int(row["issue_count"]),
                        "risk_score": round(float(row["severity_score"]), 2),
                    }
                )

            return result

        except Exception as e:
            logger.error(f"获取文件质量分析失败: {e}")
            return []

    def get_top_files(self, project_id: int | None = None, days: int = 30, limit: int = 10) -> list[dict[str, Any]]:
        """
        获取Top问题文件

        Args:
            project_id: 项目ID（可选）
            days: 统计天数
            limit: 返回数量限制

        Returns:
            Top问题文件列表
        """
        try:
            df, total = self.db.get_review_issues(limit=UNLIMITED)

            if total == 0:
                return []

            # 按文件路径统计
            df_files = df[df["file_path"].notna()].copy()

            if df_files.empty:
                return []

            # 按文件分组统计，包含更多详细信息
            file_stats = (
                df_files.groupby("file_path")
                .agg(
                    {
                        "id": "count",
                        "severity": [
                            ("critical", lambda x: (x == "critical").sum()),
                            ("high", lambda x: (x == "high").sum()),
                            ("medium", lambda x: (x == "medium").sum()),
                        ],
                    }
                )
                .reset_index()
            )

            # 展平多级列
            file_stats.columns = ["file_path", "issue_count", "critical_count", "high_count", "medium_count"]

            # 计算风险分数（严重问题权重更高）
            file_stats["risk_score"] = (
                file_stats["critical_count"] * 5
                + file_stats["high_count"] * 3
                + file_stats["medium_count"] * 1
            )

            file_stats = file_stats.sort_values(["risk_score", "issue_count"], ascending=False)

            # 转换为列表
            result = []
            for _, row in file_stats.head(limit).iterrows():
                result.append(
                    {
                        "file_path": row["file_path"],
                        "issue_count": int(row["issue_count"]),
                        "critical_count": int(row["critical_count"]),
                        "high_count": int(row["high_count"]),
                        "medium_count": int(row["medium_count"]),
                        "risk_score": round(float(row["risk_score"]), 2),
                    }
                )

            return result

        except Exception as e:
            logger.error(f"获取Top问题文件失败: {e}")
            return []


class TrendPredictor:
    """
    趋势预测器

    使用简单线性回归预测未来趋势
    """

    def __init__(self):
        """初始化预测器"""
        pass

    def predict_bug_trend(self, historical_data: list[int], future_days: int = 30) -> dict[str, Any]:
        """
        预测Bug数量趋势

        Args:
            historical_data: 历史数据列表
            future_days: 预测天数

        Returns:
            预测结果
        """
        if len(historical_data) < 3:
            return {"predicted": [], "trend": "insufficient_data", "confidence": 0.0}

        # 简单线性回归
        import numpy as np

        x = np.array(range(len(historical_data)))
        y = np.array(historical_data)

        # 计算斜率和截距
        slope, intercept = np.polyfit(x, y, 1)

        # 预测未来值
        future_x = np.array(range(len(historical_data), len(historical_data) + future_days))
        predicted = slope * future_x + intercept

        # 确保预测值非负
        predicted = np.maximum(predicted, 0)

        # 趋势判断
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
            "confidence": 0.7,  # 简单置信度
        }

    def detect_quality_degradation(self, recent_scores: list[float], threshold: float = 0.1) -> dict[str, Any]:
        """
        检测质量下降

        Args:
            recent_scores: 最近的分数列表
            threshold: 下降阈值

        Returns:
            检测结果
        """
        if len(recent_scores) < 2:
            return {"is_degrading": False, "degradation_rate": 0.0, "alert_level": "info"}

        # 计算平均分数变化
        first_half_avg = sum(recent_scores[: len(recent_scores) // 2]) / (len(recent_scores) // 2)
        second_half_avg = sum(recent_scores[len(recent_scores) // 2 :]) / (len(recent_scores) - len(recent_scores) // 2)

        degradation = (first_half_avg - second_half_avg) / first_half_avg if first_half_avg > 0 else 0

        alert_level = ("critical" if degradation > 0.2 else "warning") if degradation > threshold else "info"

        return {
            "is_degrading": degradation > threshold,
            "degradation_rate": round(degradation * 100, 2),
            "alert_level": alert_level,
            "recent_avg": round(sum(recent_scores) / len(recent_scores), 2),
        }


class PersonalQualityReport:
    """
    个人质量报告生成器
    """

    def __init__(self):
        """初始化"""
        self.db = DatabaseFactory.create_database()
        self.analytics = QualityAnalyticsService()

    def generate_weekly_report(self, user_id: int, username: str) -> dict[str, Any]:
        """
        生成周报

        Args:
            user_id: 用户ID
            username: 用户名

        Returns:
            周报数据
        """
        try:
            # 获取用户的审查记录
            df, _ = self.db.get_mr_review_logs(authors=[username], limit=1000)

            if df.empty:
                return {
                    "user_id": user_id,
                    "username": username,
                    "period": "last_7_days",
                    "summary": {"total_commits": 0, "total_reviews": 0, "avg_quality_score": 100},
                    "top_issues": [],
                    "improvement_suggestions": [],
                }

            # 统计摘要
            total_commits = len(df)
            avg_score = df["score"].mean() if "score" in df.columns else 100

            # 获取问题数据
            issues_df, _ = self.db.get_review_issues(limit=100)

            # 统计问题类型
            top_issues = []
            if not issues_df.empty:
                by_type = issues_df["issue_type"].value_counts().head(5).to_dict()
                for issue_type, count in by_type.items():
                    top_issues.append({"type": issue_type, "count": count})

            # 改进建议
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

    def _generate_suggestions(self, avg_score: float, top_issues: list[dict]) -> list[dict[str, Any]]:
        """生成改进建议"""
        suggestions = []

        # 基于分数的建议
        if avg_score < 70:
            suggestions.append(
                {"type": "quality", "priority": "high", "suggestion": "代码质量评分较低,建议加强代码审查和单元测试"}
            )

        # 基于问题类型的建议
        issue_types = [issue["type"] for issue in top_issues]

        if "security" in issue_types:
            suggestions.append(
                {
                    "type": "security",
                    "priority": "critical",
                    "suggestion": "发现安全问题,建议学习OWASP Top 10安全最佳实践",
                }
            )

        if "performance" in issue_types:
            suggestions.append(
                {
                    "type": "performance",
                    "priority": "medium",
                    "suggestion": "存在性能问题,建议关注数据库查询优化和缓存使用",
                }
            )

        if "code_smell" in issue_types:
            suggestions.append(
                {"type": "code_smell", "priority": "low", "suggestion": "存在代码异味,建议重构重复代码和过长函数"}
            )

        return suggestions
