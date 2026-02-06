#!/usr/bin/env python3
"""
为现有项目补充 GitLab 项目 ID
从 GitLab API 查询项目 ID 并更新到数据库
"""
import sys
import os
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.factory import DatabaseFactory
from src.utils.log import logger


def get_gitlab_project_id_from_api(project_name: str, gitlab_url: str, token: str, namespace: str = None) -> int:
    """从 GitLab API 获取项目 ID"""
    try:
        # URL 编码项目路径
        import urllib.parse

        # 从项目 URL 中提取项目路径
        # 例如: http://gitlab.example.com/namespace/project-name -> namespace/project-name
        parsed = urllib.parse.urlparse(gitlab_url)
        project_path = parsed.path.strip('/').removesuffix('.git')

        encoded_path = urllib.parse.quote(project_path, safe='')

        # 构建 API URL
        api_base = f"{parsed.scheme}://{parsed.netloc}"
        url = f"{api_base}/api/v4/projects/{encoded_path}"

        headers = {'Private-Token': token}
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            project_data = response.json()
            return project_data.get('id')
        else:
            logger.error(f"Failed to get project ID from GitLab API: {response.status_code}")
            logger.error(f"Request URL: {url}")
            return None
    except Exception as e:
        logger.error(f"Error getting project ID from API: {e}")
        return None


def migrate_gitlab_project_ids():
    """迁移现有项目，添加 GitLab 项目 ID"""
    try:
        # 获取环境变量
        gitlab_token = os.getenv('GITLAB_ACCESS_TOKEN')
        if not gitlab_token:
            logger.error("GITLAB_ACCESS_TOKEN environment variable not set")
            return

        # 创建数据库实例
        db = DatabaseFactory.create_database()

        # 获取所有没有 gitlab_project_id 的项目
        # 检测数据库类型（通过实例类型而不是环境变量）
        db_type = type(db).__name__

        if db_type == 'MySQLDatabase':
            import pymysql
            from src.database.mysql_impl import MySQLDatabase
            # 读取 MySQL 配置
            mysql_db: MySQLDatabase = db
            conn = mysql_db._get_connection()
            cursor = conn.cursor()

            # 查询没有 gitlab_project_id 的项目
            cursor.execute('''
                SELECT id, name, url, namespace FROM projects
                WHERE gitlab_project_id IS NULL OR gitlab_project_id = 0
            ''')
            projects = cursor.fetchall()

            logger.info(f"Found {len(projects)} projects without GitLab project ID")

            updated_count = 0
            for project_id, name, url, namespace in projects:
                logger.info(f"Processing project: {name} (DB ID: {project_id}, namespace: {namespace})")

                # 从 GitLab API 获取项目 ID
                gitlab_id = get_gitlab_project_id_from_api(name, url, gitlab_token, namespace)

                if gitlab_id:
                    # 更新数据库
                    cursor.execute(
                        'UPDATE projects SET gitlab_project_id = %s WHERE id = %s',
                        (gitlab_id, project_id)
                    )
                    logger.info(f"✅ Updated project {name}: gitlab_project_id = {gitlab_id}")
                    updated_count += 1
                else:
                    logger.warning(f"⚠️  Could not get GitLab ID for project: {name}")

            conn.commit()
            conn.close()

            logger.info(f"Migration completed: {updated_count}/{len(projects)} projects updated")
        else:
            logger.warning("Migration script only supports MySQL currently")
            logger.info("For SQLite, you can manually update projects or trigger a webhook to populate the field")

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise


if __name__ == '__main__':
    logger.info("Starting GitLab project ID migration...")
    migrate_gitlab_project_ids()
    logger.info("Migration finished")
