"""
基于 LangChain 的工具调用服务
Tool Call Service - Unified tool calling using LangChain framework

支持：智谱 GLM 与 llama.cpp 暴露的 OpenAI 兼容接口
"""

import os

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langchain_openai import ChatOpenAI

from src.database.factory import DatabaseFactory
from src.llm.client.openai_compatible import OpenAICompatibleClient
from src.service.git_service import GitLabPlatform
from src.utils.log import logger


class ToolCallService:
    """
    基于 LangChain 的工具调用服务

    职责：
    1. 统一工具调用格式
    2. 自动处理工具调用循环
    3. 提供流式对话接口

    支持：智谱 GLM 与 llama.cpp 暴露的 OpenAI 兼容服务
    """

    def __init__(self, model: str = None, base_url: str = None, api_key: str = None):
        """
        初始化工具调用服务

        Args:
            model: 模型名称
            base_url: API 地址（llama.cpp: http://host:port/v1, 智谱: https://open.bigmodel.cn/api/paas/v4）
            api_key: API 密钥（智谱必填，llama.cpp 可填占位值）
        """
        self.model = model or os.getenv("LLM_MODEL", "glm-4.7-flash")
        self.base_url = (
            base_url
            or os.getenv("LLM_API_BASE_URL")
            or os.getenv("LLM_BASE_URL")
            or "https://open.bigmodel.cn/api/paas/v4"
        )
        self.api_key = api_key or os.getenv("LLM_API_KEY", "not-needed")
        self.backend = os.getenv("LLM_BACKEND", "zhipu").strip().lower()
        self.enable_thinking = (
            os.getenv("LLM_ENABLE_THINKING", "false").strip().lower() in {"1", "true", "yes", "on"}
        )

        extra_body = OpenAICompatibleClient.build_extra_body_for_model(
            model_name=self.model,
            backend=self.backend,
            enable_thinking=self.enable_thinking,
        )

        llm_kwargs = {
            "model": self.model,
            "base_url": self.base_url,
            "api_key": self.api_key,
            "temperature": 0.7,
            "max_tokens": 32768,
        }
        if extra_body:
            llm_kwargs["extra_body"] = extra_body

        # 统一使用 OpenAI 兼容接口
        self.llm = ChatOpenAI(**llm_kwargs)

        # 工具注册表
        self._tools: list[BaseTool] = []
        self._project_context: dict = {}

    async def initialize_project_tools(self, project_id: int, branch: str = "main"):
        """
        初始化项目相关的工具

        Args:
            project_id: 项目 ID
            branch: 分支名称
        """
        db = DatabaseFactory.get_instance()
        project = await db.get_project(project_id)

        if not project:
            raise ValueError(f"项目不存在: project_id={project_id}")

        # 构建项目上下文
        self._project_context = {
            "project_id": project_id,
            "branch": branch,
            "project_data": {
                "url": getattr(project, "url", ""),
                "repository_url": getattr(project, "repository_url", ""),
                "default_branch": getattr(project, "default_branch", "main"),
                "gitlab_project_id": getattr(project, "gitlab_project_id", None),
            },
        }

        # 注册工具
        self._tools = [
            self._create_get_file_tool(),
            self._create_get_commits_tool(),
            self._create_get_commit_diff_tool(),
            self._create_get_file_tree_tool(),
            self._create_get_branches_tool(),
            self._create_compare_branches_tool(),
            self._create_search_files_tool(),
        ]

        logger.debug(f"工具初始化完成: project_id={project_id}, branch={branch}, tools={[t.name for t in self._tools]}")

    def _create_get_file_tool(self) -> BaseTool:
        """创建获取文件内容的工具"""

        @tool
        def get_file_content(file_path: str) -> str:
            """
            获取项目中指定文件的代码内容。

            当用户要求查看、审查或分析特定文件时使用此工具。

            Args:
                file_path: 文件路径，例如: src/main.py, routes/api.py

            Returns:
                str: 文件内容或错误信息
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])
                branch = self._project_context["branch"]

                logger.debug(
                    f"获取文件: project_id={self._project_context['project_id']}, branch={branch}, file_path='{file_path}'"
                )

                content = gitlab.get_file_content(branch, file_path)

                if not content:
                    return f"错误：文件 '{file_path}' 不存在或无法访问。请检查文件路径是否正确。"

                # 格式化返回内容
                return f"""**文件路径**: {file_path}
