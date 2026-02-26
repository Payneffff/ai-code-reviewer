"""
SQLite to MySQL data migration script
将 SQLite 数据迁移到 MySQL 的脚本
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv("config/.env")

from src.database.mysql_impl import MySQLDatabase
from src.database.sqlite_impl import SQLiteDatabase
from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.utils.log import logger


def migrate_data():
    """将 SQLite 数据迁移到 MySQL"""
    logger.info("=" * 60)
    logger.info("开始数据迁移：SQLite -> MySQL")
    logger.info("=" * 60)

    # 1. 连接源数据库 (SQLite)
    logger.info("步骤 1/5: 连接源数据库 (SQLite)...")
    sqlite_db = SQLiteDatabase("data/data.db")
    logger.info("✓ SQLite 数据库连接成功")

    # 2. 连接目标数据库 (MySQL)
    logger.info("步骤 2/5: 连接目标数据库 (MySQL)...")
    mysql_db = MySQLDatabase(
        host=os.getenv("MYSQL_HOST"),
        port=int(os.getenv("MYSQL_PORT")),
        username=os.getenv("MYSQL_USERNAME"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
    )
    logger.info("✓ MySQL 数据库连接成功")

    # 3. 初始化 MySQL 表结构
    logger.info("步骤 3/5: 初始化 MySQL 表结构...")
    mysql_db.init_db()

    # 4. 导出并迁移 MR 审查记录
    logger.info("步骤 4/5: 迁移 MR 审查记录...")
    mr_df = sqlite_db.get_mr_review_logs()
    mr_count = len(mr_df)
    logger.info(f"找到 {mr_count} 条 MR 记录")

    if mr_count > 0:
        for idx, row in mr_df.iterrows():
            entity = MergeRequestReviewEntity(
                project_name=row["project_name"],
                author=row["author"],
                source_branch=row["source_branch"],
                target_branch=row["target_branch"],
                updated_at=row["updated_at"],
                commits=[],  # 迁移时无法还原 commits
                score=row["score"],
                url=row["url"],
                review_result=row["review_result"],
                url_slug="",
                webhook_data={},
                additions=int(row["additions"]) if "additions" in row else 0,
                deletions=int(row["deletions"]) if "deletions" in row else 0,
            )
            mysql_db.insert_mr_review_log(entity)
            if (idx + 1) % 100 == 0:
                logger.info(f"  已迁移 {idx + 1}/{mr_count} 条 MR 记录")
        logger.info(f"✓ MR 记录迁移完成: {mr_count} 条")
    else:
        logger.info("  没有 MR 记录需要迁移")

    # 5. 导出并迁移 Push 审查记录
    logger.info("步骤 5/5: 迁移 Push 审查记录...")
    push_df = sqlite_db.get_push_review_logs()
    push_count = len(push_df)
    logger.info(f"找到 {push_count} 条 Push 记录")

    if push_count > 0:
        for idx, row in push_df.iterrows():
            entity = PushReviewEntity(
                project_name=row["project_name"],
                author=row["author"],
                branch=row["branch"],
                updated_at=row["updated_at"],
                commits=[],  # 迁移时无法还原 commits
                score=row["score"],
                review_result=row["review_result"],
                url_slug="",
                webhook_data={},
                additions=int(row["additions"]) if "additions" in row else 0,
                deletions=int(row["deletions"]) if "deletions" in row else 0,
            )
            mysql_db.insert_push_review_log(entity)
            if (idx + 1) % 100 == 0:
                logger.info(f"  已迁移 {idx + 1}/{push_count} 条 Push 记录")
        logger.info(f"✓ Push 记录迁移完成: {push_count} 条")
    else:
        logger.info("  没有 Push 记录需要迁移")

    logger.info("=" * 60)
    logger.info("数据迁移完成！")
    logger.info(f"  - MR 记录: {mr_count} 条")
    logger.info(f"  - Push 记录: {push_count} 条")
    logger.info(f"  - 总计: {mr_count + push_count} 条")
    logger.info("=" * 60)
    logger.info("\n下一步:")
    logger.info("1. 修改 config/.env 中的 DATABASE_TYPE=mysql")
    logger.info("2. 重启应用：python api.py 和 python ui_server.py")
    logger.info("3. 应用将使用 MySQL 数据库")


if __name__ == "__main__":
    try:
        migrate_data()
    except Exception as e:
        logger.error(f"数据迁移失败: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
