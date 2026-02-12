import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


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
    description: str | None = None
    rule_id: str | None = None
    file_path: str | None = None
    line_number: int | None = None
    suggestion: str | None = None
    confidence: float | None = None
    is_false_positive: bool = False
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> dict[str, Any]:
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
            "updated_at": self.updated_at,
        }


@dataclass
class FalsePositiveRuleEntity:
    """误报规则实体"""

    project_id: int | None
    rule_id: str
    file_pattern: str | None = None
    line_pattern: str | None = None
    created_by: int | None = None
    id: int | None = None
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> dict[str, Any]:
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
            "created_at": self.created_at,
        }
