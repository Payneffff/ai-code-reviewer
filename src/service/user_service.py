"""
用户服务层
User service layer
"""
import bcrypt
import re
import secrets
import string
import time
from typing import Optional, List, Dict, Tuple
import requests

from src.database.factory import DatabaseFactory
from src.entity.user_entity import UserEntity, ProjectMemberEntity
from src.utils.log import logger


class UserService:
    """用户服务 / User Service"""

    # 默认密码（用于自动注册）
    DEFAULT_PASSWORD = "123456"

    # 密码策略配置
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    RESET_PASSWORD_LENGTH = 12

    def __init__(self):
        """初始化用户服务"""
        self.db = DatabaseFactory.create_database()
        self.gitlab_token = None  # 延迟加载

    def _get_gitlab_token(self) -> Optional[str]:
        """获取 GitLab Token"""
        if self.gitlab_token is None:
            import os
            self.gitlab_token = os.environ.get("GITLAB_ACCESS_TOKEN")
        return self.gitlab_token

    def generate_reset_password(self, length: int = None) -> str:
        """
        生成安全的随机密码
        Generate secure random password

        Args:
            length: 密码长度，默认使用 RESET_PASSWORD_LENGTH

        Returns:
            str: 随机密码
        """
        if length is None:
            length = self.RESET_PASSWORD_LENGTH

        # 确保密码包含大写字母、小写字母、数字和特殊字符
        alphabet = (
            string.ascii_letters +  # 大小写字母
            string.digits +         # 数字
            "!@#$%^&*"              # 特殊字符
        )

        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        return password

    def validate_username(self, username: str) -> bool:
        """
        验证用户名格式
        Validate username format

        Args:
            username: 用户名

        Returns:
            bool: 是否有效
        """
        if not username:
            return False

        # 长度限制
        if len(username) > 100 or len(username) < 1:
            logger.warning(f"Invalid username length: {len(username)}")
            return False

        # 格式验证：只允许字母、数字、下划线、连字符、点号
        if not re.match(r'^[a-zA-Z0-9_.-]+$', username):
            logger.warning(f"Invalid username format: {username}")
            return False

        return True

    def validate_password_strength(self, password: str) -> Tuple[bool, str]:
        """
        验证密码强度
        Validate password strength

        Args:
            password: 密码

        Returns:
            Tuple[bool, str]: (是否有效, 错误消息)
        """
        # 长度检查
        if len(password) < self.MIN_PASSWORD_LENGTH:
            return False, f"密码至少需要{self.MIN_PASSWORD_LENGTH}个字符"

        if len(password) > self.MAX_PASSWORD_LENGTH:
            return False, f"密码不能超过{self.MAX_PASSWORD_LENGTH}个字符"

        # 复杂度检查
        has_upper = re.search(r'[A-Z]', password)
        has_lower = re.search(r'[a-z]', password)
        has_digit = re.search(r'\d', password)
        has_special = re.search(r'[!@#$%^&*(),.?":{}|<>]', password)

        complexity_score = sum([bool(has_upper), bool(has_lower), bool(has_digit), bool(has_special)])

        if complexity_score < 3:
            return False, "密码必须包含大写字母、小写字母、数字和特殊符号中的至少3种"

        return True, "密码强度符合要求"

    def hash_password(self, password: str) -> str:
        """
        对密码进行哈希
        Hash password using bcrypt

        Args:
            password: 明文密码

        Returns:
            str: 密码哈希值
        """
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def verify_password(self, password: str, password_hash: str) -> bool:
        """
        验证密码
        Verify password

        Args:
            password: 明文密码
            password_hash: 密码哈希值

        Returns:
            bool: 是否匹配
        """
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception:
            return False

    def auto_register_from_commit(
        self,
        commit_data: dict,
        project_id: int,
        gitlab_url: Optional[str] = None
    ) -> Optional[int]:
        """
        从提交记录自动注册用户并关联项目
        Auto-register user from commit and associate with project

        Args:
            commit_data: 提交数据
            project_id: 项目 ID
            gitlab_url: GitLab URL（可选，用于同步成员权限）

        Returns:
            Optional[int]: 用户 ID，失败返回 None
        """
        try:
            # 提取用户信息（优先使用 username）
            username = (
                commit_data.get('author', {}).get('username') or
                commit_data.get('author_username')
            )

            # 验证用户名
            if not username or not self.validate_username(username):
                logger.warning(f"Invalid or missing username in commit data")
                return None

            # 检查用户是否存在
            user = self.db.get_user_by_username(username)

            if user:
                user_id = user['id']
                logger.debug(f"User already exists: {username} (ID: {user_id})")
            else:
                # 创建新用户
                user_entity = UserEntity(
                    username=username,
                    password_hash=self.hash_password(self.DEFAULT_PASSWORD),
                    full_name=commit_data.get('author', {}).get('name'),
                    email=commit_data.get('author', {}).get('email'),
                    role='user',
                    is_active=True
                )
                user_id = self.db.create_user(user_entity)
                logger.info(f"Auto-registered new user: {username} (ID: {user_id})")

            # 关联项目
            member = ProjectMemberEntity(
                project_id=project_id,
                user_id=user_id,
                username=username,
                access_level=30,  # 默认 Developer 权限
                source='commit'
            )
            self.db.add_project_member(member)

            # 如果提供了 GitLab URL，异步同步真实权限
            if gitlab_url and self._get_gitlab_token():
                self._sync_gitlab_member_access(project_id, gitlab_url, username, user_id)

            return user_id

        except Exception as e:
            logger.error(f"Error auto-registering user from commit: {e}")
            return None

    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """
        验证用户凭据
        Authenticate user with username and password

        Args:
            username: 用户名
            password: 密码

        Returns:
            Optional[Dict]: 用户信息，验证失败返回 None
        """
        try:
            user = self.db.get_user_by_username(username)

            if not user:
                logger.warning(f"User not found: {username}")
                return None

            if not user.get('is_active'):
                logger.warning(f"User is disabled: {username}")
                return None

            if not self.verify_password(password, user['password_hash']):
                logger.warning(f"Invalid password for user: {username}")
                return None

            # 更新最后登录时间
            self.db.update_user_login_time(user['id'])

            logger.info(f"User authenticated: {username}")
            return user

        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            return None

    def change_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str
    ) -> Tuple[bool, str]:
        """
        修改用户密码
        Change user password

        Args:
            user_id: 用户 ID
            old_password: 旧密码
            new_password: 新密码

        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        try:
            user = self.db.get_user_by_id(user_id)

            if not user:
                return False, "用户不存在"

            if not self.verify_password(old_password, user['password_hash']):
                return False, "旧密码错误"

            # 验证新密码强度
            is_valid, message = self.validate_password_strength(new_password)
            if not is_valid:
                return False, message

            new_password_hash = self.hash_password(new_password)
            success = self.db.update_user_password(user_id, new_password_hash)

            if success:
                logger.info(f"Password changed for user ID: {user_id}")
                return True, "密码修改成功"
            else:
                return False, "密码修改失败"

        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return False, "密码修改失败"

    def reset_password(self, user_id: int) -> Tuple[bool, str]:
        """
        重置用户密码为随机安全密码
        Reset user password to secure random password

        Args:
            user_id: 用户 ID

        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        try:
            # 生成安全的随机密码
            new_password = self.generate_reset_password()
            password_hash = self.hash_password(new_password)
            success = self.db.update_user_password(user_id, password_hash)

            if success:
                logger.info(f"Password reset for user ID: {user_id}")
                return True, f"密码已重置为：{new_password}"
            else:
                return False, "密码重置失败"

        except Exception as e:
            logger.error(f"Error resetting password: {e}")
            return False, "密码重置失败"

    def toggle_user_active(self, user_id: int, is_active: bool) -> Tuple[bool, str]:
        """
        切换用户启用状态
        Toggle user active status

        Args:
            user_id: 用户 ID
            is_active: 是否启用

        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        try:
            success = self.db.toggle_user_active(user_id, is_active)

            if success:
                status = "启用" if is_active else "禁用"
                logger.info(f"User {user_id} {status}")
                return True, f"用户已{status}"
            else:
                return False, "操作失败"

        except Exception as e:
            logger.error(f"Error toggling user active status: {e}")
            return False, "操作失败"

    def get_accessible_projects(self, user_id: int, role: str) -> List[Dict]:
        """
        获取用户可访问的项目列表
        Get accessible projects for user

        Args:
            user_id: 用户 ID
            role: 用户角色

        Returns:
            List[Dict]: 项目列表
        """
        try:
            return self.db.get_user_projects(user_id)
        except Exception as e:
            logger.error(f"Error getting accessible projects: {e}")
            return []

    def check_project_access(self, user_id: int, project_id: int, role: str) -> bool:
        """
        检查用户是否有权限访问项目
        Check if user has access to project

        Args:
            user_id: 用户 ID
            project_id: 项目 ID
            role: 用户角色

        Returns:
            bool: 是否有权限
        """
        try:
            # 管理员可以访问所有项目
            if role == 'admin':
                return True

            # 普通用户检查项目成员关系
            return self.db.check_project_membership(user_id, project_id)

        except Exception as e:
            logger.error(f"Error checking project access: {e}")
            return False

    def get_accessible_project_ids(self, user_id: int, role: str) -> List[int]:
        """
        获取用户可访问的项目 ID 列表
        Get accessible project IDs for user

        Args:
            user_id: 用户 ID
            role: 用户角色

        Returns:
            List[int]: 可访问的项目 ID 列表
        """
        try:
            return self.db.get_accessible_project_ids(user_id, role)
        except Exception as e:
            logger.error(f"Error getting accessible project IDs: {e}")
            return []

    def _sync_gitlab_member_access(
        self,
        project_id: int,
        gitlab_url: str,
        username: str,
        user_id: int
    ) -> bool:
        """
        同步 GitLab 项目成员权限
        Sync GitLab project member access level

        Args:
            project_id: 项目 ID
            gitlab_url: GitLab URL
            username: GitLab 用户名
            user_id: 用户 ID

        Returns:
            bool: 是否同步成功
        """
        try:
            token = self._get_gitlab_token()
            if not token:
                return False

            # 调用 GitLab API 获取项目成员
            # 注意：这里需要 project 的 GitLab ID，不是本地数据库 ID
            # 简化实现，实际需要根据 project_id 查询 GitLab 项目 ID
            logger.debug(f"Would sync GitLab access for user {username} in project {project_id}")
            # TODO: 实现实际的 API 调用
            return False

        except Exception as e:
            logger.error(f"Error syncing GitLab member access: {e}")
            return False


# 单例实例
_user_service_instance = None


def get_user_service() -> UserService:
    """获取用户服务单例"""
    global _user_service_instance
    if _user_service_instance is None:
        _user_service_instance = UserService()
    return _user_service_instance
