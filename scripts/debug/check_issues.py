#!/usr/bin/env python
"""检查 review_issues 表中的数据"""
import asyncio
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from databases import Database
from src.utils.log import logger

async def main():
    # 数据库连接配置
    db = Database(
        "mysql://ADMIN:DxZChua*88!@24@192.168.10.10:4405/ai_code_review?charset=utf8mb4"
    )

    try:
        await db.connect()
        logger.info("数据库连接成功")

        # 检查 review_issues 表
        issues_count = await db.fetch_one("SELECT COUNT(*) as cnt FROM review_issues")
        logger.info(f"review_issues 表中的记录数: {issues_count['cnt']}")

        # 获取最近的几条记录
        issues = await db.fetch_all("SELECT * FROM review_issues ORDER BY created_at DESC LIMIT 10")
        if issues:
            logger.info(f"\\n最近的 {len(issues)} 条问题记录:")
            for issue in issues:
                logger.info(f"  ID: {issue['id']}, Log ID: {issue['review_log_id']}, Type: {issue['issue_type']}, Title: {issue.get('title', 'N/A')[:50]}")
        else:
            logger.info("review_issues 表为空")

        # 检查 mr_review_log 和 push_review_log 的记录数
        mr_count = await db.fetch_one("SELECT COUNT(*) as cnt FROM mr_review_log")
        push_count = await db.fetch_one("SELECT COUNT(*) as cnt FROM push_review_log")
        logger.info(f"\\nmr_review_log 表中的记录数: {mr_count['cnt']}")
        logger.info(f"push_review_log 表中的记录数: {push_count['cnt']}")

        # 检查最近的 MR 和 Push 记录
        mr_logs = await db.fetch_all("SELECT id, project_name, author, score FROM mr_review_log ORDER BY updated_at DESC LIMIT 5")
        if mr_logs:
            logger.info(f"\\n最近的 {len(mr_logs)} 条 MR 记录:")
            for log in mr_logs:
                logger.info(f"  ID: {log['id']}, Project: {log['project_name']}, Author: {log['author']}, Score: {log['score']}")

        push_logs = await db.fetch_all("SELECT id, project_name, author, score FROM push_review_log ORDER BY updated_at DESC LIMIT 5")
        if push_logs:
            logger.info(f"\\n最近的 {len(push_logs)} 条 Push 记录:")
            for log in push_logs:
                logger.info(f"  ID: {log['id']}, Project: {log['project_name']}, Author: {log['author']}, Score: {log['score']}")

    finally:
        await db.disconnect()
        logger.info("数据库连接已关闭")

if __name__ == "__main__":
    asyncio.run(main())
