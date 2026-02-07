"""
质量分析服务
Phase 3 - 数据洞察与质量分析

提供代码质量分析、团队效能洞察、趋势预测等功能
"""

import time
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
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

    def get_quality_summary(self, project_id: Optional[int] = None, days: int = 30) -> Dict[str, Any]:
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
            df, total = self.db.get_review_issues(limit=10000)

            if total == 0:
                return self._empty_quality_summary()

            # 按类型统计
            by_type = df["issue_type"].value_counts().to_dict()

            # 按严重程度统计
            by_severity = df["severity"].value_counts().to_dict()

            # 计算质量评分 (0-100)
            quality_score = self._calculate_quality_score(df)

            # 误报率
            false_positive_rate = df[df["is_false_positive"] == True].shape[0] / total if total > 0 else 0

            return {
                "total_issues": int(total),
                "by_type": by_type,
                "by_severity": by_severity,
                "quality_score": quality_score,
                "false_positive_rate": round(false_positive_rate * 100, 2),
                "period_days": days
            }

        except Exception as e:
            logger.error(f"获取质量摘要失败: {e}")
            return self._empty_quality_summary()

    def _empty_quality_summary(self) -> Dict[str, Any]:
        """返回空的质量摘要"""
        return {
            "total_issues": 0,
            "by_type": {},
            "by_severity": {},
            "quality_score": 100,
            "false_positive_rate": 0.0,
            "period_days": 30
        }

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

        severity_weights = {
            "critical": -20,
            "high": -10,
            "medium": -5,
            "low": -2,
            "info": 0
        }

        for severity, weight in severity_weights.items():
            count = df[df["severity"] == severity].shape[0]
            score += count * weight

        return max(0, min(100, score))

    def get_team_metrics(self, days: int = 30) -> List[Dict[str, Any]]:
        """
        获取团队效能指标

        Args:
            days: 统计天数

        Returns:
            团队成员指标列表
        """
        try:
            # 获取审查记录
            df_mr, _ = self.db.get_mr_review_logs(limit=10000)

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

                metrics.append({
                    "author": author,
                    "commit_count": int(commit_count),
                    "avg_score": round(float(avg_score), 2),
                    "total_additions": int(total_additions),
                    "total_deletions": int(total_deletions),
                    "total_changes": int(total_additions + total_deletions)
                })

            # 按提交次数排序
            metrics.sort(key=lambda x: x["commit_count"], reverse=True)

            return metrics

        except Exception as e:
            logger.error(f"获取团队指标失败: {e}")
            return []

    def get_trend_data(self, project_id: Optional[int] = None, days: int = 90) -> Dict[str, Any]:
        """
        获取趋势数据

        Args:
            project_id: 项目ID
            days: 统计天数

        Returns:
            趋势数据
        """
        try:
            # 获取审查记录
            df_mr, _ = self.db.get_mr_review_logs(limit=10000)

            if df_mr.empty:
                return {
                    "dates": [],
                    "counts": [],
                    "avg_scores": []
                }

            # 按日期聚合
            df_mr["date"] = pd.to_datetime(df_mr["updated_at"], unit="s")
            df_mr = df_mr[df_mr["date"] > (datetime.now() - timedelta(days=days))]

            daily_stats = df_mr.groupby(df_mr["date"].dt.date).agg({
                "id": "count",
                "score": "mean"
            }).reset_index()

            daily_stats.columns = ["date", "count", "avg_score"]

            return {
                "dates": [str(d) for d in daily_stats["date"].tolist()],
                "counts": daily_stats["count"].tolist(),
                "avg_scores": [round(float(s), 2) for s in daily_stats["avg_score"].tolist()]
            }

        except Exception as e:
            logger.error(f"获取趋势数据失败: {e}")
            return {
                "dates": [],
                "counts": [],
                "avg_scores": []
            }