**分支**: {branch}

**文件内容**:
```
{content}
```

请基于以上代码进行审查和分析。"""

            except Exception as e:
                logger.error(f"获取文件失败: {e}")
                return f"错误：获取文件失败 - {str(e)}"

        return get_file_content

    def _create_get_commits_tool(self) -> BaseTool:
        """创建获取提交历史的工具"""

        @tool
        def get_commits(ref_name: str = "main", per_page: int = 20, author: str = None) -> str:
            """
            获取项目的提交历史记录。

            当用户要求查看最近提交、提交历史或代码变更时使用此工具。

            Args:
                ref_name: 分支名称，例如: main, develop (默认: main)
                per_page: 返回的提交数量，默认20
                author: 按作者筛选（可选）

            Returns:
                str: 提交历史列表或错误信息
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])
                branch = ref_name or self._project_context["branch"]

                logger.debug(
                    f"获取提交历史: project_id={self._project_context['project_id']}, branch={branch}, per_page={per_page}"
                )

                commits = gitlab.get_commits(ref_name=branch, per_page=per_page, author=author)

                if not commits:
                    return "错误：未找到符合条件的提交记录。请检查分支名称、时间范围或作者筛选条件。"

                # 格式化提交列表
                from datetime import datetime

                lines = [f"**分支**: {branch}", f"**提交数量**: {len(commits)}", "", "**提交列表**:", ""]

                for i, commit in enumerate(commits, 1):
                    # 优先使用完整 SHA，fallback 到短 SHA
                    commit_id = commit.get("id", "")
                    short_id = commit.get("short_id", commit_id[:8] if commit_id else "unknown")
                    title = commit.get("title", "")
                    author = commit.get("author_name", "Unknown")
                    created_at = commit.get("created_at", "")

                    try:
                        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                        time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except (ValueError, TypeError):
                        time_str = created_at

                    message = commit.get("message", "")
                    if len(message) > 200:
                        message = message[:200] + "..."

                    lines.append(f"{i}. **{short_id}** - {title}")
                    lines.append(f"   作者: {author} | 时间: {time_str}")
                    lines.append(f"   完整 SHA: `{commit_id}`")  # 添加完整 SHA
                    lines.append(f"   {message}")
                    lines.append("")

                lines.append("请基于以上提交历史进行审查和分析。")

                return "\n".join(lines)

            except Exception as e:
                logger.error(f"获取提交历史失败: {e}")
                return f"错误：获取提交历史失败 - {str(e)}"

        return get_commits

    def _create_get_commit_diff_tool(self) -> BaseTool:
        """创建获取提交详细代码变更的工具"""

        @tool
        def get_commit_diff(commit_sha: str) -> str:
            """
            获取指定提交的详细代码变更内容。

            当用户要求查看"最新提交改了什么"、"提交的代码变更"、"具体修改了哪些代码"、"查看这次提交的diff"时使用此工具。

            Args:
                commit_sha: 提交的 SHA 值（可以是完整 SHA 或短 SHA，如 "72de0c85"）

            Returns:
                str: 格式化的代码变更内容
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])

                logger.info(
                    f"获取提交 diff: project_id={self._project_context['project_id']}, commit_sha='{commit_sha}'"
                )

                commit_data = gitlab.get_commit_diff(commit_sha)

                if not commit_data:
                    return f"错误：未找到提交 '{commit_sha}'。请检查 SHA 值是否正确。"

                # 格式化返回内容
                is_merge = commit_data.get("is_merge", False)
                merge_indicator = " 🔀" if is_merge else ""

                lines = [
                    f"**提交**: {commit_data.get('short_id', commit_sha)}{merge_indicator}",
                    f"**标题**: {commit_data.get('title', '')}",
                    f"**作者**: {commit_data.get('author_name', 'Unknown')}",
                    f"**时间**: {commit_data.get('created_at', '')}",
                    "",
                    "**代码变更**:",
                    "",
                ]

                diffs = commit_data.get("diffs", [])
                stats = commit_data.get("stats", {})
                if not diffs:
                    # diffs 为空，显示 stats 和诊断信息
                    if stats:
                        lines.append(" **变更统计**：")
                        additions = stats.get("additions", 0)
                        deletions = stats.get("deletions", 0)
                        total = stats.get("total", 0)
                        lines.append(f"- 新增行数: +{additions}")
                        lines.append(f"- 删除行数: -{deletions}")
                        lines.append(f"- 总变更: {total}")
                        lines.append("")
                        lines.append("⚠️ **未获取到详细 diff 内容**")
                        lines.append(
                            "GitLab API 未返回 diffs 数组，系统已尝试使用 compare API 回退方案但仍未获取到详细内容。"
                        )
                        lines.append("")
                        lines.append("**可能原因**：")
                        lines.append(f"- 提交 SHA: `{commit_sha}`")
                        lines.append("- GitLab API 对某些提交不返回完整 diffs")
                        lines.append("- 可能包含大文件或特殊文件类型")
                        lines.append("- GitLab 服务器配置限制")
                        lines.append("")
                        lines.append("**建议**：")
                        web_url = commit_data.get("web_url", "")
                        if web_url:
                            lines.append(f"- 访问 Web 查看完整变更: {web_url}")
                        lines.append("- 使用 `get_commits` 查看其他提交")
                    else:
                        lines.append("⚠️ 未获取到代码变更数据。")
                        lines.append("")
                        lines.append("**可能原因**：")
                        lines.append(f"- 提交 SHA: `{commit_sha}`")
                        lines.append("- 这是一个空提交（使用 `--allow-empty` 创建）")
                        lines.append("- 或者这是初始提交但 compare API 失败")
                        lines.append("")
                        lines.append("**建议**：")
                        lines.append("- 可以使用 `get_commits` 查看最近的提交历史")
                else:
                    for i, diff in enumerate(diffs, 1):
                        old_path = diff.get("old_path", "")
                        new_path = diff.get("new_path", "")
                        is_new = diff.get("new_file", False)
                        is_deleted = diff.get("deleted_file", False)
                        is_renamed = diff.get("renamed_file", False)

                        # 文件状态标识
                        if is_new:
                            status = "新增"
                        elif is_deleted:
                            status = "删除"
                        elif is_renamed:
                            status = "重命名"
                        else:
                            status = "修改"

                        lines.append(f"{i}. **{status}**: `{new_path}`")
                        if is_renamed and old_path != new_path:
                            lines.append(f"   原路径: `{old_path}`")

                        # 添加 diff 内容
                        diff_content = diff.get("diff", "")
                        if diff_content:
                            # 限制 diff 长度，避免过长
                            if len(diff_content) > 3000:
                                diff_content = diff_content[:3000] + "\n... (diff 过长，已截断)"
                            lines.append(f"```diff\n{diff_content}\n```")

                        lines.append("")

                lines.append("请基于以上代码变更进行审查和分析。")

                return "\n".join(lines)

            except Exception as e:
                logger.error(f"获取提交 diff 失败: {e}")
                return f"错误：获取提交 diff 失败 - {str(e)}"

        return get_commit_diff

    def _create_get_file_tree_tool(self) -> BaseTool:
        """创建获取文件树/目录结构的工具"""

        @tool
        def get_file_tree(path: str = "") -> str:
            """
            获取项目的目录结构和文件列表。

            当用户要求查看目录结构、浏览项目文件、列出目录内容时使用此工具。

            Args:
                path: 目录路径（可选），留空显示根目录

            Returns:
                str: 目录结构或错误信息
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])
                branch = self._project_context["branch"]

                logger.debug(
                    f"获取文件树: project_id={self._project_context['project_id']}, branch={branch}, path='{path}'"
                )

                items = gitlab.get_file_tree(branch, path)

                if not items:
                    return f"错误：目录 '{path}' 为空或不存在。"

                # 格式化返回内容
                lines = [f"**分支**: {branch}", f"**路径**: {path or '（根目录）'}", "", "**目录结构**:", ""]

                for item in items:
                    icon = "📁" if item["type"] == "tree" else "📄"
                    size_info = f" ({item['size']} bytes)" if item["type"] == "blob" else ""
                    lines.append(f"{icon} `{item['name']}`{size_info}")
                    lines.append(f"   路径: `{item['path']}`")
                    lines.append("")

                return "\n".join(lines)

            except Exception as e:
                logger.error(f"获取文件树失败: {e}")
                return f"错误：获取文件树失败 - {str(e)}"

        return get_file_tree

    def _create_get_branches_tool(self) -> BaseTool:
        """创建获取分支列表的工具"""

        @tool
        def get_branches() -> str:
            """
            获取项目的所有分支列表。

            当用户要求查看分支、有哪些分支、列出所有分支时使用此工具。

            Returns:
                str: 分支列表或错误信息
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])

                logger.debug(f"获取分支列表: project_id={self._project_context['project_id']}")

                branches = gitlab.get_branches()

                if not branches:
                    return "错误：未找到任何分支。"

                # 格式化返回内容
                lines = [f"**分支数量**: {len(branches)}", "", "**分支列表**:", ""]

                for i, branch in enumerate(branches, 1):
                    lines.append(f"{i}. **{branch['name']}**")
                    lines.append(f"   最新提交: `{branch['commit'][:12]}`")
                    lines.append("")

                return "\n".join(lines)

            except Exception as e:
                logger.error(f"获取分支列表失败: {e}")
                return f"错误：获取分支列表失败 - {str(e)}"

        return get_branches

    def _create_compare_branches_tool(self) -> BaseTool:
        """创建比较分支/提交的工具"""

        @tool
        def compare_branches(from_ref: str, to_ref: str) -> str:
            """
            比较两个分支或提交之间的代码差异。

            当用户要求比较分支、查看分支差异、两个分支有什么不同时使用此工具。

            Args:
                from_ref: 源分支/提交（如 "main", "abc123"）
                to_ref: 目标分支/提交（如 "dev", "def456"）

            Returns:
                str: 比较结果或错误信息
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])

                logger.debug(f"比较分支: project_id={self._project_context['project_id']}, from={from_ref}, to={to_ref}")

                result = gitlab.compare(from_ref, to_ref)

                if not result:
                    return f"错误：无法比较 '{from_ref}' 和 '{to_ref}'。请确认分支或提交存在。"

                # 格式化返回内容
                lines = [f"**比较**: `{from_ref}` → `{to_ref}`", ""]

                # 显示提交列表
                commits = result.get("commits", [])
                if commits:
                    lines.append(f"**包含提交**: {len(commits)} 个")
                    lines.append("")
                    for i, commit in enumerate(commits[:10], 1):  # 最多显示10个
                        short_id = commit.get("short_id", commit["id"][:8])
                        title = commit.get("title", "")
                        lines.append(f"{i}. `{short_id}` - {title}")
                    if len(commits) > 10:
                        lines.append(f"... 还有 {len(commits) - 10} 个提交")
                    lines.append("")

                # 显示文件变更
                diffs = result.get("diff", [])
                if diffs:
                    lines.append(f"**文件变更**: {len(diffs)} 个文件")
                    lines.append("")
                    for i, diff in enumerate(diffs[:20], 1):  # 最多显示20个文件
                        new_path = diff.get("new_path", "")
                        old_path = diff.get("old_path", "")

                        if diff.get("new_file", False):
                            status = "新增"
                        elif diff.get("deleted_file", False):
                            status = "删除"
                        elif diff.get("renamed_file", False):
                            status = "重命名"
                        else:
                            status = "修改"

                        lines.append(f"{i}. **{status}**: `{new_path}`")
                        if old_path and old_path != new_path:
                            lines.append(f"   原路径: `{old_path}`")
                    if len(diffs) > 20:
                        lines.append(f"... 还有 {len(diffs) - 20} 个文件")
                else:
                    lines.append("**文件变更**: 无差异")

                lines.append("")
                lines.append("请基于以上差异进行审查和分析。")

                return "\n".join(lines)

            except Exception as e:
                logger.error(f"比较分支失败: {e}")
                return f"错误：比较分支失败 - {str(e)}"

        return compare_branches

    def _create_search_files_tool(self) -> BaseTool:
        """创建搜索文件的工具"""

        @tool
        def search_files(query: str, branch: str | None = None) -> str:
            """
            在项目中搜索文件（按文件名搜索）。

            当用户要求搜索文件、查找文件、找不到文件时使用此工具。

            Args:
                query: 搜索关键词（文件名）
                branch: 分支名称（可选，默认使用当前分支）

            Returns:
                str: 搜索结果或错误信息
            """
            try:
                gitlab = GitLabPlatform(self._project_context["project_data"])
                search_branch = branch or self._project_context["branch"]

                logger.debug(
                    f"搜索文件: project_id={self._project_context['project_id']}, branch={search_branch}, query='{query}'"
                )

                results = gitlab.search_files(search_branch, query)

                if not results:
                    return f"未找到包含 '{query}' 的文件。"

                # 格式化返回内容
                lines = [
                    f"**分支**: {search_branch}",
                    f"**搜索关键词**: '{query}'",
                    f"**找到**: {len(results)} 个结果",
                    "",
                    "**搜索结果**:",
                    "",
                ]

                for i, file in enumerate(results, 1):
                    file_name = file.get("file_name", file.get("name", "unknown"))
                    file_path = file.get("path", file.get("file_path", "unknown"))
                    lines.append(f"{i}. `{file_name}`")
                    lines.append(f"   路径: `{file_path}`")
                    lines.append("")

                lines.append("请使用 get_file_content 工具查看具体文件内容。")

                return "\n".join(lines)

            except Exception as e:
                logger.error(f"搜索文件失败: {e}")
                return f"错误：搜索文件失败 - {str(e)}"

        return search_files

    def bind_tools(self):
        """
        将工具绑定到 LLM

        Returns:
            绑定了工具的 LLM 实例
        """
        if not self._tools:
            logger.warning("没有可用的工具")
            return self.llm

        logger.debug(f"绑定 {len(self._tools)} 个工具到 LLM: {[t.name for t in self._tools]}")
        return self.llm.bind_tools(self._tools)

    async def chat_with_tools(
        self,
        messages: list[dict[str, str]],
        max_iterations: int = 5,
        stream_callback=None,
    ) -> str:
        """
        带工具调用的对话

        Args:
            messages: 对话消息列表，格式: [{"role": "user", "content": "..."}]
            max_iterations: 最大工具调用迭代次数
            stream_callback: 流式回调函数，用于 SSE 输出

        Returns:
            str: AI 最终回复
        """
        # 转换消息格式
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            elif msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "tool":
                # 工具消息在循环中处理
                langchain_messages.append(
                    ToolMessage(content=msg["content"], tool_call_id=msg.get("tool_call_id", "unknown"))
                )

        # 绑定工具
        llm_with_tools = self.bind_tools()

        # 工具调用循环
        for iteration in range(max_iterations):
            logger.debug(f"LLM 调用迭代 {iteration + 1}/{max_iterations}")

            # 防止无限循环：如果达到最大迭代次数的 80%，记录警告
            if iteration >= max_iterations * 0.8:
                logger.warning(f"接近最大迭代次数 ({iteration + 1}/{max_iterations})，可能存在工具调用循环")

            # 调用 LLM
            response = await llm_with_tools.ainvoke(langchain_messages)

            # 检查是否有工具调用
            if hasattr(response, "tool_calls") and response.tool_calls:
                logger.debug(f"检测到 {len(response.tool_calls)} 个工具调用")

                # 添加 AI 响应到消息列表
                langchain_messages.append(response)

                # 执行工具调用
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    tool_id = tool_call["id"]

                    logger.debug(f"执行工具: {tool_name}, 参数: {tool_args}")

                    # 查找并执行工具
                    tool = next((t for t in self._tools if t.name == tool_name), None)
                    if tool:
                        try:
                            result = tool.invoke(tool_args)
                            logger.debug(f"工具执行成功: {tool_name}")
                        except Exception as e:
                            logger.error(f"工具执行失败: {tool_name}, 错误: {e}")
                            result = f"错误：{str(e)}"
                    else:
                        logger.warning(f"未找到工具: {tool_name}")
                        result = f"错误：未找到工具 {tool_name}"

                    # 添加工具结果到消息列表
                    langchain_messages.append(ToolMessage(content=result, tool_call_id=tool_id))

                # 继续下一轮迭代，让 LLM 基于工具结果生成回复
                continue
            else:
                # 没有工具调用，返回最终回复
                logger.debug(f"LLM 返回最终回复（{len(response.content)} 字符）")
                return response.content

        logger.warning("达到最大迭代次数，可能存在无限循环")
        # 返回最后一条消息的内容
        if langchain_messages and hasattr(langchain_messages[-1], "content"):
            return langchain_messages[-1].content
        return "抱歉，处理请求时出现问题。"

    async def chat_with_tools_stream(
        self,
        messages: list[dict[str, str]],
        max_iterations: int = 5,
    ):
        """
        带工具调用的流式对话

        Args:
            messages: 对话消息列表
            max_iterations: 最大工具调用迭代次数

        Yields:
            dict: {"type": "chunk" | "tool_call" | "done", "content" | "tool" | "args"}
        """
        # 转换消息格式
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            elif msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "tool":
                langchain_messages.append(
                    ToolMessage(content=msg["content"], tool_call_id=msg.get("tool_call_id", "unknown"))
                )

        # 绑定工具
        llm_with_tools = self.bind_tools()

        # 工具调用循环
        for iteration in range(max_iterations):
            logger.debug(f"LLM 调用迭代 {iteration + 1}/{max_iterations}")

            # 防止无限循环：如果达到最大迭代次数的 80%，记录警告
            if iteration >= max_iterations * 0.8:
                logger.warning(f"接近最大迭代次数 ({iteration + 1}/{max_iterations})，可能存在工具调用循环")

            # 先用非流式调用检查是否有工具调用
            response = await llm_with_tools.ainvoke(langchain_messages)

            # 检查是否有工具调用
            if hasattr(response, "tool_calls") and response.tool_calls:
                logger.debug(f"检测到 {len(response.tool_calls)} 个工具调用")
                langchain_messages.append(response)

                # 执行工具调用
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]
                    tool_id = tool_call["id"]

                    logger.debug(f"执行工具: {tool_name}, 参数: {tool_args}")
                    yield {"type": "tool_call", "tool": tool_name, "args": tool_args}

                    # 查找并执行工具
                    tool_obj = next((t for t in self._tools if t.name == tool_name), None)
                    if tool_obj:
                        try:
                            result = tool_obj.invoke(tool_args)
                            logger.debug(f"工具执行成功: {tool_name}")
                        except Exception as e:
                            logger.error(f"工具执行失败: {tool_name}, 错误: {e}")
                            result = f"错误：{str(e)}"
                    else:
                        logger.warning(f"未找到工具: {tool_name}")
                        result = f"错误：未找到工具 {tool_name}"

                    langchain_messages.append(ToolMessage(content=result, tool_call_id=tool_id))

                # 继续下一轮迭代，让 LLM 基于工具结果生成回复
                continue

            # 没有工具调用，流式输出回复内容
            if hasattr(response, "content") and response.content:
                logger.debug(f"LLM 返回最终回复（{len(response.content)} 字符）")
                # 流式输出内容
                for char in response.content:
                    yield {"type": "chunk", "content": char}

            yield {"type": "done"}
            return

        logger.warning("达到最大迭代次数")

        # 给前端返回提示信息
        warning_message = "\n\n⚠️ 已达到最大探索深度。如果你需要更详细的信息，请具体指定要查看的文件或提交。"

        # 流式输出警告消息
        for char in warning_message:
            yield {"type": "chunk", "content": char}

        yield {"type": "done"}
