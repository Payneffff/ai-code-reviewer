"""
恢复历史审查问题数据
从 push_review_log 和 file_review_log 中读取 review_result，重新分类并存储到 review_issues 表
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.database.factory import DatabaseFactory
from src.database import IssueEntity
from src.utils.issue_classifier import IssueClassifier
from src.utils.log import logger


async def restore_push_reviews():
    """恢复 push_review_log 中的问题数据"""
    db = DatabaseFactory.create_database()
    if not db.database.is_connected:
        await db.connect()

    classifier = IssueClassifier()

    # 获取所有有 review_result 的记录
    query = """
        SELECT id, project_name, author, review_result, updated_at
        FROM push_review_log
        WHERE review_result IS NOT NULL AND review_result != ''
    """
    rows = await db.database.fetch_all(query)

    logger.info(f"找到 {len(rows)} 条 push_review_log 记录需要处理")

    restored_count = 0
    total_issues = 0

    for row in rows:
        log_id = row["id"]
        project_name = row["project_name"]
        author = row["author"]
        review_result = row["review_result"]
        updated_at = row["updated_at"]

        # 检查是否已经处理过
        check_query = "SELECT COUNT(*) as cnt FROM review_issues WHERE review_log_id = :log_id"
        exists = await db.database.fetch_one(check_query, {"log_id": log_id})
        if exists and exists[0] > 0:
            logger.debug(f"记录 {log_id} 已处理，跳过")
            continue

        # 分类问题
        issues = classifier.classify(review_result, file_path="")

        if issues:
            # 转换为实体
            entities = [
                IssueEntity(
                    review_log_id=log_id,
                    issue_type=issue.get("issue_type", "best_practice"),
                    severity=issue.get("severity", "info"),
                    rule_id=issue.get("rule_id"),
                    title=issue.get("title", "代码审查建议"),
                    description=issue.get("description"),
                    file_path=issue.get("file_path"),
                    line_number=issue.get("line_number"),
                    suggestion=issue.get("suggestion"),
                    confidence=issue.get("confidence"),
                )
                for issue in issues
            ]

            # 存储到数据库
            await db.insert_review_issues(entities)
            total_issues += len(entities)
            restored_count += 1

            logger.info(f"✓ [{project_name}/{author}] 恢复 {len(entities)} 个问题 (log_id={log_id})")
        else:
            logger.warning(f"⚠ [{project_name}/{author}] 未识别到问题 (log_id={log_id})")

    logger.info(f"\nPush 审查恢复完成: {restored_count}/{len(rows)} 条记录, 共 {total_issues} 个问题")
    return restored_count, total_issues


async def restore_file_reviews():
    """恢复 file_review_log 中的问题数据"""
    db = DatabaseFactory.create_database()
    classifier = IssueClassifier()

    # 获取所有有 review_result 的记录
    # 注意：file_review_log 可能字段不同，需要先检查表结构
    try:
        query = """
            SELECT id, file_paths, review_result, updated_at
            FROM file_review_log
            WHERE review_result IS NOT NULL AND review_result != ''
        """
        rows = await db.database.fetch_all(query)
    except Exception as e:
        logger.warning(f"file_review_log 表结构可能不同，跳过: {e}")
        return 0, 0

    logger.info(f"找到 {len(rows)} 条 file_review_log 记录需要处理")

    restored_count = 0
    total_issues = 0

    for row in rows:
        log_id = row["id"]
        file_paths = row.get("file_paths", "")
        review_result = row["review_result"]

        # 检查是否已经处理过
        check_query = "SELECT COUNT(*) as cnt FROM review_issues WHERE review_log_id = :log_id"
        exists = await db.database.fetch_one(check_query, {"log_id": log_id})
        if exists and exists[0] > 0:
            logger.debug(f"记录 {log_id} 已处理，跳过")
            continue

        # 分类问题
        issues = classifier.classify(review_result, file_path=file_paths or "")

        if issues:
            # 转换为实体
            entities = [
                IssueEntity(
                    review_log_id=log_id,
                    issue_type=issue.get("issue_type", "best_practice"),
                    severity=issue.get("severity", "info"),
                    rule_id=issue.get("rule_id"),
                    title=issue.get("title", "代码审查建议"),
                    description=issue.get("description"),
                    file_path=issue.get("file_path") or file_paths,
                    line_number=issue.get("line_number"),
                    suggestion=issue.get("suggestion"),
                    confidence=issue.get("confidence"),
                )
                for issue in issues
            ]

            # 存储到数据库
            await db.insert_review_issues(entities)
            total_issues += len(entities)
            restored_count += 1

            logger.info(f"✓ [文件审查] 恢复 {len(entities)} 个问题 (log_id={log_id})")
        else:
            logger.warning(f"⚠ [文件审查] 未识别到问题 (log_id={log_id})")

    logger.info(f"\n文件审查恢复完成: {restored_count}/{len(rows)} 条记录, 共 {total_issues} 个问题")
    return restored_count, total_issues


async def main():
    """主函数"""
    logger.info("=" * 50)
    logger.info("开始恢复历史审查问题数据")
    logger.info("=" * 50)

    try:
        # 恢复 push_review_log
        push_count, push_issues = await restore_push_reviews()

        # 恢复 file_review_log
        file_count, file_issues = await restore_file_reviews()

        # 统计
        total_count = push_count + file_count
        total_issues = push_issues + file_issues

        logger.info("=" * 50)
        logger.info(f"恢复完成！")
        logger.info(f"  - 处理记录: {total_count} 条")
        logger.info(f"  - 恢复问题: {total_issues} 个")
        logger.info("=" * 50)

        # 验证结果
        db = DatabaseFactory.create_database()
        count_query = "SELECT COUNT(*) as cnt FROM review_issues"
        result = await db.database.fetch_one(count_query)
        logger.info(f"当前 review_issues 表共有 {result[0]} 条数据")

        await db.disconnect()

    except Exception as e:
        logger.error(f"恢复失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
