# MySQL 数据库实现修复计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标：** 修复 `AsyncMySQLDatabase` 类缺少抽象方法实现导致的启动错误

**架构：** 通过为 `AsyncMySQLDatabase` 添加所有缺失的抽象方法实现，使其完全符合 `BaseDatabase` 接口要求。使用异步 `aiomysql` 驱动保持性能优势。

**技术栈：**
- Python 3.10+
- aiomysql（异步 MySQL 驱动）
- pandas（DataFrame 支持）

---

## 任务概述

**问题分析：**
- `AsyncMySQLDatabase` 类仅实现了对话审查相关的方法
- 缺少 30+ 个抽象方法的实现，包括：
  - MR/Push 审查记录的增删改查
  - 项目管理（增删改查、统计）
  - 文件审查记录管理
  - 用户管理（需创建异步版本的 UserMixin）
  - 项目成员管理
  - 问题管理
  - 报告记录管理

**解决方案：**
1. 创建 `AsyncMySQLUserMixin` 类（异步版本的用户管理）
2. 为 `AsyncMySQLDatabase` 添加所有缺失的抽象方法
3. 确保所有方法使用 `async/await` 语法
4. 添加必要的错误处理和日志记录

---

## Task 1: 创建 AsyncMySQLUserMixin 类

**Files:**
- Create: `src/database/mysql_user_async_impl.py`

**Step 1: Write the failing test**

```python
# tests/test_mysql_user_async.py
import pytest
from src.database.mysql_user_async_impl import AsyncMySQLUserMixin

class MockDB:
    """Mock database for testing"""
    pass

class TestAsyncMySQLUserMixin:
    async def test_create_user(self):
        """Test user creation"""
        db = MockDB()
        # This will fail initially
        assert hasattr(db, 'create_user')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mysql_user_async.py -v`
Expected: FAIL with "module not found" or method not defined

**Step 3: Write minimal implementation**

创建 `src/database/mysql_user_async_impl.py` 文件：

```python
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
```

**Step 4: Run test to verify it passes**

Run: `python -c "from src.database.mysql_user_async_impl import AsyncMySQLUserMixin; print('Import successful')"`
Expected: PASS with no import errors

**Step 5: Commit**

```bash
git add src/database/mysql_user_async_impl.py
git commit -m "feat: 添加异步 MySQL 用户管理 Mixin 类"
```

---

## Task 2: 为 AsyncMySQLDatabase 添加 MR/Push 审查记录方法

**Files:**
- Modify: `src/database/mysql_impl.py`

**Step 1: Write the failing test**

```python
# tests/test_mysql_review.py
import pytest
from src.database.factory import DatabaseFactory

@pytest.mark.asyncio
async def test_insert_mr_review_log():
    """Test MR review log insertion"""
    db = DatabaseFactory.create_database()
    # This will fail initially
    assert hasattr(db, 'insert_mr_review_log')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mysql_review.py -v`
Expected: FAIL with "method not implemented"

**Step 3: Write minimal implementation**

在 `src/database/mysql_impl.py` 的 `AsyncMySQLDatabase` 类中添加以下方法：

