# MySQL 数据库迁移指南

## 📋 目录

1. [当前实现方式](#当前实现方式)
2. [新迁移系统](#新迁移系统)
3. [使用方法](#使用方法)
4. [最佳实践](#最佳实践)
5. [常见问题](#常见问题)

---

## 当前实现方式

### 📌 现状：手动检测 + 动态 ALTER TABLE

当前项目在 `src/database/mysql_impl.py` 的 `init_db()` 方法中使用以下策略：

```python
def init_db(self) -> None:
    """初始化数据库表结构"""
    try:
        conn = self._get_connection()
        cursor = conn.cursor()

        # 1. 创建表（IF NOT EXISTS 自动跳过已存在的表）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL UNIQUE,
                ...
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')

        # 2. 检查并添加缺失的列
        cursor.execute("SHOW COLUMNS FROM projects")
        project_columns = [col[0] for col in cursor.fetchall()]

        if 'language' not in project_columns:
            cursor.execute("ALTER TABLE projects ADD COLUMN language VARCHAR(100)")
            logger.info("Added language column to projects table")
```

### ✅ 优点

- **简单直接**：无需额外工具
- **自动执行**：每次启动自动检查并更新
- **向后兼容**：老数据库自动升级到新结构
- **无需手动操作**：开发者和运维人员无需关心

### ❌ 缺点

1. **init_db() 臃肿**：所有历史迁移堆积在一个方法中
2. **没有版本管理**：无法追踪数据库当前版本
3. **无法回滚**：出现错误时无法回退
4. **性能问题**：每次启动都执行 `SHOW COLUMNS` 检查
5. **不便于维护**：添加新字段需要修改多处代码

---

## 新迁移系统

### 🎯 设计理念

基于 **版本化迁移** 的设计思想，引入专业的数据库迁移管理器。

**核心特性**：
- ✅ 版本追踪（schema_migrations 表）
- ✅ 自动执行未执行的迁移
- ✅ 支持回滚（rollback）
- ✅ 分离关注点（init_db 只负责创建表）
- ✅ 幂等性（多次运行结果一致）

### 📁 文件结构

```
src/database/
├── mysql_impl.py              # MySQL 实现（保持原有逻辑）
├── mysql_migrations.py         # ✨ 新增：迁移管理器
└── migration_history.sql        # 可选：迁移历史记录
```

### 🔑 核心组件

#### 1. 迁移管理器

```python
class MySQLMigration:
    """MySQL 数据库迁移管理器"""

    def __init__(self, cursor):
        self.cursor = cursor
        self.migrations = {
            'v1.1': self.migration_v1_1,
            'v1.2': self.migration_v1_2,
            'v1.3': self.migration_v1_3,
            # ... 更多版本
        }

    def run_migrations(self):
        """执行所有待执行的迁移"""
        applied = self._get_applied_migrations()

        for version in sorted(self.migrations.keys()):
            if version not in applied:
                self.migrations[version]()  # 执行迁移
                self._record_migration(version)
```

#### 2. 迁移历史表

```sql
CREATE TABLE schema_migrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    version VARCHAR(20) NOT NULL UNIQUE,  -- 迁移版本（如 v1.1）
    applied_at BIGINT DEFAULT (UNIX_TIMESTAMP()),
    description TEXT                         -- 迁移说明
);
```

#### 3. 版本化迁移函数

每个迁移都是独立的函数，包含版本号和文档：

```python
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
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            ...
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    ''')
```

---

## 使用方法

### 方案一：渐进式迁移（推荐）

**适用场景**：现有项目，逐步迁移到新系统

#### 步骤 1：保持现有代码不变

`mysql_impl.py` 的 `init_db()` 保持原样，继续使用手动检测方式。

#### 步骤 2：引入迁移系统

在应用启动时，额外调用迁移系统：

```python
# app.py 或主启动文件

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("FastAPI 应用启动中...")

    # 初始化数据库
    from src.database.factory import DatabaseFactory

    db = DatabaseFactory.create_database()
    db.init_db()  # 原有逻辑保持不变

    # 新增：运行版本化迁移（自动处理增量更新）
    if os.environ.get("DB_TYPE") == "mysql":
        from src.database.mysql_migrations import run_mysql_migrations

        # 获取 MySQL 连接并运行迁移
        mysql_db = db  # 假设 db 就是 MySQLDatabase 实例
        conn = mysql_db._get_connection()
        cursor = conn.cursor()

        try:
            run_mysql_migrations(cursor)
            logger.info("MySQL migrations completed")
        finally:
            cursor.close()
            conn.close()

    yield

    # 关闭时执行
    logger.info("FastAPI 应用关闭中...")
```

#### 步骤 3：添加新迁移

当需要新增表结构时，在 `mysql_migrations.py` 中添加新版本：

```python
# 1. 在 migrations 字典中注册新版本
self.migrations = {
    'v1.1': self.migration_v1_1,
    'v1.2': self.migration_v1_2,
    'v1.3': self.migration_v1_3,
    'v1.4': self.migration_v1_4,
    'v1.5': self.migration_v1_5,
    'v1.6': self.migration_v1_6,  # ✨ 新增
}

# 2. 实现迁移函数
def migration_v1_6(self):
    """
    v1.6 - 添加审计日志功能

    变更内容：
    - 创建 audit_logs 表
    - 为所有表添加审计字段
    """
    # 创建审计日志表
    self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            action VARCHAR(50) NOT NULL,
            table_name VARCHAR(100),
            record_id INT,
            old_values JSON,
            new_values JSON,
            created_at BIGINT DEFAULT (UNIX_TIMESTAMP()),
            INDEX idx_user_action (user_id, action),
            INDEX idx_table_record (table_name, record_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    ''')
```

---

### 方案二：完全替换（激进）

**适用场景**：新项目或可以停机维护

#### 修改 init_db() 方法

```python
def init_db(self) -> None:
    """初始化数据库表结构"""
    try:
        conn = self._get_connection()
        cursor = conn.cursor()

        # ===== 方式一：只运行迁移（推荐）=====
        from src.database.mysql_migrations import run_mysql_migrations
        run_mysql_migrations(cursor)

        # ===== 方式二：创建表 + 迁移 =====
        # 注意：创建表的 SQL 已经在迁移函数中
        # 这里只需要运行迁移即可

        logger.info("MySQL database initialized successfully")

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
```

---

## 最佳实践

### 📝 命名规范

**迁移版本号**：
- 格式：`v{major}.{minor}` （如 v1.1, v1.2）
- 每次表结构变更都应递增版本号
- 主版本号（major）：重大架构变更
- 次版本号（minor）：功能新增或优化

**迁移函数命名**：
```python
def migration_v{major}_{minor}(self):
    """v{major}.{minor} - 简短描述

    详细说明：
    - 变更1
    - 变更2
    """
```

### 🔒 安全原则

1. **永远不删除列或表**
   - 使用 `ALTER TABLE ... ADD COLUMN`
   - 删除操作应在单独的维护窗口进行

2. **提供默认值**
   ```sql
   ALTER TABLE users ADD COLUMN phone VARCHAR(20) DEFAULT ''
   ```

3. **先检查后执行**
   ```python
   cursor.execute("SHOW COLUMNS FROM users")
   if 'phone' not in [col[0] for col in cursor.fetchall()]:
       cursor.execute("ALTER TABLE users ADD COLUMN phone VARCHAR(20)")
   ```

4. **使用事务**
   ```python
   conn.begin()
   try:
       # 执行迁移
       cursor.execute(...)
       conn.commit()
   except Exception as e:
       conn.rollback()
       raise
   ```

### 📊 测试策略

**本地开发环境**：
```bash
# 1. 备份数据库
mysqldump -u root -p code_review > backup.sql

# 2. 运行迁移
python main.py

# 3. 验证结果
mysql -u root -p code_review -e "SHOW TABLES;"
mysql -u root -p code_review -e "SELECT * FROM schema_migrations;"
```

**生产环境**：
1. 在测试环境先执行迁移
2. 验证应用功能正常
3. 备份生产数据库
4. 在低峰期执行迁移
5. 监控应用日志

---

## 常见问题

### Q1: 如何查看当前数据库版本？

```sql
SELECT * FROM schema_migrations ORDER BY applied_at DESC;
```

### Q2: 如何回滚迁移？

**方案一：手动回滚**
```sql
-- 回滚 v1.3（删除添加的表）
DROP TABLE IF EXISTS review_issues;
DROP TABLE IF EXISTS false_positive_rules;

-- 记录回滚
DELETE FROM schema_migrations WHERE version = 'v1.3';
```

**方案二：实现 rollback 函数**
```python
def rollback_v1_3(self):
    """回滚 v1.3 迁移"""
    self.cursor.execute("DROP TABLE IF EXISTS review_issues")
    self.cursor.execute("DROP TABLE IF EXISTS false_positive_rules")
    logger.info("Rolled back migration v1.3")

# 使用
migration = MySQLMigration(cursor)
migration.rollback_v1_3()
migration._remove_migration_record('v1.3')
```

### Q3: 迁移执行失败怎么办？

**步骤**：
1. 检查错误日志
2. 修复迁移脚本中的问题
3. 手动回滚已执行的部分
4. 重新执行迁移

### Q4: 如何添加索引？

**在迁移函数中添加**：
```python
def migration_v1_4(self):
    """v1.4 - 添加数据库索引"""

    def index_exists(table_name, index_name):
        self.cursor.execute(f'SHOW INDEX FROM {table_name} WHERE Key_name = %s', (index_name,))
        return self.cursor.fetchone() is not None

    if not index_exists('users', 'idx_username'):
        self.cursor.execute("CREATE INDEX idx_username ON users(username)")
        logger.info("Created index idx_username")
```

### Q5: 如何处理大量数据迁移？

**方案：分批处理**
```python
def migration_v2_0(self):
    """v2.0 - 数据迁移（示例）"""

    # 分批更新数据（每批 1000 条）
    batch_size = 1000
    offset = 0

    while True:
        self.cursor.execute('''
            SELECT id FROM users
            LIMIT %s OFFSET %s
        ''', (batch_size, offset))

        rows = self.cursor.fetchall()
        if not rows:
            break

        # 处理这批数据
        for row in rows:
            user_id = row[0]
            # ... 执行迁移逻辑

        self.cursor.connection.commit()
        offset += batch_size
        logger.info(f"Migrated {offset} records")
```

---

## 附录：快速参考

### 添加新表

```python
def migration_v1_7(self):
    """v1.7 - 添加新功能"""
    self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS new_feature (
            id INT AUTO_INCREMENT PRIMARY KEY,
            ...
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    ''')
```

### 添加新列

```python
def migration_v1_8(self):
    """v1.8 - 扩展表字段"""
    self.cursor.execute("SHOW COLUMNS FROM projects")
    columns = [col[0] for col in self.cursor.fetchall()]

    if 'new_field' not in columns:
        self.cursor.execute("ALTER TABLE projects ADD COLUMN new_field VARCHAR(255)")
```

### 添加索引

```python
def migration_v1_9(self):
    """v1.9 - 性能优化"""
    self.cursor.execute("CREATE INDEX idx_name ON table(column)")
```

### 修改列类型

```python
def migration_v2_0(self):
    """v2.0 - 字段类型升级"""
    self.cursor.execute("ALTER TABLE users MODIFY COLUMN phone VARCHAR(20)")
```

---

**文档维护**: 随着项目演进持续更新
**问题反馈**: 请在项目中提交 Issue