class TrendPredictor:
    """
    趋势预测器

    使用简单线性回归预测未来趋势
    """

    def __init__(self):
        """初始化预测器"""
        pass

    def predict_bug_trend(self, historical_data: List[int], future_days: int = 30) -> Dict[str, Any]:
        """
        预测Bug数量趋势

        Args:
            historical_data: 历史数据列表
            future_days: 预测天数

        Returns:
            预测结果
        """
        if len(historical_data) < 3:
            return {
                "predicted": [],
                "trend": "insufficient_data",
                "confidence": 0.0
            }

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
            "confidence": 0.7  # 简单置信度
        }

    def detect_quality_degradation(self, recent_scores: List[float], threshold: float = 0.1) -> Dict[str, Any]:
        """
        检测质量下降

        Args:
            recent_scores: 最近的分数列表
            threshold: 下降阈值

        Returns:
            检测结果
        """
        if len(recent_scores) < 2:
            return {
                "is_degrading": False,
                "degradation_rate": 0.0,
                "alert_level": "info"
            }

        # 计算平均分数变化
        first_half_avg = sum(recent_scores[:len(recent_scores)//2]) / (len(recent_scores)//2)
        second_half_avg = sum(recent_scores[len(recent_scores)//2:]) / (len(recent_scores) - len(recent_scores)//2)

        degradation = (first_half_avg - second_half_avg) / first_half_avg if first_half_avg > 0 else 0

        if degradation > threshold:
            alert_level = "critical" if degradation > 0.2 else "warning"
        else:
            alert_level = "info"

        return {
            "is_degrading": degradation > threshold,
            "degradation_rate": round(degradation * 100, 2),
            "alert_level": alert_level,
            "recent_avg": round(sum(recent_scores) / len(recent_scores), 2)
        }


class PersonalQualityReport:
    """
    个人质量报告生成器
    """

    def __init__(self):
        """初始化"""
        self.db = DatabaseFactory.create_database()
        self.analytics = QualityAnalyticsService()

    def generate_weekly_report(self, user_id: int, username: str) -> Dict[str, Any]:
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
                    "summary": {
                        "total_commits": 0,
                        "total_reviews": 0,
                        "avg_quality_score": 100
                    },
                    "top_issues": [],
                    "improvement_suggestions": []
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
                    top_issues.append({
                        "type": issue_type,
                        "count": count
                    })

            # 改进建议
            suggestions = self._generate_suggestions(avg_score, top_issues)

            return {
                "user_id": user_id,
                "username": username,
                "period": "last_7_days",
                "summary": {
                    "total_commits": int(total_commits),
                    "total_reviews": int(total_commits),
                    "avg_quality_score": round(float(avg_score), 2)
                },
                "top_issues": top_issues,
                "improvement_suggestions": suggestions
            }

        except Exception as e:
            logger.error(f"生成周报失败: {e}")
            return {
                "user_id": user_id,
                "username": username,
                "error": str(e)
            }

    def _generate_suggestions(self, avg_score: float, top_issues: List[Dict]) -> List[Dict[str, Any]]:
        """生成改进建议"""
        suggestions = []

        # 基于分数的建议
        if avg_score < 70:
            suggestions.append({
                "type": "quality",
                "priority": "high",
                "suggestion": "代码质量评分较低,建议加强代码审查和单元测试"
            })

        # 基于问题类型的建议
        issue_types = [issue["type"] for issue in top_issues]

        if "security" in issue_types:
            suggestions.append({
                "type": "security",
                "priority": "critical",
                "suggestion": "发现安全问题,建议学习OWASP Top 10安全最佳实践"
            })

        if "performance" in issue_types:
            suggestions.append({
                "type": "performance",
                "priority": "medium",
                "suggestion": "存在性能问题,建议关注数据库查询优化和缓存使用"
            })

        if "code_smell" in issue_types:
            suggestions.append({
                "type": "code_smell",
                "priority": "low",
                "suggestion": "存在代码异味,建议重构重复代码和过长函数"
            })

        return suggestions
