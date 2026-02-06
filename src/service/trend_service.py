"""
审查趋势分析服务

提供代码审查趋势统计和分析功能
"""

import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime, timedelta, timezone
from src.service.review_service import ReviewService
from src.utils.log import logger


class TrendService:
    """审查趋势分析服务"""

    def __init__(self):
        self.review_service = ReviewService()

    def get_review_trends(
        self,
        project_names: Optional[List[str]] = None,
        days: int = 30,
        interval: str = 'daily'
    ) -> Dict:
        """
        获取审查趋势数据

        Args:
            project_names: 项目名称列表（可选）
            days: 统计天数（默认 30 天）
            interval: 时间间隔 ('daily', 'weekly')

        Returns:
            dict: 趋势数据
        """
        try:
            # 计算时间范围
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now() - timedelta(days=days)).timestamp())

            # 获取 MR 和 Push 审查记录
            mr_df, mr_total = self.review_service.get_mr_review_logs(
                project_names=project_names,
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=10000,
                offset=0
            )

            push_df, push_total = self.review_service.get_push_review_logs(
                project_names=project_names,
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=10000,
                offset=0
            )

            # 合并数据
            all_records = []

            if not mr_df.empty:
                mr_df['review_type'] = 'mr'
                all_records.append(mr_df)

            if not push_df.empty:
                push_df['review_type'] = 'push'
                all_records.append(push_df)

            if not all_records:
                return self._empty_trend_data(days, interval)

            combined_df = pd.concat(all_records, ignore_index=True)

            # 按时间分组统计
            if interval == 'daily':
                combined_df['date'] = pd.to_datetime(combined_df['updated_at'], unit='s').dt.date
                groupby_col = 'date'
            else:  # weekly
                combined_df['week'] = pd.to_datetime(combined_df['updated_at'], unit='s').dt.to_period('W')
                groupby_col = 'week'

            # 统计指标
            trend_data = combined_df.groupby(groupby_col).agg({
                'score': ['mean', 'count', 'min', 'max'],
                'additions': 'sum',
                'deletions': 'sum'
            }).reset_index()

            # 重命名列
            trend_data.columns = [
                'period', 'avg_score', 'review_count', 'min_score', 'max_score',
                'total_additions', 'total_deletions'
            ]

            # 按类型分组
            type_stats = combined_df.groupby([groupby_col, 'review_type']).agg({
                'score': 'mean',
                'project_name': 'count'
            }).reset_index()
            type_stats.columns = ['period', 'review_type', 'avg_score', 'count']

            return {
                'interval': interval,
                'days': days,
                'total_reviews': len(combined_df),
                'trend_data': trend_data.to_dict(orient='records'),
                'type_stats': type_stats.to_dict(orient='records'),
                'overall_avg_score': float(combined_df['score'].mean()) if not combined_df.empty else 0,
                'total_additions': int(combined_df['additions'].sum()),
                'total_deletions': int(combined_df['deletions'].sum())
            }

        except Exception as e:
            logger.error(f"Error getting review trends: {e}")
            return self._empty_trend_data(days, interval)

    def _empty_trend_data(self, days: int, interval: str) -> Dict:
        """返回空的趋势数据"""
        return {
            'interval': interval,
            'days': days,
            'total_reviews': 0,
            'trend_data': [],
            'type_stats': [],
            'overall_avg_score': 0,
            'total_additions': 0,
            'total_deletions': 0
        }

    def get_project_quality_summary(
        self,
        project_name: str,
        days: int = 30
    ) -> Dict:
        """
        获取项目质量摘要

        Args:
            project_name: 项目名称
            days: 统计天数

        Returns:
            dict: 质量摘要数据
        """
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now() - timedelta(days=days)).timestamp())

            # 获取 MR 审查记录
            mr_df, _ = self.review_service.get_mr_review_logs(
                project_names=[project_name],
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=10000,
                offset=0
            )

            # 获取 Push 审查记录
            push_df, _ = self.review_service.get_push_review_logs(
                project_names=[project_name],
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=10000,
                offset=0
            )

            all_records = []
            if not mr_df.empty:
                mr_df['review_type'] = 'mr'
                all_records.append(mr_df)
            if not push_df.empty:
                push_df['review_type'] = 'push'
                all_records.append(push_df)

            if not all_records:
                return {
                    'project_name': project_name,
                    'total_reviews': 0,
                    'avg_score': 0,
                    'quality_trend': 'stable',
                    'top_contributors': [],
                    'recent_activity': []
                }

            combined_df = pd.concat(all_records, ignore_index=True)

            # 计算平均分
            avg_score = float(combined_df['score'].mean())

            # 判断质量趋势
            if len(combined_df) >= 2:
                recent_scores = combined_df.nlargest(10, 'updated_at')['score'].mean()
                older_scores = combined_df.nsmallest(max(1, len(combined_df) - 10), 'updated_at')['score'].mean()
                if recent_scores > older_scores + 5:
                    quality_trend = 'improving'
                elif recent_scores < older_scores - 5:
                    quality_trend = 'declining'
                else:
                    quality_trend = 'stable'
            else:
                quality_trend = 'stable'

            # 顶级贡献者
            contributors = combined_df.groupby('author').agg({
                'score': 'mean',
                'project_name': 'count'
            }).nlargest(5, 'project_name')
            top_contributors = [
                {
                    'author': author,
                    'avg_score': float(row['score']),
                    'review_count': int(row['project_name'])
                }
                for author, row in contributors.iterrows()
            ]

            # 最近活动
            recent_df = combined_df.nlargest(5, 'updated_at')
            recent_activity = []
            for _, row in recent_df.iterrows():
                recent_activity.append({
                    'type': row['review_type'],
                    'author': row['author'] if 'author' in row else row.get('author', 'Unknown'),
                    'score': float(row['score']),
                    'updated_at': datetime.fromtimestamp(row['updated_at'], tz=timezone.utc).strftime('%Y-%m-%d %H:%M')
                })

            return {
                'project_name': project_name,
                'total_reviews': len(combined_df),
                'avg_score': avg_score,
                'quality_trend': quality_trend,
                'top_contributors': top_contributors,
                'recent_activity': recent_activity
            }

        except Exception as e:
            logger.error(f"Error getting project quality summary: {e}")
            return {
                'project_name': project_name,
                'error': str(e)
            }

    def get_author_performance(
        self,
        author: str,
        days: int = 30
    ) -> Dict:
        """
        获取作者绩效统计

        Args:
            author: 作者名称
            days: 统计天数

        Returns:
            dict: 作者绩效数据
        """
        try:
            end_time = int(datetime.now(timezone.utc).timestamp())
            start_time = int((datetime.now() - timedelta(days=days)).timestamp())

            # 获取 MR 审查记录
            mr_df, _ = self.review_service.get_mr_review_logs(
                authors=[author],
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=10000,
                offset=0
            )

            # 获取 Push 审查记录
            push_df, _ = self.review_service.get_push_review_logs(
                authors=[author],
                updated_at_gte=start_time,
                updated_at_lte=end_time,
                limit=10000,
                offset=0
            )

            all_records = []
            if not mr_df.empty:
                all_records.append(mr_df)
            if not push_df.empty:
                all_records.append(push_df)

            if not all_records:
                return {
                    'author': author,
                    'total_reviews': 0,
                    'avg_score': 0,
                    'total_additions': 0,
                    'total_deletions': 0,
                    'projects': []
                }

            combined_df = pd.concat(all_records, ignore_index=True)

            # 按项目统计
            project_stats = combined_df.groupby('project_name').agg({
                'score': ['mean', 'count'],
                'additions': 'sum',
                'deletions': 'sum'
            }).reset_index()
            project_stats.columns = ['project_name', 'avg_score', 'review_count', 'additions', 'deletions']

            return {
                'author': author,
                'total_reviews': len(combined_df),
                'avg_score': float(combined_df['score'].mean()),
                'total_additions': int(combined_df['additions'].sum()),
                'total_deletions': int(combined_df['deletions'].sum()),
                'projects': project_stats.to_dict(orient='records')
            }

        except Exception as e:
            logger.error(f"Error getting author performance: {e}")
            return {
                'author': author,
                'error': str(e)
            }
