from typing import Optional, List, Dict


class ProjectEntity:
    """项目实体类"""

    def __init__(
        self,
        id: Optional[int] = None,
        name: str = "",
        url: str = "",
        description: str = "",
        avatar_url: str = "",
        namespace: str = "",
        created_at: int = 0,
        updated_at: int = 0,
        last_activity_at: int = 0,
        repository_url: str = "",
        default_branch: str = "",
        developers: List[str] = None,
        stats: Dict = None,
        gitlab_project_id: Optional[int] = None,
        language: Optional[str] = None,
        architecture: Optional[str] = None,
        custom_system_prompt: Optional[str] = None,
        custom_user_prompt: Optional[str] = None,
        use_custom_prompt: bool = False
    ):
        self.id = id
        self.name = name
        self.url = url
        self.description = description
        self.avatar_url = avatar_url
        self.namespace = namespace
        self.created_at = created_at
        self.updated_at = updated_at
        self.last_activity_at = last_activity_at
        self.repository_url = repository_url
        self.default_branch = default_branch
        self.developers = developers or []
        self.stats = stats or {}
        self.gitlab_project_id = gitlab_project_id
        self.language = language  # 项目主要编程语言
        self.architecture = architecture  # 项目架构类型（如 monolith, microservice 等）
        self.custom_system_prompt = custom_system_prompt  # 项目自定义 System Prompt
        self.custom_user_prompt = custom_user_prompt  # 项目自定义 User Prompt
        self.use_custom_prompt = use_custom_prompt  # 是否启用自定义提示词

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'description': self.description,
            'avatar_url': self.avatar_url,
            'namespace': self.namespace,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'last_activity_at': self.last_activity_at,
            'repository_url': self.repository_url,
            'default_branch': self.default_branch,
            'developers': self.developers,
            'stats': self.stats,
            'gitlab_project_id': self.gitlab_project_id,
            'language': self.language,
            'architecture': self.architecture,
            'custom_system_prompt': self.custom_system_prompt,
            'custom_user_prompt': self.custom_user_prompt,
            'use_custom_prompt': self.use_custom_prompt
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'ProjectEntity':
        """从字典创建实例"""
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            url=data.get('url', ''),
            description=data.get('description', ''),
            avatar_url=data.get('avatar_url', ''),
            namespace=data.get('namespace', ''),
            created_at=data.get('created_at', 0),
            updated_at=data.get('updated_at', 0),
            last_activity_at=data.get('last_activity_at', 0),
            repository_url=data.get('repository_url', ''),
            default_branch=data.get('default_branch', ''),
            developers=data.get('developers', []),
            stats=data.get('stats', {}),
            gitlab_project_id=data.get('gitlab_project_id'),
            language=data.get('language'),
            architecture=data.get('architecture'),
            custom_system_prompt=data.get('custom_system_prompt'),
            custom_user_prompt=data.get('custom_user_prompt'),
            use_custom_prompt=bool(data.get('use_custom_prompt', False))
        )
