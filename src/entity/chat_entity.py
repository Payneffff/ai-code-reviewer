"""
聊天审查实体定义
Chat Review Entity Definitions
"""

from dataclasses import dataclass, field


@dataclass
class ChatSessionEntity:
    """会话实体"""

    session_id: str
    project_id: int
    user_id: str
    branch: str | None = None
    title: str | None = None
    message_count: int = 0
    created_at: int = 0
    updated_at: int | None = None
    is_deleted: bool = False  # 软删除标记
    tags: list = field(default_factory=list)  # 标签列表


@dataclass
class ChatMessageEntity:
    """消息实体"""

    id: int
    session_id: str
    role: str  # 'user' or 'assistant'
    content: str
    created_at: int
    is_deleted: bool = False  # 软删除标记


@dataclass
class SearchQueryEntity:
    """搜索查询实体"""

    keyword: str
    limit: int = 20
    offset: int = 0

    def __post_init__(self):
        self.limit = min(max(1, self.limit), 100)
        self.offset = max(0, self.offset)
