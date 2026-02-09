import time
from datetime import datetime, timezone

from src.database.base import BaseDatabase
from src.database.factory import DatabaseFactory
from src.entity.project_entity import ProjectEntity
from src.utils.log import logger


def _parse_git_time(time_str: str, default_timestamp: int) -> int:
    """
    解析 Git 平台（GitLab/GitHub/Gitea）时间字符串为 UTC 时间戳

    Args:
        time_str: 时间字符串，支持多种格式
            - ISO 8601: '2023-01-01T12:00:00Z'
            - GitLab 格式: '2023-01-01 12:00:00'
            - 其他: '2023-01-01T12:00:00.000Z'
        default_timestamp: 解析失败时返回的默认时间戳

    Returns:
        int: Unix 时间戳（秒，UTC）
    """
    if not time_str:
        return default_timestamp

    try:
        # 尝试解析 ISO 8601 格式（带 Z 后缀）
        if "T" in time_str and ("Z" in time_str or time_str.count("-") >= 2):
            # 移除 Z 后缀和毫秒
            clean_str = time_str.replace("Z", "").split(".")[0]
            dt = datetime.strptime(clean_str, "%Y-%m-%dT%H:%M:%S")
            return int(dt.replace(tzinfo=timezone.utc).timestamp())
        else:
            # 尝试解析简单格式 'YYYY-MM-DD HH:MM:SS'
            dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
            return int(dt.replace(tzinfo=timezone.utc).timestamp())
    except (ValueError, AttributeError) as e:
        logger.warning(
            f"Failed to parse time string '{time_str}': {e}, using default timestamp"
        )
        return default_timestamp


