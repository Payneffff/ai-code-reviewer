"""
MySQL 数据库迁移脚本
MySQL Database Migration Scripts

版本说明：
- v1.0: 初始表结构
- v1.1: 添加文件审查和对话审查功能
- v1.2: 添加用户权限系统
- v1.3: 添加智能审查分类功能
- v1.4: 添加数据库索引优化

使用方法：
1. 在 init_db() 中调用 run_migrations()
2. 新增迁移时创建版本化的迁移函数
3. 每个版本都有对应的 forward() 和 rollback() 方法
"""

from typing import Callable
from src.utils.log import logger


class MySQLMigration:
    """MySQL 数据库迁移管理器"""

    def __init__(self, cursor):
        """
        初始化迁移管理器

        Args:
            cursor: MySQL 游标对象
        """
        self.cursor = cursor
        self.migrations = {
            'v1.1': self.migration_v1_1,
            'v1.2': self.migration_v1_2,
            'v1.3': self.migration_v1_3,
            'v1.4': self.migration_v1_4,
            'v1.5': self.migration_v1_5,
        }

    def _create_migration_history_table(self):
        """创建迁移历史表（记录已执行的迁移）"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS schema_migrations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                version VARCHAR(20) NOT NULL UNIQUE,
                applied_at BIGINT DEFAULT (UNIX_TIMESTAMP()),
                description TEXT
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据库迁移历史'
        ''')

    def _get_applied_migrations(self) -> set:
        """获取已应用的迁移版本"""
        self.cursor.execute("SELECT version FROM schema_migrations")
        return {row[0] for row in self.cursor.fetchall()}

    def _record_migration(self, version: str, description: str = ''):
        """记录已执行的迁移"""
        self.cursor.execute('''
            INSERT INTO schema_migrations (version, description)
            VALUES (%s, %s)
        ''', (version, description))

    def run_migrations(self):
        """执行所有待执行的迁移"""
        try:
            # 确保迁移历史表存在
            self._create_migration_history_table()

            # 获取已执行的迁移
            applied = self._get_applied_migrations()

            # 执行未执行的迁移
            for version in sorted(self.migrations.keys()):
                if version not in applied:
                    logger.info(f"Applying migration: {version}")
                    migration_func = self.migrations[version]
                    migration_func()
                    self._record_migration(version, migration_func.__doc__)
                    logger.info(f"Migration {version} applied successfully")
                else:
                    logger.debug(f"Migration {version} already applied")

        except Exception as e:
            logger.error(f"Migration failed: {e}")
            raise

    # ==================== 具体迁移函数 ====================

    def migration_v1_1(self):
        """
        v1.1 - 添加文件审查和对话审查功能

        变更内容：
        - 创建 file_review_log 表
        - 创建 chat_review_sessions 表
        - 创建 chat_review_messages 表
        - 为 projects 表添加 language 和 architecture 字段
        """
        # 创建 file_review_log 表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_review_log (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                project_id INT NOT NULL COMMENT '项目 ID',
                project_name VARCHAR(255) NOT NULL COMMENT '项目名称',
                user_id VARCHAR(100) NOT NULL COMMENT '用户 ID',
                branch VARCHAR(255) NOT NULL COMMENT '分支名称',
                file_paths TEXT NOT NULL COMMENT '文件路径列表（JSON）',
                review_result TEXT COMMENT '审查结果内容',
                score FLOAT COMMENT '审查分数（0-100）',
                file_count INT DEFAULT 1 COMMENT '文件数量',
                additions INT DEFAULT 0 COMMENT '新增行数',
                deletions INT DEFAULT 0 COMMENT '删除行数',
                created_at BIGINT DEFAULT (UNIX_TIMESTAMP()) COMMENT '创建时间戳',
                status VARCHAR(50) DEFAULT 'pending' COMMENT '处理状态',
                processed_by VARCHAR(100) COMMENT '处理人',
                processed_at BIGINT COMMENT '处理时间',
                process_note TEXT COMMENT '处理备注',
                INDEX idx_file_review_project (project_id),
                INDEX idx_file_review_created (created_at DESC),
                INDEX idx_file_review_user (user_id),
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文件审查记录表'
        ''')

        # 检查并添加 projects 表新字段
        self.cursor.execute("SHOW COLUMNS FROM projects")
        project_columns = [col[0] for col in self.cursor.fetchall()]

        if 'language' not in project_columns:
            self.cursor.execute("ALTER TABLE projects ADD COLUMN language VARCHAR(100)")
            logger.info("Added language column to projects table")

        if 'architecture' not in project_columns:
            self.cursor.execute("ALTER TABLE projects ADD COLUMN architecture VARCHAR(100)")
            logger.info("Added architecture column to projects table")

        # 创建对话审查表（单独的数据库，此处跳过）
        # 实际使用时在 init_chat_review_db() 中创建

    def migration_v1_2(self):
        """
        v1.2 - 添加用户权限系统

        变更内容：
        - 创建 users 表
        - 创建 project_members 表
        """
        # 创建 users 表
        self.cursor.execute('''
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
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表'
        ''')

        # 创建 project_members 表
        self.cursor.execute('''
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
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目成员关系表'
        ''')

        # 创建默认管理员用户
        self.cursor.execute("SELECT COUNT(*) as cnt FROM users")
        count_result = self.cursor.fetchone()

        if count_result and count_result[0] == 0:
            import bcrypt
            import time

            # 生成管理员密码哈希（admin123）
            password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

            self.cursor.execute('''
                INSERT INTO users (username, password_hash, full_name, role, is_active, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', (
                'admin',
                password_hash,
                '系统管理员',
                'admin',
                1,
                int(time.time()),
                int(time.time())
            ))
            logger.info("Default admin user created (username: admin, password: admin123)")

    def migration_v1_3(self):
        """
        v1.3 - 添加智能审查分类功能

        变更内容：
        - 创建 review_issues 表
        - 创建 false_positive_rules 表
        """
        # 创建 review_issues 表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS review_issues (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                review_log_id INT NOT NULL COMMENT '关联的审查记录 ID',
                issue_type VARCHAR(20) NOT NULL COMMENT '问题类型',
                severity VARCHAR(10) NOT NULL COMMENT '严重程度',
                rule_id VARCHAR(50) COMMENT '规则 ID',
                title VARCHAR(200) COMMENT '问题标题',
                description TEXT COMMENT '问题描述',
                file_path VARCHAR(500) COMMENT '文件路径',
                line_number INT COMMENT '行号',
                suggestion TEXT COMMENT '修复建议',
                confidence DECIMAL(3,2) COMMENT '置信度（0.00-1.00）',
                is_false_positive TINYINT(1) DEFAULT 0 COMMENT '是否误报',
                created_at INT DEFAULT 0 COMMENT '创建时间戳',
                updated_at INT DEFAULT 0 COMMENT '更新时间戳',
                INDEX idx_review_log (review_log_id),
                INDEX idx_type_severity (issue_type, severity),
                FOREIGN KEY (review_log_id) REFERENCES mr_review_log(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审查问题表'
        ''')

        # 创建 false_positive_rules 表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS false_positive_rules (
                id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                project_id INT COMMENT '项目 ID（NULL 表示全局规则）',
                rule_id VARCHAR(50) NOT NULL COMMENT '规则 ID',
                file_pattern VARCHAR(200) COMMENT '文件路径模式（正则）',
                line_pattern VARCHAR(500) COMMENT '代码行模式（正则）',
                created_by INT COMMENT '创建人用户 ID',
                created_at INT DEFAULT 0 COMMENT '创建时间戳',
                INDEX idx_project_rule (project_id, rule_id),
                FOREIGN KEY (project_id) REFERENCES projects(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='误报规则表'
        ''')

    def migration_v1_4(self):
        """
        v1.4 - 添加数据库索引优化

        变更内容：
        - 为 users 表添加索引
        - 为审查记录表添加索引
        - 为 project_members 表添加索引
        """
        # 检查索引是否存在（MySQL 没有简单的 IF NOT EXISTS 语法）
        def index_exists(table_name, index_name):
            """检查索引是否存在"""
            self.cursor.execute(f'''
                SHOW INDEX FROM {table_name} WHERE Key_name = %s
            ''', (index_name,))
            return self.cursor.fetchone() is not None

        # users 表索引
        if not index_exists('users', 'idx_username'):
            self.cursor.execute("CREATE INDEX idx_username ON users(username)")
            logger.info("Created index idx_username on users")

        if not index_exists('users', 'idx_role'):
            self.cursor.execute("CREATE INDEX idx_role ON users(role)")
            logger.info("Created index idx_role on users")

        if not index_exists('users', 'idx_is_active'):
            self.cursor.execute("CREATE INDEX idx_is_active ON users(is_active)")
            logger.info("Created index idx_is_active on users")

        if not index_exists('users', 'idx_created_at'):
            self.cursor.execute("CREATE INDEX idx_created_at ON users(created_at DESC)")
            logger.info("Created index idx_created_at on users")

        # mr_review_log 表索引
        if not index_exists('mr_review_log', 'idx_mr_project'):
            self.cursor.execute("CREATE INDEX idx_mr_project ON mr_review_log(project_name)")
            logger.info("Created index idx_mr_project on mr_review_log")

        # push_review_log 表索引
        if not index_exists('push_review_log', 'idx_push_project'):
            self.cursor.execute("CREATE INDEX idx_push_project ON push_review_log(project_name)")
            logger.info("Created index idx_push_project on push_review_log")

    def migration_v1_5(self):
        """
        v1.5 - 添加自定义提示词功能

        变更内容：
        - 为 projects 表添加自定义提示词字段
        """
        self.cursor.execute("SHOW COLUMNS FROM projects")
        project_columns = [col[0] for col in self.cursor.fetchall()]

        if 'custom_system_prompt' not in project_columns:
            self.cursor.execute("ALTER TABLE projects ADD COLUMN custom_system_prompt TEXT")
            logger.info("Added custom_system_prompt column to projects table")

        if 'custom_user_prompt' not in project_columns:
            self.cursor.execute("ALTER TABLE projects ADD COLUMN custom_user_prompt TEXT")
            logger.info("Added custom_user_prompt column to projects table")

        if 'use_custom_prompt' not in project_columns:
            self.cursor.execute("ALTER TABLE projects ADD COLUMN use_custom_prompt TINYINT(1) DEFAULT 0")
            logger.info("Added use_custom_prompt column to projects table")


def run_mysql_migrations(cursor):
    """
    运行 MySQL 数据库迁移

    Args:
        cursor: MySQL 游标对象

    Usage:
        在 init_db() 方法中调用：
        from src.database.mysql_migrations import run_mysql_migrations

        def init_db(self):
            conn = self._get_connection()
            cursor = conn.cursor()

            try:
                # 运行迁移
                run_mysql_migrations(cursor)

                # 创建基础表（IF NOT EXISTS 会自动跳过已存在的表）
                # ...

            finally:
                cursor.close()
                conn.close()
    """
    migration = MySQLMigration(cursor)
    migration.run_migrations()
