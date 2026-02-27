#!/usr/bin/env python3
"""
清空生产数据脚本

清空除项目和用户外的所有业务数据
保留: projects, users
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.factory import DatabaseFactory
from src.utils.log import logger


# 需要清空的表（按依赖关系排序，先清空子表）
TABLES_TO_CLEAR = [
    "chat_review_messages",    # 聊天消息（依赖会话）
    "chat_review_sessions",     # 聊天会话
    "review_issues",            # 审查问题
    "false_positive_rules",     # 误报规则
    "report_records",           # 报告记录
    "review_rules",             # 审查规则
    "review_strategies",        # 审查策略
    "mr_review_log",            # MR审查记录
    "push_review_log",          # Push审查记录
    "file_review_log",          # 文件审查记录
    "project_members",          # 项目成员
]


async def clear_table(db, table_name: str) -> bool:
    """清空指定表"""
    try:
        # 先检查表是否存在数据
        count_query = f"SELECT COUNT(*) as cnt FROM {table_name}"
        result = await db._fetch_one(count_query)
        count = result["cnt"] if result else 0

        if count == 0:
            logger.info(f"  ✓ {table_name}: 无数据，跳过")
            return True

        # 清空表
        truncate_query = f"TRUNCATE TABLE {table_name}"
        await db._execute(truncate_query)
        logger.info(f"  ✓ {table_name}: 已清空 {count} 条记录")
        return True

    except Exception as e:
        logger.error(f"  ✗ {table_name}: 清空失败 - {e}")
        return False


async def clear_all_data():
    """清空所有业务数据"""
    logger.info("=" * 60)
    logger.info("开始清空生产数据（保留 projects 和 users）")
    logger.info("=" * 60)

    try:
        # 初始化数据库连接
        db = DatabaseFactory.get_instance()
        if not db.database.is_connected:
            await db.connect()

        # 显示将被清空的表
        logger.info(f"\n将清空以下 {len(TABLES_TO_CLEAR)} 个表:")
        for table in TABLES_TO_CLEAR:
            logger.info(f"  - {table}")

        # 确认操作
        logger.warning("\n⚠️  警告：此操作将清空以上所有表的数据，且不可恢复！")
        logger.warning("请确保已在清空前备份重要数据。\n")

        # 执行清空操作
        success_count = 0
        failed_count = 0

        for table_name in TABLES_TO_CLEAR:
            if await clear_table(db, table_name):
                success_count += 1
            else:
                failed_count += 1

        # 显示结果
        logger.info("\n" + "=" * 60)
        logger.info(f"清空完成: 成功 {success_count} 个, 失败 {failed_count} 个")
        logger.info("=" * 60)

        return failed_count == 0

    except Exception as e:
        logger.error(f"清空数据失败: {e}")
        return False


async def show_remaining_data():
    """显示剩余数据统计"""
    try:
        db = DatabaseFactory.get_instance()
        if not db.database.is_connected:
            await db.connect()

        logger.info("\n剩余数据统计:")

        # 检查保留的表
        for table in ["projects", "users"]:
            try:
                count_query = f"SELECT COUNT(*) as cnt FROM {table}"
                result = await db._fetch_one(count_query)
                count = result["cnt"] if result else 0
                logger.info(f"  ✓ {table}: {count} 条记录（已保留）")
            except:
                pass

        # 检查已清空的表
        logger.info("\n已清空的表:")
        for table in TABLES_TO_CLEAR:
            try:
                count_query = f"SELECT COUNT(*) as cnt FROM {table}"
                result = await db._fetch_one(count_query)
                count = result["cnt"] if result else 0
                status = "✓ 空表" if count == 0 else f"✗ 还有 {count} 条"
                logger.info(f"  {status} - {table}")
            except Exception as e:
                logger.info(f"  ? 无法检查 {table}: {e}")

    except Exception as e:
        logger.error(f"显示统计失败: {e}")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("AI Code Reviewer - 数据清空工具")
    print("=" * 60 + "\n")

    result = asyncio.run(clear_all_data())

    if result:
        asyncio.run(show_remaining_data())
        logger.info("\n✅ 数据清空成功！")
        sys.exit(0)
    else:
        logger.error("\n❌ 数据清空失败，请检查日志！")
        sys.exit(1)