class ProjectService:
    """项目服务 - Project service with database abstraction layer"""

    def __init__(self):
        """
        初始化 ProjectService
        Initialize ProjectService with database instance
        """
        self.db: BaseDatabase = DatabaseFactory.create_database()

    def create_or_update_project(
        self, webhook_data: dict, platform: str = "gitlab"
    ) -> int:
        """
        从 Webhook 数据创建或更新项目
        Create or update project from webhook data

        Args:
            webhook_data: Webhook 数据字典
            platform: 平台类型 ('gitlab', 'github', 'gitea')

        Returns:
            int: 项目 ID
        """
        try:
            project_entity = self.extract_project_from_webhook(webhook_data, platform)
            project_id = self.db.insert_project(project_entity)
            logger.info(
                f"Project {project_entity.name} saved/updated with ID {project_id}"
            )
            return project_id
        except Exception as e:
            logger.error(f"Error creating/updating project: {e}")
            return 0

    def extract_project_from_webhook(
        self, webhook_data: dict, platform: str
    ) -> ProjectEntity:
        """
        从 Webhook 数据中提取项目信息
        Extract project information from webhook data

        Args:
            webhook_data: Webhook 数据
            platform: 平台类型

        Returns:
            ProjectEntity: 项目实体
        """
        current_time = int(time.time())

        if platform == "gitlab":
            return self._extract_gitlab_project(webhook_data, current_time)
        elif platform == "github":
            return self._extract_github_project(webhook_data, current_time)
        elif platform == "gitea":
            return self._extract_gitea_project(webhook_data, current_time)
        else:
            logger.warning(f"Unknown platform: {platform}, returning empty project")
            return ProjectEntity(
                name="unknown", created_at=current_time, updated_at=current_time
            )

    def _extract_gitlab_project(self, data: dict, current_time: int) -> ProjectEntity:
        """从 GitLab Webhook 提取项目信息"""
        project_data = data.get("project", {})

        # 提取开发者列表（从提交者）
        developers = set()
        if "commits" in data:
            for commit in data.get("commits", []):
                author = commit.get("author", {}).get("name") or commit.get(
                    "author_name"
                )
                if author:
                    developers.add(author)

        # 获取对象信息（MR 或 Push 事件）
        obj_attributes = data.get("object_attributes", {})
        updated_at = (
            _parse_git_time(obj_attributes.get("updated_at"), current_time)
            if obj_attributes
            else current_time
        )

        return ProjectEntity(
            name=project_data.get("name", ""),
            url=project_data.get("web_url", ""),
            description=project_data.get("description", ""),
            avatar_url=project_data.get("avatar_url", ""),
            namespace=project_data.get("namespace", ""),
            created_at=_parse_git_time(project_data.get("created_at"), current_time),
            updated_at=updated_at,
            last_activity_at=_parse_git_time(
                project_data.get("last_activity_at"), current_time
            ),
            repository_url=project_data.get("git_http_url", ""),
            default_branch=project_data.get("default_branch", "main"),
            developers=list(developers),
            gitlab_project_id=project_data.get("id"),  # GitLab 项目 ID（数字 ID）
        )

    def _extract_github_project(self, data: dict, current_time: int) -> ProjectEntity:
        """从 GitHub Webhook 提取项目信息"""
        repository = data.get("repository", {})

        # 提取开发者列表
        developers = set()
        if "commits" in data:
            for commit in data.get("commits", []):
                author = commit.get("author", {}).get("name")
                if author:
                    developers.add(author)

        return ProjectEntity(
            name=repository.get("name", ""),
            url=repository.get("html_url", ""),
            description=repository.get("description", ""),
            avatar_url=repository.get("owner", {}).get("avatar_url", ""),
            namespace=repository.get("owner", {}).get("login", ""),
            created_at=_parse_git_time(repository.get("created_at"), current_time),
            updated_at=_parse_git_time(repository.get("updated_at"), current_time),
            last_activity_at=current_time,
            repository_url=repository.get("clone_url", ""),
            default_branch=repository.get("default_branch", "main"),
            developers=list(developers),
        )

    def _extract_gitea_project(self, data: dict, current_time: int) -> ProjectEntity:
        """从 Gitea Webhook 提取项目信息"""
        repository = data.get("repository", {})

        # 提取开发者列表
        developers = set()
        if "commits" in data:
            for commit in data.get("commits", []):
                author = commit.get("author", {}).get("name")
                if author:
                    developers.add(author)

        sender = data.get("sender", {})
        if sender.get("login"):
            developers.add(sender["login"])

        return ProjectEntity(
            name=repository.get("name", ""),
            url=repository.get("html_url", ""),
            description=repository.get("description", ""),
            avatar_url=repository.get("owner", {}).get("avatar_url", ""),
            namespace=repository.get("owner", {}).get("login", ""),
            created_at=_parse_git_time(repository.get("created_at"), current_time),
            updated_at=_parse_git_time(repository.get("updated_at"), current_time),
            last_activity_at=current_time,
            repository_url=repository.get("clone_url", ""),
            default_branch=repository.get("default_branch", "main"),
            developers=list(developers),
        )

    def get_project_detail(self, project_id: int) -> dict | None:
        """
        获取项目详情
        Get project detail

        Args:
            project_id: 项目 ID

        Returns:
            dict: 项目详情字典，不存在返回 None
        """
        try:
            project = self.db.get_project(project_id)
            if project:
                return project.to_dict()
            return None
        except Exception as e:
            logger.error(f"Error getting project detail: {e}")
            return None

    def list_projects(
        self, page: int = 1, page_size: int = 20, search: str | None = None
    ) -> dict:
        """
        获取项目列表
        List projects with pagination

        Args:
            page: 页码（从 1 开始）
            page_size: 每页数量
            search: 搜索关键词

        Returns:
            dict: 包含 data, total, page, page_size 的字典
        """
        try:
            offset = (page - 1) * page_size
            df, total = self.db.list_projects(
                limit=page_size, offset=offset, search=search
            )

            # 为每个项目添加统计信息
            result_list = []
            for _, row in df.iterrows():
                project_dict = row.to_dict()

                # 清洗可能的 NaN 值（确保 JSON 可序列化）
                from src.utils.pandas_helper import safe_convert_for_json

                project_dict = {
                    k: safe_convert_for_json(v) for k, v in project_dict.items()
                }

                # 解析 JSON 字段
                if "developers" in project_dict and project_dict["developers"]:
                    import json

                    try:
                        project_dict["developers"] = json.loads(
                            project_dict["developers"]
                        )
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

    def get_project_statistics(self, project_id: int) -> dict:
        """
        获取项目统计信息
        Get project statistics

        Args:
            project_id: 项目 ID

        Returns:
            dict: 统计信息
        """
        try:
            stats = self.db.get_project_stats(project_id)
            return stats
        except Exception as e:
            logger.error(f"Error getting project statistics: {e}")
            return {}

    def batch_get_project_statistics(self, project_ids: list[int]) -> dict[int, dict]:
        """
        批量获取项目统计信息（优化 N+1 查询）
        Batch get project statistics

        Args:
            project_ids: 项目 ID 列表

        Returns:
            Dict[int, Dict]: 项目 ID 到统计信息的映射
        """
        try:
            return self.db.batch_get_project_stats(project_ids)
        except Exception as e:
            logger.error(f"Error batch getting project statistics: {e}")
            return {}

    def update_project_developers(self, project_name: str, new_developer: str) -> bool:
        """
        更新项目的开发者列表
        Update project developers list

        Args:
            project_name: 项目名称
            new_developer: 新开发者名称

        Returns:
            bool: 更新成功返回 True
        """
        try:
            project = self.db.get_project_by_name(project_name)
            if project and new_developer not in project.developers:
                project.developers.append(new_developer)
                project.updated_at = int(time.time())
                return self.db.update_project(project)
            return False
        except Exception as e:
            logger.error(f"Error updating project developers: {e}")
            return False