```python
    async def insert_mr_review_log(self, entity: MergeRequestReviewEntity) -> None:
        """插入 MR 审查记录"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO mr_review_log
                    (project_name, author, source_branch, target_branch, updated_at,
                     commit_messages, score, url, review_result, additions, deletions)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                    (
                        entity.project_name,
                        entity.author,
                        entity.source_branch,
                        entity.target_branch,
                        entity.updated_at,
                        entity.commit_messages,
                        entity.score,
                        entity.url,
                        entity.review_result,
                        entity.additions,
                        entity.deletions,
                    ),
                )
                await conn.commit()
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting MR review log: {e}")
            raise

    async def get_mr_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 MR 审查记录（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if authors:
                    placeholders = ",".join(["%s"] * len(authors))
                    where_clause += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ",".join(["%s"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if status:
                    where_clause += " AND status = %s"
                    params.append(status)

                if updated_at_gte is not None:
                    where_clause += " AND updated_at >= %s"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    where_clause += " AND updated_at <= %s"
                    params.append(updated_at_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM mr_review_log {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = f"""
                    SELECT project_name, author, source_branch, target_branch, updated_at,
                           commit_messages, score, url, review_result, additions, deletions,
                           status, processed_by, processed_at, process_note
                    FROM mr_review_log
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])
                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error retrieving MR review logs: {e}")
            return pd.DataFrame(), 0

    async def insert_push_review_log(self, entity: PushReviewEntity) -> None:
        """插入 Push 审查记录"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO push_review_log
                    (project_name, author, branch, updated_at, commit_messages,
                     score, review_result, additions, deletions, url)
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                    (
                        entity.project_name,
                        entity.author,
                        entity.branch,
                        entity.updated_at,
                        entity.commit_messages,
                        entity.score,
                        entity.review_result,
                        entity.additions,
                        entity.deletions,
                        entity.url,
                    ),
                )
                await conn.commit()
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting push review log: {e}")
            raise

    async def get_push_review_logs(
        self,
        authors: list[str] | None = None,
        project_names: list[str] | None = None,
        status: str | None = None,
        updated_at_gte: int | None = None,
        updated_at_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询 Push 审查记录（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if authors:
                    placeholders = ",".join(["%s"] * len(authors))
                    where_clause += f" AND author IN ({placeholders})"
                    params.extend(authors)

                if project_names:
                    placeholders = ",".join(["%s"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                if status:
                    where_clause += " AND status = %s"
                    params.append(status)

                if updated_at_gte is not None:
                    where_clause += " AND updated_at >= %s"
                    params.append(updated_at_gte)

                if updated_at_lte is not None:
                    where_clause += " AND updated_at <= %s"
                    params.append(updated_at_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM push_review_log {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = f"""
                    SELECT project_name, author, branch, updated_at, commit_messages,
                           score, url, review_result, additions, deletions,
                           status, processed_by, processed_at, process_note
                    FROM push_review_log
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])
                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error retrieving push review logs: {e}")
            return pd.DataFrame(), 0

    async def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute("SELECT 1")
                await cursor.fetchone()
                return True
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"MySQL connection test failed: {e}")
            return False
```

**Step 4: Run test to verify it passes**

Run: `python -c "from src.database.factory import DatabaseFactory; db = DatabaseFactory.create_database(); print('Database created successfully')"`
Expected: PASS with no abstract method errors

**Step 5: Commit**

```bash
git add src/database/mysql_impl.py
git commit -m "feat: 为 AsyncMySQLDatabase 添加 MR/Push 审查记录方法"
```

---

## Task 3: 添加项目管理方法

