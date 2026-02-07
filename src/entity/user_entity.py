"""
用户相关实体定义
User related entity definitions
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class UserEntity:
    """用户实体 / User Entity"""

    username: str                      # GitLab 用户名（唯一）
    password_hash: str                 # 密码哈希（bcrypt）
    full_name: Optional[str] = None    # 全名
    email: Optional[str] = None        # 邮箱
    avatar_url: Optional[str] = None   # 头像 URL
    role: str = "user"                 # 角色：admin/user
    is_active: bool = True             # 是否启用
    created_at: int = 0                # 创建时间戳
    updated_at: int = 0                # 更新时间戳
    last_login_at: Optional[int] = None  # 最后登录时间
    id: Optional[int] = None           # 数据库 ID（插入后生成）


@dataclass
class ProjectMemberEntity:
    """项目成员实体 / Project Member Entity"""

    project_id: int                    # 项目 ID
    user_id: int                       # 用户 ID
    username: str                      # 用户名（冗余，便于查询）
    access_level: int = 30             # GitLab 权限级别（10/30/40/50）
    source: str = "commit"             # 来源：commit/gitlab/manual
    synced_at: int = 0                 # 同步时间戳
    id: Optional[int] = None           # 数据库 ID（插入后生成）
