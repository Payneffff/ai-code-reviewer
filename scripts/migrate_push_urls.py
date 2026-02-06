#!/usr/bin/env python3
"""
为 Push 审查记录补充 URL 字段

使用方法:
    python scripts/migrate_push_urls.py

该脚本会:
1. 读取所有没有 url 的 push_review_log 记录
2. 尝试从 commit_messages 中解析 commit hash
3. 查询项目信息获取 repository_url
4. 生成 URL: {repo_url}/-/commit/{hash}
5. 更新数据库记录
"""

import sys
import os
import json

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.service.review_service import ReviewService
from src.service.project_service import ProjectService
from src.utils.log import logger


def parse_commit_hash_from_messages(commit_messages):
    """
    尝试从 commit_messages 中解析 commit hash

    Args:
        commit_messages: JSON 字符串或字符串

    Returns:
        str: commit hash 或 None
    """
    if not commit_messages:
        return None

    try:
        # 尝试解析 JSON
        commits = json.loads(commit_messages)
        if isinstance(commits, list) and len(commits) > 0:
            # 提取第一个 commit 的 id
            return commits[0].get('id')

        # 如果是字典
        if isinstance(commits, dict):
            return commits.get('id')

    except json.JSONDecodeError:
        # 如果不是 JSON，尝试从字符串中提取 hash
        import re
        # Git commit hash 格式: 40 个十六进制字符
        hash_pattern = r'\b[0-9a-f]{40}\b'
        matches = re.findall(hash_pattern, commit_messages)
        if matches:
            return matches[0]

    return None


def migrate_push_urls():
    """迁移 Push 审查记录，添加 URL"""
    logger.info("开始迁移 Push 审查记录 URL...")

    review_service = ReviewService()
    project_service = ProjectService()

    # 获取所有 Push 审查记录
    try:
        import pandas as pd
        df = review_service.get_push_review_logs()

        if df.empty:
            logger.info("没有 Push 审查记录需要迁移")
            return

        logger.info(f"找到 {len(df)} 条 Push 审查记录")

        # 筛选出没有 url 的记录
        df_no_url = df[df['url'].isna() | (df['url'] == '')]

        if len(df_no_url) == 0:
            logger.info("所有记录都已有 URL，无需迁移")
            return

        logger.info(f"其中有 {len(df_no_url)} 条记录缺少 URL，开始补充...")

        # 获取数据库实现以执行更新操作
        from src.database.factory import DatabaseFactory
        db = DatabaseFactory.create_database()

        migrated_count = 0
        failed_count = 0

        for index, row in df_no_url.iterrows():
            try:
                project_name = row['project_name']
                commit_messages = row['commit_messages']
                log_id = row['id']

                # 解析 commit hash
                commit_hash = parse_commit_hash_from_messages(commit_messages)

                if not commit_hash:
                    logger.warning(f"记录 {log_id}: 无法解析 commit hash，跳过")
                    failed_count += 1
                    continue

                # 查询项目信息
                projects = project_service.get_all_projects()
                project = None
                for p in projects:
                    if p.name == project_name:
                        project = p
                        break

                if not project:
                    logger.warning(f"记录 {log_id}: 找不到项目 {project_name}，跳过")
                    failed_count += 1
                    continue

                # 生成 URL
                # GitLab commit URL 格式: {project_url}/-/commit/{commit_hash}
                repository_url = getattr(project, 'url', '') or getattr(project, 'web_url', '')
                if not repository_url:
                    logger.warning(f"记录 {log_id}: 项目 {project_name} 没有 URL，跳过")
                    failed_count += 1
                    continue

                # 移除末尾的 .git（如果有）
                repository_url = repository_url.rstrip('.git')
                url = f"{repository_url}/-/commit/{commit_hash}"

                # 更新数据库
                # 使用原生 SQL 更新以支持 SQLite 和 MySQL
                if hasattr(db, 'db_path'):  # SQLite
                    import sqlite3
                    with sqlite3.connect(db.db_path) as conn:
                        cursor = conn.cursor()
                        cursor.execute(
                            "UPDATE push_review_log SET url = ? WHERE id = ?",
                            (url, log_id)
                        )
                        conn.commit()
                else:  # MySQL
                    conn = db._get_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE push_review_log SET url = %s WHERE id = %s",
                        (url, log_id)
                    )
                    conn.commit()
                    conn.close()

                logger.info(f"记录 {log_id}: 成功添加 URL: {url}")
                migrated_count += 1

            except Exception as e:
                logger.error(f"记录 {index}: 迁移失败 - {e}")
                failed_count += 1
                continue

        logger.info(f"迁移完成! 成功: {migrated_count}, 失败: {failed_count}")

    except Exception as e:
        logger.error(f"迁移过程出错: {e}")
        raise


if __name__ == '__main__':
    try:
        migrate_push_urls()
    except KeyboardInterrupt:
        logger.info("迁移被用户中断")
        sys.exit(1)
    except Exception as e:
        logger.error(f"迁移失败: {e}")
        sys.exit(1)
