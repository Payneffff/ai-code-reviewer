"""
用户服务层
"""

import re
import secrets
import string

import bcrypt

from src.database import DatabaseFactory, ProjectMemberData, UserData
from src.utils.log import logger


class UserService:
    """用户服务"""

    DEFAULT_PASSWORD = "1234QWer!"
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    RESET_PASSWORD_LENGTH = 12

    def __init__(self):
        DatabaseFactory.reset_for_subprocess()
        self.db = DatabaseFactory.create_database()
        self.gitlab_token = None

    async def _ensure_connected(self):
        """确保数据库已连接（用于子进程）"""
        if not self.db.database.is_connected:
            await self.db.connect()

    def _get_gitlab_token(self) -> str | None:
        """获取 GitLab Token"""
        if self.gitlab_token is None:
            import os

            self.gitlab_token = os.environ.get("GITLAB_ACCESS_TOKEN")
        return self.gitlab_token

    def generate_reset_password(self, length: int = None) -> str:
        """生成安全的随机密码"""
        if length is None:
            length = self.RESET_PASSWORD_LENGTH
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        return "".join(secrets.choice(alphabet) for _ in range(length))

    def validate_username(self, username: str) -> bool:
        """验证用户名格式"""
        if not username:
            return False
        if len(username) > 100 or len(username) < 1:
            logger.warning(f"Invalid username length: {len(username)}")
            return False
        if not re.match(r"^[a-zA-Z0-9_.-]+$", username):
            logger.warning(f"Invalid username format: {username}")
            return False
        return True

    def validate_password_strength(self, password: str) -> tuple[bool, str]:
        """验证密码强度"""
        if len(password) < self.MIN_PASSWORD_LENGTH:
            return False, f"密码至少需要{self.MIN_PASSWORD_LENGTH}个字符"
        if len(password) > self.MAX_PASSWORD_LENGTH:
            return False, f"密码不能超过{self.MAX_PASSWORD_LENGTH}个字符"

        has_upper = re.search(r"[A-Z]", password)
        has_lower = re.search(r"[a-z]", password)
        has_digit = re.search(r"\d", password)
        has_special = re.search(r'[!@#$%^&*(),.?":{}|<>]', password)
        complexity_score = sum([bool(has_upper), bool(has_lower), bool(has_digit), bool(has_special)])

        if complexity_score < 3:
            return False, "密码必须包含大写字母、小写字母、数字和特殊符号中的至少3种"
        return True, "密码强度符合要求"

    def hash_password(self, password: str) -> str:
        """对密码进行哈希"""
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    def verify_password(self, password: str, password_hash: str) -> bool:
        """验证密码"""
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except Exception:
            return False

    async def auto_register_from_commit(
        self, commit_data: dict, project_id: int, gitlab_url: str | None = None
    ) -> int | None:
        """从提交记录自动注册用户并关联项目"""
        try:
            await self._ensure_connected()
            author = commit_data.get("author", {})
            username = (
                author.get("username")
                or commit_data.get("author_username")
                or self._extract_username_from_email(author.get("email"))
            )

            if not username:
                logger.debug("No username found in commit data, skipping auto-register")
                return None

            if not self.validate_username(username):
                username = self._sanitize_username(username)
                if not username:
                    logger.debug("Could not sanitize username from commit data")
                    return None

            user = await self.db.get_user_by_username(username)

            if user:
                user_id = user["id"]
                logger.debug(f"User already exists: {username} (ID: {user_id})")
            else:
                user_data = UserData(
                    username=username,
                    password_hash=self.hash_password(self.DEFAULT_PASSWORD),
                    full_name=author.get("name"),
                    email=author.get("email"),
                    role="user",
                    is_active=True,
                )
                user_id = await self.db.create_user(user_data)
                logger.info(f"Auto-registered new user: {username} (ID: {user_id})")

            member = ProjectMemberData(
                project_id=project_id,
                user_id=user_id,
                username=username,
                access_level=30,
                source="commit",
            )
            await self.db.add_project_member(member)

            if gitlab_url and self._get_gitlab_token():
                self._sync_gitlab_member_access(project_id, gitlab_url, username, user_id)

            return user_id

        except Exception as e:
            logger.error(f"Error auto-registering user from commit: {e}")
            return None

    def _extract_username_from_email(self, email: str | None) -> str | None:
        """从 email 中提取用户名"""
        if not email or "@" not in email:
            return None
        username = email.split("@")[0]
        if self.validate_username(username):
            return username
        return None

    def _sanitize_username(self, username: str) -> str | None:
        """清理用户名，使其符合格式要求"""
        if not username:
            return None
        sanitized = re.sub(r"[^a-zA-Z0-9_.-]", "_", username)
        sanitized = sanitized.strip("_.-")
        if 1 <= len(sanitized) <= 100 and re.match(r"^[a-zA-Z0-9_.-]+$", sanitized):
            return sanitized
        return None

    async def authenticate_user(self, username: str, password: str) -> dict | None:
        """验证用户凭据"""
        try:
            user = await self.db.get_user_by_username(username)
            if not user:
                logger.warning(f"User not found: {username}")
                return None
            if not user.get("is_active"):
                logger.warning(f"User is disabled: {username}")
                return None
            if not self.verify_password(password, user["password_hash"]):
                logger.warning(f"Invalid password for user: {username}")
                return None
            await self.db.update_user_login_time(user["id"])
            logger.info(f"User authenticated: {username}")
            return user
        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            return None

    async def change_password(self, user_id: int, old_password: str, new_password: str) -> tuple[bool, str]:
        """修改用户密码"""
        try:
            user = await self.db.get_user_by_id(user_id)
            if not user:
                return False, "用户不存在"
            if not self.verify_password(old_password, user["password_hash"]):
                return False, "旧密码错误"
            is_valid, message = self.validate_password_strength(new_password)
            if not is_valid:
                return False, message
            new_password_hash = self.hash_password(new_password)
            success = await self.db.update_user_password(user_id, new_password_hash, set_password_changed=True)
            if success:
                logger.info(f"Password changed for user ID: {user_id}")
                return True, "密码修改成功"
            return False, "密码修改失败"
        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return False, "密码修改失败"

    async def reset_password(self, user_id: int) -> tuple[bool, str]:
        """重置用户密码为随机安全密码"""
        try:
            new_password = self.generate_reset_password()
            password_hash = self.hash_password(new_password)
            success = await self.db.update_user_password(user_id, password_hash)
            if success:
                logger.info(f"Password reset for user ID: {user_id}")
                return True, f"密码已重置为：{new_password}"
            return False, "密码重置失败"
        except Exception as e:
            logger.error(f"Error resetting password: {e}")
            return False, "密码重置失败"

    async def toggle_user_active(self, user_id: int, is_active: bool) -> tuple[bool, str]:
        """切换用户启用状态"""
        try:
            success = await self.db.toggle_user_active(user_id, is_active)
            if success:
                status = "启用" if is_active else "禁用"
                logger.info(f"User {user_id} {status}")
                return True, f"用户已{status}"
            return False, "操作失败"
        except Exception as e:
            logger.error(f"Error toggling user active status: {e}")
            return False, "操作失败"

    async def get_accessible_projects(self, user_id: int, role: str) -> list[dict]:
        """获取用户可访问的项目列表"""
        try:
            return await self.db.get_user_projects(user_id)
        except Exception as e:
            logger.error(f"Error getting accessible projects: {e}")
            return []

    async def check_project_access(self, user_id: int, project_id: int, role: str) -> bool:
        """检查用户是否有权限访问项目"""
        try:
            if role == "admin":
                return True
            return await self.db.check_project_membership(user_id, project_id)
        except Exception as e:
            logger.error(f"Error checking project access: {e}")
            return False

    async def get_accessible_project_ids(self, user_id: int, role: str) -> list[int]:
        """获取用户可访问的项目 ID 列表"""
        try:
            return await self.db.get_accessible_project_ids(user_id, role)
        except Exception as e:
            logger.error(f"Error getting accessible project IDs: {e}")
            return []

    def _sync_gitlab_member_access(self, project_id: int, gitlab_url: str, username: str, user_id: int) -> bool:
        """同步 GitLab 项目成员权限"""
        try:
            token = self._get_gitlab_token()
            if not token:
                return False
            logger.debug(f"Would sync GitLab access for user {username} in project {project_id}")
            return False
        except Exception as e:
            logger.error(f"Error syncing GitLab member access: {e}")
            return False


_user_service_instance = None


def get_user_service() -> UserService:
    """获取用户服务单例"""
    global _user_service_instance
    if _user_service_instance is None:
        _user_service_instance = UserService()
    return _user_service_instance