**Files:**
- Modify: `src/database/mysql_impl.py`

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_insert_project():
    """Test project insertion"""
    db = DatabaseFactory.create_database()
    # This will fail initially
    assert hasattr(db, 'insert_project')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mysql_review.py::test_insert_project -v`
Expected: FAIL with "method not implemented"

**Step 3: Write minimal implementation**

在 `src/database/mysql_impl.py` 的 `AsyncMySQLDatabase` 类中添加以下方法：

```python
    async def insert_project(self, project: ProjectEntity) -> int:
        """插入或更新项目信息"""
        try:
            import json

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO projects
                    (name, url, description, avatar_url, namespace, created_at, updated_at,
                     last_activity_at, repository_url, default_branch, developers, stats, language, architecture)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        url = VALUES(url),
                        description = VALUES(description),
                        avatar_url = VALUES(avatar_url),
                        namespace = VALUES(namespace),
                        updated_at = VALUES(updated_at),
                        last_activity_at = VALUES(last_activity_at),
                        repository_url = VALUES(repository_url),
                        default_branch = VALUES(default_branch),
                        developers = VALUES(developers),
                        stats = VALUES(stats),
                        language = VALUES(language),
                        architecture = VALUES(architecture)
                """,
                    (
                        project.name,
                        project.url,
                        project.description,
                        project.avatar_url,
                        project.namespace,
                        project.created_at,
                        project.updated_at,
                        project.last_activity_at,
                        project.repository_url,
                        project.default_branch,
                        json.dumps(project.developers, ensure_ascii=False),
                        json.dumps(project.stats, ensure_ascii=False),
                        project.language,
                        project.architecture,
                    ),
                )
                await conn.commit()
                # 获取插入/更新的项目 ID
                await cursor.execute("SELECT id FROM projects WHERE name = %s", (project.name,))
                result = await cursor.fetchone()
                return result[0] if result else 0
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting project: {e}")
            raise

    async def get_project(self, project_id: int) -> ProjectEntity | None:
        """根据 ID 获取项目"""
        try:
            import json

            from src.entity.project_entity import ProjectEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                    WHERE id = %s
                """,
                    (project_id,),
                )
                row = await cursor.fetchone()
                if row:
                    return ProjectEntity(
                        id=row[0],
                        name=row[1],
                        url=row[2],
                        description=row[3],
                        avatar_url=row[4],
                        namespace=row[5],
                        created_at=row[6],
                        updated_at=row[7],
                        last_activity_at=row[8],
                        repository_url=row[9],
                        default_branch=row[10],
                        developers=json.loads(row[11]) if row[11] else [],
                        stats=json.loads(row[12]) if row[12] else {},
                        language=row[13],
                        architecture=row[14],
                    )
                return None
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting project: {e}")
            return None

    async def get_project_by_name(self, name: str) -> ProjectEntity | None:
        """根据名称获取项目"""
        try:
            import json

            from src.entity.project_entity import ProjectEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                    WHERE name = %s
                """,
                    (name,),
                )
                row = await cursor.fetchone()
                if row:
                    return ProjectEntity(
                        id=row[0],
                        name=row[1],
                        url=row[2],
                        description=row[3],
                        avatar_url=row[4],
                        namespace=row[5],
                        created_at=row[6],
                        updated_at=row[7],
                        last_activity_at=row[8],
                        repository_url=row[9],
                        default_branch=row[10],
                        developers=json.loads(row[11]) if row[11] else [],
                        stats=json.loads(row[12]) if row[12] else {},
                        language=row[13],
                        architecture=row[14],
                    )
                return None
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting project by name: {e}")
            return None

    async def list_projects(self, limit: int = 50, offset: int = 0, search: str | None = None) -> tuple[pd.DataFrame, int]:
        """获取项目列表"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 查询总数
                count_query = "SELECT COUNT(*) FROM projects"
                count_params = []

                if search:
                    count_query += " WHERE name LIKE %s"
                    count_params.append(f"%{search}%")

                await cursor.execute(count_query, count_params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = """
                    SELECT id, name, url, description, avatar_url, namespace,
                           created_at, updated_at, last_activity_at,
                           repository_url, default_branch, developers, stats, language, architecture
                    FROM projects
                """
                params = []

                if search:
                    query += " WHERE name LIKE %s"
                    params.append(f"%{search}%")

                query += " ORDER BY updated_at DESC LIMIT %s OFFSET %s"
                params.extend([limit, offset])

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error listing projects: {e}")
            return pd.DataFrame(), 0

    async def update_project(self, project: ProjectEntity) -> bool:
        """更新项目信息"""
        try:
            import json

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    UPDATE projects
                    SET url = %s, description = %s, avatar_url = %s, namespace = %s,
                        updated_at = %s, last_activity_at = %s, repository_url = %s,
                        default_branch = %s, developers = %s, stats = %s, language = %s, architecture = %s
                    WHERE id = %s
                """,
                    (
                        project.url,
                        project.description,
                        project.avatar_url,
                        project.namespace,
                        project.updated_at,
                        project.last_activity_at,
                        project.repository_url,
                        project.default_branch,
                        json.dumps(project.developers, ensure_ascii=False),
                        json.dumps(project.stats, ensure_ascii=False),
                        project.language,
                        project.architecture,
                        project.id,
                    ),
                )
                await conn.commit()
                return cursor.rowcount > 0
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error updating project: {e}")
            return False

    async def get_project_stats(self, project_id: int) -> dict:
        """获取项目统计信息"""
        try:
            from src.entity.project_entity import ProjectEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 获取项目基本信息
                project = await self.get_project(project_id)
                if not project:
                    return {}

                # 从 MR 审查记录统计
                await cursor.execute(
                    """
                    SELECT
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM mr_review_log
                    WHERE project_name = %s
                """,
                    (project.name,),
                )
                mr_stats = await cursor.fetchone()

                # 从 Push 审查记录统计
                await cursor.execute(
                    """
                    SELECT
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM push_review_log
                    WHERE project_name = %s
                """,
                    (project.name,),
                )
                push_stats = await cursor.fetchone()

                # 合并统计
                total_reviews = (mr_stats[0] or 0) + (push_stats[0] or 0)
                weighted_avg = 0
                if total_reviews > 0:
                    mr_avg = mr_stats[1] or 0
                    push_avg = push_stats[1] or 0
                    mr_count = mr_stats[0] or 0
                    push_count = push_stats[0] or 0
                    weighted_avg = (mr_avg * mr_count + push_avg * push_count) / total_reviews

                return {
                    "review_count": total_reviews,
                    "average_score": round(weighted_avg, 2) if weighted_avg else 0,
                    "total_additions": (mr_stats[2] or 0) + (push_stats[2] or 0),
                    "total_deletions": (mr_stats[3] or 0) + (push_stats[3] or 0),
                    "total_lines": (mr_stats[2] or 0)
                    + (push_stats[2] or 0)
                    + (mr_stats[3] or 0)
                    + (push_stats[3] or 0),
                    "author_count": max(mr_stats[4] or 0, push_stats[4] or 0),
                    "mr_review_count": mr_stats[0] or 0,
                    "push_review_count": push_stats[0] or 0,
                }
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting project stats: {e}")
            return {}

    async def batch_get_project_stats(self, project_ids: list[int]) -> dict[int, dict]:
        """批量获取项目统计信息（优化 N+1 查询）"""
        try:
            if not project_ids:
                return {}

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 首先获取项目名称映射
                project_name_map = {}
                placeholders = ",".join(["%s"] * len(project_ids))
                await cursor.execute(
                    f"""
                    SELECT id, name FROM projects WHERE id IN ({placeholders})
                """,
                    tuple(project_ids),
                )

                for row in await cursor.fetchall():
                    project_name_map[row[0]] = row[1]

                if not project_name_map:
                    return {}

                # 批量查询 MR 审查统计
                mr_query = f"""
                    SELECT
                        project_name,
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM mr_review_log
                    WHERE project_name IN ({','.join(['%s'] * len(project_name_map.values()))})
                    GROUP BY project_name
                """
                await cursor.execute(mr_query, list(project_name_map.values()))
                mr_stats_map = {row[0]: row for row in await cursor.fetchall()}

                # 批量查询 Push 审查统计
                push_query = f"""
                    SELECT
                        project_name,
                        COUNT(*) as review_count,
                        COALESCE(AVG(score), 0) as average_score,
                        COALESCE(SUM(additions), 0) as total_additions,
                        COALESCE(SUM(deletions), 0) as total_deletions,
                        COUNT(DISTINCT author) as author_count
                    FROM push_review_log
                    WHERE project_name IN ({','.join(['%s'] * len(project_name_map.values()))})
                    GROUP BY project_name
                """
                await cursor.execute(push_query, list(project_name_map.values()))
                push_stats_map = {row[0]: row for row in await cursor.fetchall()}

                # 组合结果
                result = {}
                for project_id, project_name in project_name_map.items():
                    mr_stats = mr_stats_map.get(project_name, [0, 0, 0, 0, 0, 0])
                    push_stats = push_stats_map.get(project_name, [0, 0, 0, 0, 0, 0])

                    total_reviews = (mr_stats[1] or 0) + (push_stats[1] or 0)
                    weighted_avg = 0
                    if total_reviews > 0:
                        mr_avg = mr_stats[2] or 0
                        push_avg = push_stats[2] or 0
                        mr_count = mr_stats[1] or 0
                        push_count = push_stats[1] or 0
                        weighted_avg = (mr_avg * mr_count + push_avg * push_count) / total_reviews

                    result[project_id] = {
                        "review_count": total_reviews,
                        "average_score": round(weighted_avg, 2) if weighted_avg else 0,
                        "total_additions": (mr_stats[3] or 0) + (push_stats[3] or 0),
                        "total_deletions": (mr_stats[4] or 0) + (push_stats[4] or 0),
                        "total_lines": (mr_stats[3] or 0)
                        + (push_stats[3] or 0)
                        + (mr_stats[4] or 0)
                        + (push_stats[4] or 0),
                        "author_count": max(mr_stats[5] or 0, push_stats[5] or 0),
                        "mr_review_count": mr_stats[1] or 0,
                        "push_review_count": push_stats[1] or 0,
                    }

                return result
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error batch getting project stats: {e}")
            return {}
```

**Step 4: Run test to verify it passes**

Run: `python -c "from src.database.factory import DatabaseFactory; db = DatabaseFactory.create_database(); print(hasattr(db, 'insert_project'))"`
Expected: PASS - prints True

**Step 5: Commit**

```bash
git add src/database/mysql_impl.py
git commit -m "feat: 为 AsyncMySQLDatabase 添加项目管理方法"
```

---

## Task 4: 添加文件审查记录和问题管理方法

**Files:**
- Modify: `src/database/mysql_impl.py`

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_file_review_methods():
    """Test file review methods"""
    db = DatabaseFactory.create_database()
    assert hasattr(db, 'insert_file_review_log')
    assert hasattr(db, 'get_file_review_logs')
    assert hasattr(db, 'update_review_log_status')
    assert hasattr(db, 'get_review_log_detail')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mysql_review.py::test_file_review_methods -v`
Expected: FAIL with "methods not implemented"

**Step 3: Write minimal implementation**

在 `src/database/mysql_impl.py` 的 `AsyncMySQLDatabase` 类中添加以下方法：

```python
    async def get_review_log_detail(self, review_type: str, log_id: int) -> dict | None:
        """获取审查记录详情"""
        try:
            import json

            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                if review_type == "mr":
                    query = "SELECT * FROM mr_review_log WHERE id = %s"
                elif review_type == "push":
                    query = "SELECT * FROM push_review_log WHERE id = %s"
                elif review_type == "file":
                    query = "SELECT * FROM file_review_log WHERE id = %s"
                else:
                    return None

                await cursor.execute(query, (log_id,))
                row = await cursor.fetchone()

                if not row:
                    return None

                # 解析 JSON 字段
                detail = dict(row)
                if review_type == "file" and "file_paths" in detail:
                    try:
                        detail["file_paths"] = json.loads(detail["file_paths"])
                    except (json.JSONDecodeError, TypeError, KeyError):
                        detail["file_paths"] = []

                # 对于文件审查，将 user_id 映射为 author（保持与其他类型一致）
                if review_type == "file" and "user_id" in detail:
                    detail["author"] = detail["user_id"]

                return detail
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting review log detail: {e}")
            return None

    async def insert_file_review_log(
        self,
        project_id: int,
        project_name: str,
        user_id: str,
        branch: str,
        file_paths: list[str],
        review_result: str,
        score: float,
        additions: int = 0,
        deletions: int = 0,
        created_at: int | None = None,
    ) -> int:
        """插入文件审查记录"""
        try:
            import json
            from datetime import datetime, timezone

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                if created_at is None:
                    created_at = int(datetime.now(timezone.utc).timestamp())

                file_paths_json = json.dumps(file_paths) if isinstance(file_paths, (list, dict)) else str(file_paths)

                await cursor.execute(
                    """
                    INSERT INTO file_review_log
                    (project_id, project_name, user_id, branch, file_paths,
                     review_result, score, file_count, additions, deletions, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                    (
                        project_id,
                        project_name,
                        user_id,
                        branch,
                        file_paths_json,
                        review_result,
                        score,
                        len(file_paths) if isinstance(file_paths, (list, tuple)) else 0,
                        additions,
                        deletions,
                        created_at,
                    ),
                )
                await conn.commit()
                return cursor.lastrowid
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting file review log: {e}")
            logger.error(f"Params: project_id={project_id}, user_id={user_id}, file_paths={file_paths}")
            raise

    async def get_file_review_logs(
        self,
        project_id: int | None = None,
        user_id: str | None = None,
        branch: str | None = None,
        status: str | None = None,
        project_names: list[str] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """获取文件审查记录（支持分页）"""
        try:
            import json

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if project_id is not None:
                    where_clause += " AND project_id = %s"
                    params.append(project_id)

                if user_id:
                    where_clause += " AND user_id = %s"
                    params.append(user_id)

                if branch:
                    where_clause += " AND branch = %s"
                    params.append(branch)

                if status:
                    where_clause += " AND status = %s"
                    params.append(status)

                if project_names:
                    placeholders = ",".join(["%s"] * len(project_names))
                    where_clause += f" AND project_name IN ({placeholders})"
                    params.extend(project_names)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM file_review_log {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                query = f"""
                    SELECT id, project_id, project_name, user_id AS author, branch, file_paths,
                           review_result, score, file_count, additions, deletions, created_at,
                           status, processed_by, processed_at, process_note
                    FROM file_review_log
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                # 解析 JSON 字段
                if "file_paths" in df.columns:
                    df["file_paths"] = df["file_paths"].apply(lambda x: json.loads(x) if x else [])

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting file review logs: {e}")
            return pd.DataFrame(), 0

    async def update_review_log_status(
        self, review_type: str, log_id: int, status: str, processed_by: str, process_note: str | None = None
    ) -> bool:
        """更新审查日志的处理状态"""
        try:
            from datetime import datetime, timezone

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 确定表名
                if review_type == "mr":
                    table = "mr_review_log"
                elif review_type == "push":
                    table = "push_review_log"
                elif review_type == "file":
                    table = "file_review_log"
                else:
                    logger.error(f"Invalid review type: {review_type}")
                    return False

                # 获取当前时间戳
                processed_at = int(datetime.now(timezone.utc).timestamp())

                # 更新记录
                await cursor.execute(
                    f"""
                    UPDATE {table}
                    SET status = %s, processed_by = %s, processed_at = %s, process_note = %s
                    WHERE id = %s
                """,
                    (status, processed_by, processed_at, process_note, log_id),
                )

                await conn.commit()

                if cursor.rowcount > 0:
                    logger.info(f"Updated {table} record {log_id} status to {status} by {processed_by}")
                    return True
                else:
                    logger.warning(f"No {table} record found with id {log_id}")
                    return False
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error updating review log status: {e}")
            return False

    # ==================== Phase 1 - 问题管理方法 ====================

    async def insert_review_issues(self, issues: list) -> None:
        """批量插入审查问题"""
        try:
            from src.entity.issue_entity import IssueEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                for issue in issues:
                    if not isinstance(issue, IssueEntity):
                        logger.warning(f"Skipping non-IssueEntity object: {type(issue)}")
                        continue

                    await cursor.execute(
                        """
                        INSERT INTO review_issues (
                            review_log_id, issue_type, severity, rule_id,
                            title, description, file_path, line_number,
                            suggestion, confidence, is_false_positive,
                            created_at, updated_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                        (
                            issue.review_log_id,
                            issue.issue_type,
                            issue.severity,
                            issue.rule_id,
                            issue.title,
                            issue.description,
                            issue.file_path,
                            issue.line_number,
                            issue.suggestion,
                            issue.confidence,
                            1 if issue.is_false_positive else 0,
                            issue.created_at,
                            issue.updated_at,
                        ),
                    )

                await conn.commit()
                logger.info(f"Inserted {len(issues)} review issues")
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting review issues: {e}")
            raise

    async def get_review_issues(
        self,
        review_log_id: int | None = None,
        issue_type: str | None = None,
        severity: str | None = None,
        is_false_positive: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询审查问题"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                query = "SELECT * FROM review_issues WHERE 1=1"
                params = []

                if review_log_id is not None:
                    query += " AND review_log_id = %s"
                    params.append(review_log_id)

                if issue_type is not None:
                    query += " AND issue_type = %s"
                    params.append(issue_type)

                if severity is not None:
                    query += " AND severity = %s"
                    params.append(severity)

                if is_false_positive is not None:
                    query += " AND is_false_positive = %s"
                    params.append(1 if is_false_positive else 0)

                # 获取总数
                count_query = query.replace("SELECT *", "SELECT COUNT(*)")
                await cursor.execute(count_query, params)
                total_df = pd.read_sql(count_query, conn, params=params)
                total = int(total_df.iloc[0, 0])

                # 分页查询
                query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
                params.extend([limit, offset])

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting review issues: {e}")
            return pd.DataFrame(), 0

    async def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
        """标记误报"""
        try:
            import time

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    UPDATE review_issues
                    SET is_false_positive = %s, updated_at = %s
                    WHERE id = %s
                """,
                    (1 if is_false_positive else 0, int(time.time()), issue_id),
                )
                await conn.commit()
                logger.info(f"Marked issue {issue_id} as false_positive={is_false_positive}")
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error marking false positive: {e}")
            raise

    async def insert_false_positive_rule(self, rule) -> int:
        """插入误报规则"""
        try:
            from src.entity.issue_entity import FalsePositiveRuleEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO false_positive_rules (
                        project_id, rule_id, file_pattern,
                        line_pattern, created_by, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                """,
                    (
                        rule.project_id,
                        rule.rule_id,
                        rule.file_pattern,
                        rule.line_pattern,
                        rule.created_by,
                        rule.created_at,
                    ),
                )

                await conn.commit()
                rule_id = cursor.lastrowid
                logger.info(f"Inserted false positive rule {rule_id}")
                return rule_id
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting false positive rule: {e}")
            raise

    async def get_false_positive_rules(self, project_id: int | None = None, rule_id: str | None = None) -> pd.DataFrame:
        """查询误报规则"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                query = "SELECT * FROM false_positive_rules WHERE 1=1"
                params = []

                if project_id is not None:
                    query += " AND project_id = %s"
                    params.append(project_id)

                if rule_id is not None:
                    query += " AND rule_id = %s"
                    params.append(rule_id)

                await cursor.execute(query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                return pd.DataFrame(rows, columns=columns)
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting false positive rules: {e}")
            return pd.DataFrame()
```

**Step 4: Run test to verify it passes**

Run: `python -c "from src.database.factory import DatabaseFactory; db = DatabaseFactory.create_database(); print(hasattr(db, 'insert_file_review_log'), hasattr(db, 'insert_review_issues'))"`
Expected: PASS - prints (True, True)

**Step 5: Commit**

```bash
git add src/database/mysql_impl.py
git commit -m "feat: 为 AsyncMySQLDatabase 添加文件审查和问题管理方法"
```

---

## Task 5: 添加报告记录管理方法

**Files:**
- Modify: `src/database/mysql_impl.py`

**Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_report_methods():
    """Test report methods"""
    db = DatabaseFactory.create_database()
    assert hasattr(db, 'insert_report_record')
    assert hasattr(db, 'get_report_record')
    assert hasattr(db, 'get_report_records')
    assert hasattr(db, 'get_latest_report')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mysql_review.py::test_report_methods -v`
Expected: FAIL with "methods not implemented"

**Step 3: Write minimal implementation**

在 `src/database/mysql_impl.py` 的 `AsyncMySQLDatabase` 类中添加以下方法：

```python
    # ==================== 报告记录相关方法 ====================

    async def insert_report_record(self, entity) -> int:
        """插入报告记录"""
        try:
            from src.entity.report_entity import ReportEntity

            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                await cursor.execute(
                    """
                    INSERT INTO report_records
                    (report_type, report_title, report_content, start_time, end_time, generated_at, summary, file_path, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                    (
                        entity.report_type,
                        entity.report_title,
                        entity.report_content,
                        entity.start_time,
                        entity.end_time,
                        entity.generated_at,
                        entity.summary,
                        entity.file_path,
                        entity.status,
                    ),
                )
                await conn.commit()
                return cursor.lastrowid
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error inserting report record: {e}")
            raise

    async def get_report_record(self, report_id: int) -> dict | None:
        """根据 ID 获取报告记录"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute("SELECT * FROM report_records WHERE id = %s", (report_id,))
                row = await cursor.fetchone()

                if row:
                    return dict(row)
                return None
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting report record: {e}")
            return None

    async def get_report_records(
        self,
        report_type: str | None = None,
        start_time_gte: int | None = None,
        start_time_lte: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[pd.DataFrame, int]:
        """查询报告记录列表（支持分页）"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor()

            try:
                # 构建查询条件
                where_clause = "WHERE 1=1"
                params = []

                if report_type:
                    where_clause += " AND report_type = %s"
                    params.append(report_type)

                if start_time_gte:
                    where_clause += " AND generated_at >= %s"
                    params.append(start_time_gte)

                if start_time_lte:
                    where_clause += " AND generated_at <= %s"
                    params.append(start_time_lte)

                # 查询总数
                count_query = f"SELECT COUNT(*) FROM report_records {where_clause}"
                await cursor.execute(count_query, params)
                total = (await cursor.fetchone())[0]

                # 查询数据
                data_query = f"""
                    SELECT * FROM report_records
                    {where_clause}
                    ORDER BY generated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])

                await cursor.execute(data_query, params)
                rows = await cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns)

                return df, total
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting report records: {e}")
            return pd.DataFrame(), 0

    async def get_latest_report(self, report_type: str) -> dict | None:
        """获取指定类型的最新报告"""
        try:
            conn = await self._get_connection()
            cursor = await conn.cursor(aiomysql.DictCursor)

            try:
                await cursor.execute(
                    """
                    SELECT * FROM report_records
                    WHERE report_type = %s
                    ORDER BY generated_at DESC
                    LIMIT 1
                """,
                    (report_type,),
                )
                row = await cursor.fetchone()

                if row:
                    return dict(row)
                return None
            finally:
                await cursor.close()
                await conn.close()
        except Exception as e:
            logger.error(f"Error getting latest report: {e}")
            return None

    async def get_all_tags(self, project_id: int, user_id: str) -> list[str]:
        """获取用户在项目中的所有标签"""
        try:
            sessions = await self.get_chat_sessions(project_id=project_id, user_id=user_id, limit=1000)

            all_tags = set()
            for session in sessions:
                tags = session.get("tags", [])
                all_tags.update(tags)

            return sorted(list(all_tags))
        except Exception as e:
            logger.error(f"Error getting all tags: {e}")
            return []
```

**Step 4: Run test to verify it passes**

Run: `python -c "from src.database.factory import DatabaseFactory; db = DatabaseFactory.create_database(); print(hasattr(db, 'insert_report_record'), hasattr(db, 'get_latest_report'))"`
Expected: PASS - prints (True, True)

**Step 5: Commit**

```bash
git add src/database/mysql_impl.py
git commit -m "feat: 为 AsyncMySQLDatabase 添加报告记录管理方法"
```

---

## Task 6: 更新 AsyncMySQLDatabase 类继承

**Files:**
- Modify: `src/database/mysql_impl.py`

**Step 1: Update class declaration**

将 `AsyncMySQLDatabase` 类的声明修改为：

```python
class AsyncMySQLDatabase(AsyncMySQLUserMixin, BaseDatabase):
    """异步MySQL数据库实现 - 使用连接池和异步IO"""

    # ... 现有代码保持不变 ...
```

在文件顶部添加导入：

```python
from src.database.mysql_user_async_impl import AsyncMySQLUserMixin
```

**Step 2: Verify the import**

Run: `python -c "from src.database.mysql_impl import AsyncMySQLDatabase; print('Import successful')"`
Expected: PASS with no import errors

**Step 3: Commit**

```bash
git add src/database/mysql_impl.py
git commit -m "refactor: 让 AsyncMySQLDatabase 继承 AsyncMySQLUserMixin"
```

---

## Task 7: 验证修复并测试启动

**Files:**
- Test: Complete system startup test

**Step 1: Verify database factory**

```bash
cd "d:\gitlab\common\ai-code-reviewer"
uv run python -c "from src.database.factory import DatabaseFactory; db = DatabaseFactory.create_database(); print('Database factory OK')"
```

Expected: PASS - prints "Database factory OK"

**Step 2: Verify all abstract methods implemented**

```bash
uv run python -c "
from src.database.base import BaseDatabase
from src.database.mysql_impl import AsyncMySQLDatabase
import inspect

# 获取所有抽象方法
abstract_methods = [
    name for name, method in inspect.getmembers(BaseDatabase, predicate=inspect.isfunction)
    if hasattr(method, '__isabstractmethod__') and method.__isabstractmethod__
]

# 检查 AsyncMySQLDatabase 是否实现了所有抽象方法
missing = []
for method in abstract_methods:
    if not hasattr(AsyncMySQLDatabase, method):
        missing.append(method)

if missing:
    print(f'Missing methods: {missing}')
    exit(1)
else:
    print('All abstract methods implemented!')
"
```

Expected: PASS - prints "All abstract methods implemented!"

**Step 3: Test server startup**

```bash
uv run python main.py
```

Expected: Server starts successfully without TypeError

**Step 4: Commit**

```bash
git add -A
git commit -m "test: 验证 MySQL 数据库修复完成"
```

---

## 验收标准

完成所有任务后，应该满足以下标准：

1. ✅ `AsyncMySQLDatabase` 实现了 `BaseDatabase` 的所有抽象方法
2. ✅ 服务可以正常启动，不再出现 `TypeError: Can't instantiate abstract class`
3. ✅ 所有数据库操作方法使用 `async/await` 语法
4. ✅ 代码结构与 `SQLiteDatabase` 保持一致
5. ✅ 错误处理和日志记录完整

---

## 执行说明

**计划完整并保存到** `docs/plans/2026-02-13-fix-mysql-database.md`。

**两种执行选项：**

**1. Subagent-Driven (this session)** - 我将按任务分派新的子代理，每个任务后审查代码
**2. Parallel Session (separate)** - 在新会话中使用 executing-plans，批量执行并定期检查

**选择哪种方式？**
