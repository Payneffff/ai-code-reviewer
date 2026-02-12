"""
MySQL 用户相关数据库操作实现
MySQL user-related database operations implementation

注意：这是一个简化版本，需要在 MySQL 初始化时添加 users 和 project_members 表
具体 SQL 见下方的表创建语句
"""

import time

import pandas as pd
import pymysql

from src.entity.user_entity import ProjectMemberEntity, UserEntity
from src.utils.log import logger


class MySQLUserMixin:
    """MySQL 用户相关操作的 Mixin 类"""

    # 表创建 SQL（供参考，需要在 init_db 中添加）
    USERS_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
        username VARCHAR(100) UNIQUE NOT NULL COMMENT 'GitLab 用户名（唯一）',
        password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希（bcrypt）',
        full_name VARCHAR(100) COMMENT '全名',
        email VARCHAR(255) COMMENT '邮箱',
        avatar_url VARCHAR(500) COMMENT '头像 URL',
        role VARCHAR(20) DEFAULT 'user' COMMENT '角色：admin/user',
        is_active TINYINT(1) DEFAULT 1 COMMENT '是否启用（1=启用，0=禁用）',
        created_at INT DEFAULT 0 COMMENT '创建时间戳',
        updated_at INT DEFAULT 0 COMMENT '更新时间戳',
        last_login_at INT DEFAULT NULL COMMENT '最后登录时间',
        INDEX idx_username (username),
        INDEX idx_role (role),
        INDEX idx_is_active (is_active),
        INDEX idx_created_at (created_at DESC)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
    """

    PROJECT_MEMBERS_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS project_members (
        id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
        project_id INT NOT NULL COMMENT '项目 ID',
        user_id INT NOT NULL COMMENT '用户 ID',
        username VARCHAR(100) NOT NULL COMMENT '用户名（冗余，便于查询）',
        access_level INT DEFAULT 30 COMMENT 'GitLab 权限级别（10/30/40/50）',
        source VARCHAR(20) DEFAULT 'commit' COMMENT '来源：commit/gitlab/manual',
        synced_at INT DEFAULT 0 COMMENT '同步时间戳',
        UNIQUE KEY uniq_project_user (project_id, user_id),
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        INDEX idx_project (project_id),
        INDEX idx_user (user_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目成员关系表';
    """

    def create_user(self, user: UserEntity) -> int:
        """创建用户"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()
            current_time = int(time.time())

            try:
                cursor.execute(
                    """
                    INSERT INTO users
                    (username, password_hash, full_name, email, avatar_url, role, is_active, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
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

                conn.commit()
                user_id = cursor.lastrowid
                logger.info(f"Created user: {user.username} (ID: {user_id})")
                return user_id

            except pymysql.IntegrityError:
                logger.warning(f"User already exists: {user.username}")
                cursor.execute("SELECT id FROM users WHERE username = %s", (user.username,))
                result = cursor.fetchone()
                return result[0] if result else 0
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise

    def get_user_by_username(self, username: str) -> dict | None:
        """根据用户名获取用户"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            try:
                cursor.execute(
                    """
                    SELECT id, username, password_hash, full_name, email, avatar_url,
                           role, is_active, created_at, updated_at, last_login_at
                    FROM users
                    WHERE username = %s
                """,
                    (username,),
                )

                row = cursor.fetchone()
                return row
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error getting user by username: {e}")
            return None

    def get_user_by_id(self, user_id: int) -> dict | None:
        """根据 ID 获取用户"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            try:
                cursor.execute(
                    """
                    SELECT id, username, password_hash, full_name, email, avatar_url,
                           role, is_active, created_at, updated_at, last_login_at
                    FROM users
                    WHERE id = %s
                """,
                    (user_id,),
                )

                row = cursor.fetchone()
                return row
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
            return None

    def get_all_users(
        self, limit: int = 50, offset: int = 0, include_inactive: bool = False
    ) -> tuple[pd.DataFrame, int]:
        """获取所有用户列表（支持分页）"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()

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
                    cursor.execute(count_query)
                    total = cursor.fetchone()[0]
                    cursor.execute(query, (limit, offset))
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
                    cursor.execute(count_query, (1,))
                    total = cursor.fetchone()[0]
                    cursor.execute(query, (1, limit, offset))

                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            return pd.DataFrame(), 0

    def update_user_password(self, user_id: int, password_hash: str) -> bool:
        """更新用户密码"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()
            updated_at = int(time.time())

            try:
                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s, updated_at = %s
                    WHERE id = %s
                """,
                    (password_hash, updated_at, user_id),
                )

                conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated password for user ID: {user_id}")
                    return True
                else:
                    logger.warning(f"No user found with ID: {user_id}")
                    return False
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error updating user password: {e}")
            return False

    def update_user_login_time(self, user_id: int) -> bool:
        """更新用户最后登录时间"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()
            last_login_at = int(time.time())

            try:
                cursor.execute(
                    """
                    UPDATE users
                    SET last_login_at = %s
                    WHERE id = %s
                """,
                    (last_login_at, user_id),
                )

                conn.commit()
                return True
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error updating user login time: {e}")
            return False

    def toggle_user_active(self, user_id: int, is_active: bool) -> bool:
        """切换用户启用状态"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()
            updated_at = int(time.time())

            try:
                cursor.execute(
                    """
                    UPDATE users
                    SET is_active = %s, updated_at = %s
                    WHERE id = %s
                """,
                    (1 if is_active else 0, updated_at, user_id),
                )

                conn.commit()

                if cursor.rowcount > 0:
                    status = "enabled" if is_active else "disabled"
                    logger.info(f"User {user_id} {status}")
                    return True
                else:
                    logger.warning(f"No user found with ID: {user_id}")
                    return False
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error toggling user active status: {e}")
            return False

    def add_project_member(self, member: ProjectMemberEntity) -> bool:
        """添加项目成员"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()
            current_time = int(time.time())

            try:
                cursor.execute(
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

                conn.commit()
                logger.info(f"Added/Updated project member: user {member.username} to project {member.project_id}")
                return True
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error adding project member: {e}")
            return False

    def get_user_projects(self, user_id: int) -> list[dict]:
        """获取用户关联的项目列表"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            try:
                cursor.execute(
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

                rows = cursor.fetchall()
                return rows
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error getting user projects: {e}")
            return []

    def get_project_members(self, project_id: int) -> list[dict]:
        """获取项目的成员列表"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            try:
                cursor.execute(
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

                rows = cursor.fetchall()
                return rows
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error getting project members: {e}")
            return []

    def check_project_membership(self, user_id: int, project_id: int) -> bool:
        """检查用户是否是项目成员"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()

            try:
                cursor.execute(
                    """
                    SELECT COUNT(*) FROM project_members
                    WHERE project_id = %s AND user_id = %s
                """,
                    (project_id, user_id),
                )

                count = cursor.fetchone()[0]
                return count > 0
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error checking project membership: {e}")
            return False

    def update_project_member_access(self, project_id: int, user_id: int, access_level: int) -> bool:
        """更新项目成员权限级别"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()
            synced_at = int(time.time())

            try:
                cursor.execute(
                    """
                    UPDATE project_members
                    SET access_level = %s, synced_at = %s
                    WHERE project_id = %s AND user_id = %s
                """,
                    (access_level, synced_at, project_id, user_id),
                )

                conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated access level for user {user_id} in project {project_id} to {access_level}")
                    return True
                else:
                    logger.warning(f"No project member found: project {project_id}, user {user_id}")
                    return False
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error updating project member access: {e}")
            return False

    def get_accessible_project_ids(self, user_id: int, role: str) -> list[int]:
        """获取用户可访问的项目 ID 列表"""
        try:
            conn = self.connection_pool.get_connection()
            cursor = conn.cursor()

            try:
                # 管理员可以访问所有项目
                if role == "admin":
                    cursor.execute("SELECT id FROM projects")
                else:
                    # 普通用户只能访问关联的项目
                    cursor.execute(
                        """
                        SELECT DISTINCT project_id FROM project_members WHERE user_id = %s
                    """,
                        (user_id,),
                    )

                rows = cursor.fetchall()
                return [row[0] for row in rows]
            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            logger.error(f"Error getting accessible project IDs: {e}")
            return []
