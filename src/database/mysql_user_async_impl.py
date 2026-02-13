"""
MySQL 用户相关数据库操作实现 - 异步版本
Async MySQL user-related database operations implementation
"""

import time

import aiomysql
import pandas as pd

from src.entity.user_entity import ProjectMemberEntity, UserEntity
from src.utils.log import logger


class AsyncMySQLUserMixin:
    """MySQL 异步用户相关操作的 Mixin 类"""

    async def create_user(self, user: UserEntity) -> int:
        """
        创建用户
        Create a new user

        Args:
            user: UserEntity 实例

        Returns:
            int: 新用户的 ID
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            current_time = int(time.time())

            try:
                await cursor.execute(
                    """
                    INSERT INTO users
                    (username, password_hash, full_name, email, avatar_url, role, is_active, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                    (
                        user.username,
                        user.password_hash,
                        user.full_name,
                        user.email,
                        user.avatar_url,
                        user.role,
                        1 if user.is_active else 0,
                        user.created_at or current_time,
                        user.updated_at or current_time,
                    ),
                )

                await conn.commit()
                user_id = cursor.lastrowid
                logger.info(f"Created user: {user.username} (ID: {user_id})")
                return user_id

            except aiomysql.IntegrityError:
                logger.warning(f"User already exists: {user.username}")
                await cursor.execute("SELECT id FROM users WHERE username = %s", (user.username,))
                result = await cursor.fetchone()
                return result[0] if result else 0
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise

    async def get_user_by_username(self, username: str) -> dict | None:
        """
        根据用户名获取用户
        Get user by username

        Args:
            username: 用户名

        Returns:
            Optional[Dict]: 用户信息，不存在返回 None
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute(
                    """
                    SELECT id, username, password_hash, full_name, email, avatar_url,
                           role, is_active, created_at, updated_at, last_login_at
                    FROM users
                    WHERE username = %s
                """,
                    (username,),
                )

                row = await cursor.fetchone()
                return row
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error getting user by username: {e}")
            return None

    async def get_user_by_id(self, user_id: int) -> dict | None:
        """
        根据 ID 获取用户
        Get user by ID

        Args:
            user_id: 用户 ID

        Returns:
            Optional[Dict]: 用户信息，不存在返回 None
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute(
                    """
                    SELECT id, username, password_hash, full_name, email, avatar_url,
                           role, is_active, created_at, updated_at, last_login_at
                    FROM users
                    WHERE id = %s
                """,
                    (user_id,),
                )

                row = await cursor.fetchone()
                return row
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
            return None

    async def get_all_users(
        self, limit: int = 50, offset: int = 0, include_inactive: bool = False
    ) -> tuple[pd.DataFrame, int]:
        """
        获取所有用户列表（支持分页）
        Get all users with pagination

        Args:
            limit: 每页数量
            offset: 偏移量
            include_inactive: 是否包含禁用的用户

        Returns:
            Tuple[pd.DataFrame, int]: (用户列表, 总数)
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 使用参数化查询
                if include_inactive:
                    # 查询所有用户
                    count_query = "SELECT COUNT(*) FROM users"
                    query = """
                        SELECT id, username, full_name, email, avatar_url, role,
                               is_active, created_at, updated_at, last_login_at
                        FROM users
                        ORDER BY created_at DESC
                        LIMIT %s OFFSET %s
                    """
                    params = (limit, offset)
                else:
                    # 仅查询激活用户（使用参数化查询）
                    count_query = "SELECT COUNT(*) FROM users WHERE is_active = %s"
                    query = """
                        SELECT id, username, full_name, email, avatar_url, role,
                               is_active, created_at, updated_at, last_login_at
                        FROM users
                        WHERE is_active = %s
                        ORDER BY created_at DESC
                        LIMIT %s OFFSET %s
                    """
                    params = (1, limit, offset)

                # 查询总数
                await cursor.execute(count_query, (1,) if not include_inactive else ())
                total = (await cursor.fetchone())[0]

                # 查询数据
                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            return pd.DataFrame(), 0

    async def update_user_password(self, user_id: int, password_hash: str) -> bool:
        """
        更新用户密码
        Update user password

        Args:
            user_id: 用户 ID
            password_hash: 新密码的哈希值

        Returns:
            bool: 是否更新成功
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            updated_at = int(time.time())

            try:
                await cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s, updated_at = %s
                    WHERE id = %s
                """,
                    (password_hash, updated_at, user_id),
                )

                await conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated password for user ID: {user_id}")
                    return True
                else:
                    logger.warning(f"No user found with ID: {user_id}")
                    return False
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error updating user password: {e}")
            return False

    async def update_user_login_time(self, user_id: int) -> bool:
        """
        更新用户最后登录时间
        Update user last login time

        Args:
            user_id: 用户 ID

        Returns:
            bool: 是否更新成功
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            last_login_at = int(time.time())

            try:
                await cursor.execute(
                    """
                    UPDATE users
                    SET last_login_at = %s
                    WHERE id = %s
                """,
                    (last_login_at, user_id),
                )

                await conn.commit()
                return True
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error updating user login time: {e}")
            return False

    async def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """
        切换用户启用状态
        Toggle user active status

        Args:
            user_id: 用户 ID
            is_active: 是否启用

        Returns:
            bool: 是否更新成功
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            updated_at = int(time.time())

            try:
                await cursor.execute(
                    """
                    UPDATE users
                    SET is_active = %s, updated_at = %s
                    WHERE id = %s
                """,
                    (1 if is_active else 0, updated_at, user_id),
                )

                await conn.commit()

                if cursor.rowcount > 0:
                    status = "enabled" if is_active else "disabled"
                    logger.info(f"User {user_id} {status}")
                    return True
                else:
                    logger.warning(f"No user found with ID: {user_id}")
                    return False
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error toggling user active status: {e}")
            return False

    async def add_project_member(self, member: ProjectMemberEntity) -> bool:
        """
        添加项目成员
        Add project member

        Args:
            member: ProjectMemberEntity 实例

        Returns:
            bool: 是否添加成功
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            current_time = int(time.time())

            try:
                await cursor.execute(
                    """
                    INSERT INTO project_members
                    (project_id, user_id, username, access_level, source, synced_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        access_level = VALUES(access_level),
                        source = VALUES(source),
                        synced_at = VALUES(synced_at)
                """,
                    (
                        member.project_id,
                        member.user_id,
                        member.username,
                        member.access_level,
                        member.source,
                        member.synced_at or current_time,
                    ),
                )

                await conn.commit()
                logger.info(f"Added/Updated project member: user {member.username} to project {member.project_id}")
                return True
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error adding project member: {e}")
            return False

    async def get_user_projects(self, user_id: int) -> list[dict]:
        """
        获取用户关联的项目列表
        Get projects associated with user

        Args:
            user_id: 用户 ID

        Returns:
            List[Dict]: 项目列表
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute(
                    """
                    SELECT p.id, p.name, p.url, p.description, p.avatar_url,
                           p.namespace, p.created_at, p.updated_at,
                           pm.access_level, pm.source as member_source, pm.synced_at as member_synced_at
                    FROM projects p
                    INNER JOIN project_members pm ON p.id = pm.project_id
                    WHERE pm.user_id = %s
                    ORDER BY p.updated_at DESC
                """,
                    (user_id,),
                )

                rows = await cursor.fetchall()
                return rows
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error getting user projects: {e}")
            return []

    async def get_project_members(self, project_id: int) -> list[dict]:
        """
        获取项目的成员列表
        Get project members

        Args:
            project_id: 项目 ID

        Returns:
            List[Dict]: 成员列表
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute(
                    """
                    SELECT pm.id, pm.project_id, pm.user_id, pm.username,
                           pm.access_level, pm.source, pm.synced_at,
                           u.full_name, u.email, u.avatar_url, u.is_active
                    FROM project_members pm
                    LEFT JOIN users u ON pm.user_id = u.id
                    WHERE pm.project_id = %s
                    ORDER BY pm.access_level DESC, pm.username
                """,
                    (project_id,),
                )

                rows = await cursor.fetchall()
                return rows
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error getting project members: {e}")
            return []

    async def check_project_membership(self, user_id: int, project_id: int) -> bool:
        """
        检查用户是否是项目成员
        Check if user is a member of project

        Args:
            user_id: 用户 ID
            project_id: 项目 ID

        Returns:
            bool: 是否是成员
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    SELECT COUNT(*) FROM project_members
                    WHERE project_id = %s AND user_id = %s
                """,
                    (project_id, user_id),
                )

                count = (await cursor.fetchone())[0]
                return count > 0
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error checking project membership: {e}")
            return False

    async def update_project_member_access(self, project_id: int, user_id: int, access_level: int) -> bool:
        """
        更新项目成员权限级别
        Update project member access level

        Args:
            project_id: 项目 ID
            user_id: 用户 ID
            access_level: 权限级别 (10/30/40/50)

        Returns:
            bool: 是否更新成功
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()
            synced_at = int(time.time())

            try:
                await cursor.execute(
                    """
                    UPDATE project_members
                    SET access_level = %s, synced_at = %s
                    WHERE project_id = %s AND user_id = %s
                """,
                    (access_level, synced_at, project_id, user_id),
                )

                await conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated access level for user {user_id} in project {project_id} to {access_level}")
                    return True
                else:
                    logger.warning(f"No project member found: project {project_id}, user {user_id}")
                    return False
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error updating project member access: {e}")
            return False

    async def get_accessible_project_ids(self, user_id: int, role: str) -> list[int]:
        """
        获取用户可访问的项目 ID 列表
        Get accessible project IDs for user

        Args:
            user_id: 用户 ID
            role: 用户角色 ('admin' or 'user')

        Returns:
            List[int]: 可访问的项目 ID 列表
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 管理员可以访问所有项目
                if role == "admin":
                    await cursor.execute("SELECT id FROM projects")
                else:
                    # 普通用户只能访问关联的项目
                    await cursor.execute(
                        """
                        SELECT DISTINCT project_id FROM project_members WHERE user_id = %s
                    """,
                        (user_id,),
                    )

                rows = await cursor.fetchall()
                return [row[0] for row in rows]
            finally:
                await cursor.close()
                await conn.close()

        except Exception as e:
            logger.error(f"Error getting accessible project IDs: {e}")
            return []
