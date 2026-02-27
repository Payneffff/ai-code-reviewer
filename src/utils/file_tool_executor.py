"""
文件工具执行器 - 用于 Function Calling 获取文件内容
File Tool Executor - Execute file retrieval tools for LLM function calling
"""

from src.database.factory import DatabaseFactory
from src.service.git_service import GitLabPlatform
from src.utils.log import logger


class FileToolExecutor:
    """文件内容获取工具执行器"""

    MAX_FILE_SIZE = 100 * 1024
    MAX_FILE_LINES = 1000
    MAX_CACHE_SIZE = 100

    def __init__(self, project_id: int, branch: str, project_data: dict):
        """
        初始化文件工具执行器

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

        self._file_cache: dict[str, str] = {}
        self._cache_order: list[str] = []

    @classmethod
    async def create(cls, project_id: int, branch: str) -> "FileToolExecutor":
        """
        异步工厂方法创建文件工具执行器

        Args:
            project_id: 项目 ID
            branch: Git 分支名称

        Returns:
            FileToolExecutor: 文件工具执行器实例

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

    def execute(self, file_path: str, ref: str = None) -> dict:
        """
        执行文件获取

        Args:
            file_path: 文件路径（如 'src/main.js' 或 'main.js'）
            ref: Git 引用（分支名、提交 ID 或 tag），默认使用会话分支

        Returns:
            dict: {
                'success': bool,
                'content': str,  # 文件内容（成功时）
                'error': str    # 错误信息（失败时）
            }
        """
        try:
            # 使用默认分支（如果未指定 ref）
            branch = ref or self.branch

            logger.info(f"获取文件: project_id={self.project_id}, branch={branch}, file_path='{file_path}'")

            # 调用 GitLab API 获取文件
            content = self.gitlab.get_file_content(branch, file_path)

            if not content:
                return {"success": False, "error": f"文件 '{file_path}' 不存在或无法访问。请检查文件路径是否正确。"}

            # 检查文件大小
            content_size = len(content.encode("utf-8"))
            if content_size > self.MAX_FILE_SIZE:
                return {
                    "success": False,
                    "error": f"文件过大（{content_size} 字节），只支持 {self.MAX_FILE_SIZE} 字节以内的文件。",
                }

            # 检查文件行数
            lines = content.split("\n")
            if len(lines) > self.MAX_FILE_LINES:
                logger.info(f"文件行数超过限制 ({len(lines)} 行)，截断到 {self.MAX_FILE_LINES} 行")
                content = "\n".join(lines[: self.MAX_FILE_LINES])
                content += f"\n\n... (省略剩余 {len(lines) - self.MAX_FILE_LINES} 行)"

            # 格式化文件内容用于对话
            formatted_content = self.format_file_context(file_path, content)

            return {"success": True, "content": formatted_content}

        except Exception as e:
            logger.error(f"获取文件失败: {e}")
            return {"success": False, "error": f"获取文件失败: {str(e)}"}

    def get_file_cached(self, file_path: str, ref: str = None) -> str:
        """
        获取文件内容（带实例级缓存）

        Args:
            file_path: 文件路径
            ref: Git 引用

        Returns:
            str: 文件内容
        """
        branch = ref or self.branch
        cache_key = f"{branch}:{file_path}"

        if cache_key in self._file_cache:
            return self._file_cache[cache_key]

        content = self.gitlab.get_file_content(branch, file_path)

        if len(self._cache_order) >= self.MAX_CACHE_SIZE:
            oldest_key = self._cache_order.pop(0)
            self._file_cache.pop(oldest_key, None)

        self._file_cache[cache_key] = content
        self._cache_order.append(cache_key)

        return content

    def format_file_context(self, file_path: str, content: str) -> str:
        """
        格式化文件内容用于注入对话

        Args:
            file_path: 文件路径
            content: 文件内容

        Returns:
            str: 格式化后的内容
        """
        return f"""**文件路径**: {file_path}
**分支**: {self.branch}

**文件内容**:
```python
{content}
```

请基于以上代码进行审查和分析。"""

    def execute_tool_calls(self, tool_calls: list) -> list:
        """
        批量执行工具调用

        Args:
            tool_calls: 工具调用列表，格式:
                [
                    {
                        'id': 'call_xxx',
                        'function': {'name': 'get_file_content', 'arguments': {'file_path': '...'}}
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

            if function_name == "get_file_content":
                result = self.execute(file_path=arguments.get("file_path"), ref=arguments.get("ref"))

                results.append({"id": call_id, "function_name": function_name, **result})
            else:
                error_msg = f"未知的工具: {function_name}"
                results.append({"id": call_id, "function_name": function_name, "success": False, "error": error_msg})

        return results
