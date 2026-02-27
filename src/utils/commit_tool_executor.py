"""
提交历史工具执行器 - 用于 Function Calling 获取提交历史
Commit Tool Executor - Execute commit retrieval tools for LLM function calling
"""

from datetime import datetime

from src.database.factory import DatabaseFactory
from src.service.git_service import GitLabPlatform
from src.utils.log import logger


class CommitToolExecutor:
    """提交历史工具执行器"""

    def __init__(self, project_id: int, branch: str, project_data: dict):
        """
        初始化提交历史工具执行器

        Args:
            project_id: 项目 ID
            branch: Git 分支名称
            project_data: 项目数据字典
        """
        self.project_id = project_id
        self.branch = branch
        self.project = project_data

        self.gitlab = GitLabPlatform(
            project_data
            if isinstance(project_data, dict)
            else {
                "url": project_data.get("url", ""),
                "repository_url": project_data.get("repository_url", ""),
                "default_branch": project_data.get("default_branch", "main"),
                "gitlab_project_id": project_data.get("gitlab_project_id", None),
            }
        )

    @classmethod
    async def create(cls, project_id: int, branch: str) -> "CommitToolExecutor":
        """
        异步工厂方法创建提交历史工具执行器

        Args:
            project_id: 项目 ID
            branch: Git 分支名称

        Returns:
            CommitToolExecutor: 提交历史工具执行器实例

        Raises:
            ValueError: 项目不存在
        """
        db = DatabaseFactory.create_database()
        project = await db.get_project(project_id)

        if not project:
            raise ValueError(f"项目不存在: project_id={project_id}")

        project_data = {
            "url": getattr(project, "url", ""),
            "repository_url": getattr(project, "repository_url", ""),
            "default_branch": getattr(project, "default_branch", "main"),
            "gitlab_project_id": getattr(project, "gitlab_project_id", None),
        }

        return cls(project_id, branch, project_data)

    def execute(
        self, ref_name: str = None, since: str = None, until: str = None, author: str = None, per_page: int = 20
    ) -> dict:
        """
        执行提交历史获取

        Args:
            ref_name: 分支名称或标签
            since: 起始时间戳（Unix timestamp）
            until: 结束时间戳（Unix timestamp）
            author: 按作者筛选
            per_page: 返回数量

        Returns:
            dict: {
                'success': bool,
                'content': str,  # 格式化的提交列表（成功时）
                'error': str    # 错误信息（失败时）
            }
        """
        try:
            # 使用默认分支（如果未指定 ref_name）
            branch = ref_name or self.branch

            logger.info(
                f"获取提交历史: project_id={self.project_id}, branch={branch}, author={author}, per_page={per_page}"
            )

            # 调用 GitLab API 获取提交列表
            commits = self.gitlab.get_commits(
                ref_name=branch, since=since, until=until, author=author, per_page=per_page
            )

            if not commits:
                return {"success": False, "error": "未找到符合条件的提交记录。请检查分支名称、时间范围或作者筛选条件。"}

            # 格式化提交列表用于对话
            formatted_content = self.format_commits(commits, branch)

            return {"success": True, "content": formatted_content}

        except Exception as e:
            logger.error(f"获取提交历史失败: {e}")
            return {"success": False, "error": f"获取提交历史失败: {str(e)}"}

    def format_commits(self, commits: list, branch: str) -> str:
        """
        格式化提交列表用于注入对话

        Args:
            commits: 提交列表
            branch: 分支名称

        Returns:
            str: 格式化后的内容
        """
        lines = [f"**分支**: {branch}", f"**提交数量**: {len(commits)}", "", "**提交列表**:", ""]

        for i, commit in enumerate(commits, 1):
            # 提取提交信息
            short_id = commit.get("short_id", commit["id"][:8])
            title = commit.get("title", "")
            author = commit.get("author_name", "Unknown")
            created_at = commit.get("created_at", "")
            message = commit.get("message", "")

            # 格式化时间
            try:
                dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, TypeError):
                time_str = created_at

            # 截断过长的消息
            if len(message) > 200:
                message = message[:200] + "..."

            lines.append(f"{i}. **{short_id}** - {title}")
            lines.append(f"   作者: {author} | 时间: {time_str}")
            lines.append(f"   {message}")
            lines.append("")

        lines.append("请基于以上提交历史进行审查和分析。")

        return "\n".join(lines)

    def execute_tool_calls(self, tool_calls: list) -> list:
        """
        批量执行工具调用

        Args:
            tool_calls: 工具调用列表，格式:
                [
                    {
                        'id': 'call_xxx',
                        'function': {'name': 'get_commits', 'arguments': {'per_page': 5}}
                    }
                ]

        Returns:
            list: 执行结果列表
        """
        results = []

        for call in tool_calls:
            call_id = call.get("id")
            function = call.get("function", {})
            function_name = function.get("name")
            arguments = function.get("arguments", {})

            if function_name == "get_commits":
                result = self.execute(
                    ref_name=arguments.get("ref_name"),
                    since=arguments.get("since"),
                    until=arguments.get("until"),
                    author=arguments.get("author"),
                    per_page=arguments.get("per_page", 20),
                )

                results.append({"id": call_id, "function_name": function_name, **result})
            else:
                error_msg = f"未知的工具: {function_name}"
                results.append({"id": call_id, "function_name": function_name, "success": False, "error": error_msg})

        return results
