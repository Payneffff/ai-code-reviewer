from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import time


class IssueSeverity(Enum):
    """问题严重程度"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueType(Enum):
    """问题类型"""
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    CODE_SMELL = "code_smell"
    BEST_PRACTICE = "best_practice"


@dataclass
class IssueEntity:
    """问题实体"""
    review_log_id: int
    issue_type: str
    severity: str
    title: str
    description: Optional[str] = None
    rule_id: Optional[str] = None
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    suggestion: Optional[str] = None
    confidence: Optional[float] = None
    is_false_positive: bool = False
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典

        Returns:
            Dict[str, Any]: 实体字典
        """
        return {
            "review_log_id": self.review_log_id,
            "issue_type": self.issue_type,
            "severity": self.severity,
            "rule_id": self.rule_id,
            "title": self.title,
            "description": self.description,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "suggestion": self.suggestion,
            "confidence": self.confidence,
            "is_false_positive": self.is_false_positive,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


@dataclass
class FalsePositiveRuleEntity:
    """误报规则实体"""
    project_id: Optional[int]
    rule_id: str
    file_pattern: Optional[str] = None
    line_pattern: Optional[str] = None
    created_by: Optional[int] = None
    id: Optional[int] = None
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典

        Returns:
            Dict[str, Any]: 实体字典
        """
        return {
            "id": self.id,
            "project_id": self.project_id,
            "rule_id": self.rule_id,
            "file_pattern": self.file_pattern,
            "line_pattern": self.line_pattern,
            "created_by": self.created_by,
            "created_at": self.created_at
        }
