"""
Create MySQL database
创建 MySQL 数据库脚本
"""

import os

import pymysql
from dotenv import load_dotenv

from src.utils.log import logger

load_dotenv("config/.env")


def create_mysql_database():
    """创建 MySQL 数据库"""
    logger.info("正在创建 MySQL 数据库...")

    try:
        # 连接到 MySQL 服务器（不指定数据库）
        conn = pymysql.connect(
            host=os.getenv("MYSQL_HOST"),
            port=int(os.getenv("MYSQL_PORT")),
            user=os.getenv("MYSQL_USERNAME"),
            password=os.getenv("MYSQL_PASSWORD"),
            charset="utf8mb4",
        )
        cursor = conn.cursor()

        db_name = os.getenv("MYSQL_DATABASE")

        # 检查数据库是否已存在
        cursor.execute(f"SHOW DATABASES LIKE '{db_name}'")
        result = cursor.fetchone()

        if result:
            logger.info(f"数据库 '{db_name}' 已存在，跳过创建")
        else:
            # 创建数据库
            cursor.execute(f"CREATE DATABASE {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            logger.info(f"✓ 成功创建数据库: {db_name}")

        conn.close()
        return True

    except Exception as e:
        logger.error(f"创建数据库失败: {e}")
        return False


if __name__ == "__main__":
    import sys

    # 检查必需的环境变量
    required_vars = ["MYSQL_HOST", "MYSQL_PORT", "MYSQL_USERNAME", "MYSQL_PASSWORD", "MYSQL_DATABASE"]
    missing = [var for var in required_vars if not os.getenv(var)]

    if missing:
        logger.error(f"缺少必需的环境变量: {', '.join(missing)}")
        logger.error("请确保 config/.env 中配置了 MySQL 连接信息")
        sys.exit(1)

    logger.info("=" * 60)
    logger.info("MySQL 数据库创建工具")
    logger.info("=" * 60)
    logger.info(f"主机: {os.getenv('MYSQL_HOST')}:{os.getenv('MYSQL_PORT')}")
    logger.info(f"数据库: {os.getenv('MYSQL_DATABASE')}")
    logger.info("-" * 60)

    if create_mysql_database():
        logger.info("=" * 60)
        logger.info("数据库准备就绪！")
        logger.info("=" * 60)
        logger.info("\n下一步:")
        logger.info("1. 运行数据库初始化（导入表结构）：")
        logger.info("   python -c 'from src.service.review_service import ReviewService; ReviewService.init_db()'")
        logger.info("\n2. 如果需要迁移旧数据，运行:")
        logger.info("   python scripts/migration/migrate_sqlite_to_mysql.py")
    else:
        logger.error("数据库创建失败")
        sys.exit(1)
