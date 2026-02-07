"""
报告实体定义

用于报告记录的数据验证和类型提示
"""
from typing import Optional, Dict, Any
from datetime import datetime


class ReportEntity:
    """报告记录实体"""

    def __init__(
        self,
        id: Optional[int],
        report_type: str,           # daily/weekly/monthly
        report_title: str,
        report_content: str,         # Markdown 内容
        start_time: int,             # 统计开始时间戳
        end_time: int,               # 统计结束时间戳
        generated_at: int,           # 生成时间戳
        summary: Optional[str] = None,  # 统计摘要 JSON
        file_path: Optional[str] = None,  # 导出文件路径
        status: str = 'completed'    # completed/failed
    ):
        self.id = id
        self.report_type = report_type
        self.report_title = report_title
        self.report_content = report_content
        self.start_time = start_time
        self.end_time = end_time
        self.generated_at = generated_at
        self.summary = summary
        self.file_path = file_path
        self.status = status

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'report_type': self.report_type,
            'report_title': self.report_title,
            'report_content': self.report_content,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'generated_at': self.generated_at,
            'summary': self.summary,
            'file_path': self.file_path,
            'status': self.status
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ReportEntity':
        """从字典创建实例"""
        return cls(
            id=data.get('id'),
            report_type=data['report_type'],
            report_title=data['report_title'],
            report_content=data['report_content'],
            start_time=data['start_time'],
            end_time=data['end_time'],
            generated_at=data['generated_at'],
            summary=data.get('summary'),
            file_path=data.get('file_path'),
            status=data.get('status', 'completed')
        )

    @classmethod
    def from_db_row(cls, row: Dict[str, Any]) -> 'ReportEntity':
        """从数据库行创建实例"""
        return cls(
            id=row['id'],
            report_type=row['report_type'],
            report_title=row['report_title'],
            report_content=row['report_content'],
            start_time=row['start_time'],
            end_time=row['end_time'],
            generated_at=row['generated_at'],
            summary=row.get('summary'),
            file_path=row.get('file_path'),
            status=row.get('status', 'completed')
        )


class ReportConfig:
    """报告配置类"""

    # 报告类型定义
    TYPE_DAILY = 'daily'
    TYPE_WEEKLY = 'weekly'
    TYPE_MONTHLY = 'monthly'

    # 报告类型映射（中文显示）
    TYPE_LABELS = {
        TYPE_DAILY: '日报',
        TYPE_WEEKLY: '周报',
        TYPE_MONTHLY: '月报'
    }

    # 数据来源类型
    DATA_SOURCE_MR = 'mr'
    DATA_SOURCE_PUSH = 'push'
    DATA_SOURCE_ISSUES = 'issues'
    DATA_SOURCE_QUALITY = 'quality'

    # 数据来源映射（中文显示）
    DATA_SOURCE_LABELS = {
        DATA_SOURCE_MR: 'MR/PR 审查',
        DATA_SOURCE_PUSH: 'Push 提交',
        DATA_SOURCE_ISSUES: '问题统计',
        DATA_SOURCE_QUALITY: '质量指标'
    }

    @staticmethod
    def get_type_label(report_type: str) -> str:
        """获取报告类型的中文名称"""
        return ReportConfig.TYPE_LABELS.get(report_type, report_type)

    @staticmethod
    def is_valid_type(report_type: str) -> bool:
        """验证报告类型是否有效"""
        return report_type in ReportConfig.TYPE_LABELS
