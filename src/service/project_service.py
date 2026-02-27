import time
from datetime import datetime, timezone

from src.database import DatabaseFactory, ProjectData
from src.utils.log import logger


def _parse_git_time(time_str: str, default_timestamp: int) -> int:
    """
    解析 GitLab 时间字符串为 UTC 时间戳
    """
    if not time_str:
        return default_timestamp

    try:
        if "T" in time_str and ("Z" in time_str or time_str.count("-") >= 2):
            clean_str = time_str.replace("Z", "").split(".")[0]
            dt = datetime.strptime(clean_str, "%Y-%m-%dT%H:%M:%S")
            return int(dt.replace(tzinfo=timezone.utc).timestamp())
        else:
            dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
            return int(dt.replace(tzinfo=timezone.utc).timestamp())
    except (ValueError, AttributeError) as e:
        logger.warning(f"Failed to parse time string '{time_str}': {e}, using default timestamp")
        return default_timestamp


class ProjectService:
    """项目服务"""

    def __init__(self):
        DatabaseFactory.reset_for_subprocess()
        self.db = DatabaseFactory.create_database()

    async def _ensure_connected(self):
        """确保数据库已连接（用于子进程）"""
        if not self.db.database.is_connected:
            await self.db.connect()

    async def create_or_update_project(self, webhook_data: dict, platform: str = "gitlab") -> int:
        """从 Webhook 数据创建或更新项目"""
        try:
            await self._ensure_connected()
            project_data = self.extract_project_from_webhook(webhook_data, platform)
            project_id = await self.db.insert_project(project_data)
            logger.info(f"Project {project_data.name} saved/updated with ID {project_id}")
            return project_id
        except Exception as e:
            logger.error(f"Error creating/updating project: {e}")
            return 0

    def extract_project_from_webhook(self, webhook_data: dict, platform: str) -> ProjectData:
        """从 Webhook 数据中提取项目信息"""
        current_time = int(time.time())

        if platform == "gitlab":
            return self._extract_gitlab_project(webhook_data, current_time)
        else:
            logger.warning(f"Unknown platform: {platform}, returning empty project")
            return ProjectData(name="unknown", created_at=current_time, updated_at=current_time)

    def _extract_gitlab_project(self, data: dict, current_time: int) -> ProjectData:
        """从 GitLab Webhook 提取项目信息"""
        project_data = data.get("project", {})

        developers = set()
        if "commits" in data:
            for commit in data.get("commits", []):
                author = commit.get("author", {}).get("name") or commit.get("author_name")
                if author:
                    developers.add(author)

        obj_attributes = data.get("object_attributes", {})
        updated_at = _parse_git_time(obj_attributes.get("updated_at"), current_time) if obj_attributes else current_time

        return ProjectData(
            name=project_data.get("name", ""),
            url=project_data.get("web_url", ""),
            description=project_data.get("description", ""),
            avatar_url=project_data.get("avatar_url", ""),
            namespace=project_data.get("namespace", ""),
            created_at=_parse_git_time(project_data.get("created_at"), current_time),
            updated_at=updated_at,
            last_activity_at=_parse_git_time(project_data.get("last_activity_at"), current_time),
            repository_url=project_data.get("git_http_url", ""),
            default_branch=project_data.get("default_branch", "main"),
            developers=list(developers),
            gitlab_project_id=project_data.get("id"),
        )

    async def get_project_detail(self, project_id: int) -> dict | None:
        """获取项目详情"""
        try:
            await self._ensure_connected()
            project = await self.db.get_project(project_id)
            if project:
                return project.model_dump()
            return None
        except Exception as e:
            logger.error(f"Error getting project detail: {e}")
            return None

    async def list_projects(self, page: int = 1, page_size: int = 20, search: str | None = None) -> dict:
        """获取项目列表"""
        try:
            offset = (page - 1) * page_size
            df, total = await self.db.list_projects(limit=page_size, offset=offset, search=search)

            result_list = []
            for _, row in df.iterrows():
                project_dict = row.to_dict()

                from src.utils.pandas_helper import safe_convert_for_json

                project_dict = {k: safe_convert_for_json(v) for k, v in project_dict.items()}

                if "developers" in project_dict and project_dict["developers"]:
                    import json

                    try:
                        project_dict["developers"] = json.loads(project_dict["developers"])
                    except (json.JSONDecodeError, TypeError, ValueError, KeyError):
                        project_dict["developers"] = []
                else:
                    project_dict["developers"] = []

                if "stats" in project_dict and project_dict["stats"]:
                    import json

                    try:
                        project_dict["stats"] = json.loads(project_dict["stats"])
                    except (json.JSONDecodeError, TypeError, ValueError, KeyError):
                        project_dict["stats"] = {}
                else:
                    project_dict["stats"] = {}

                result_list.append(project_dict)

            return {
                "data": result_list,
                "total": total,
                "page": page,
                "page_size": page_size,
            }
        except Exception as e:
            logger.error(f"Error listing projects: {e}")
            return {"data": [], "total": 0, "page": page, "page_size": page_size}

    async def get_project_statistics(self, project_id: int) -> dict:
        """获取项目统计信息"""
        try:
            stats = await self.db.get_project_stats(project_id)
            return stats
        except Exception as e:
            logger.error(f"Error getting project statistics: {e}")
            return {}

    async def batch_get_project_statistics(self, project_ids: list[int]) -> dict[int, dict]:
        """批量获取项目统计信息"""
        try:
            return await self.db.batch_get_project_stats(project_ids)
        except Exception as e:
            logger.error(f"Error batch getting project statistics: {e}")
            return {}

    async def update_project_developers(self, project_name: str, new_developer: str) -> bool:
        """更新项目的开发者列表"""
        try:
            project = await self.db.get_project_by_name(project_name)
            if project and new_developer not in project.developers:
                project.developers.append(new_developer)
                project.updated_at = int(time.time())
                return await self.db.update_project(project)
            return False
        except Exception as e:
            logger.error(f"Error updating project developers: {e}")
            return False
