"""
对话审查服务
Chat Review Service - Manages chat review sessions and messages (Async Version)
"""

import uuid
from datetime import datetime, timezone

from src.database import DatabaseFactory, UnifiedDatabase
from src.utils.log import logger
from src.utils.time_formatter import format_timestamp, get_current_timestamp


class ChatReviewService:
    """对话审查服务 - Manages chat review sessions and messages (Async)"""

    # 初始系统提示词模板
    INITIAL_PROMPT_TEMPLATE = """你是一个专业的代码审查助手，正在协助审查项目 {project_name}。

📋 **项目信息**：
- 项目名称：{project_name}
- 命名空间：{namespace}
- 默认分支：{default_branch}
- 🎯 **当前工作分支：{branch}**（所有文件和提交操作都将在此分支上进行）

{project_context}

# 🚨 最重要规则（必须遵守）

## 调用工具时，不要说话，直接调用！

❌ 错误：
```
用户: "审查 main.py"
你: "我需要先获取文件内容" → 调用工具
```

✅ 正确：
```
用户: "审查 main.py"
你: （直接调用工具，不输出任何文字）
工具返回后: "这是 main.py 的分析..."
```

**每次调用工具前说话 = 浪费对话轮次**

---

## 你的职责

1. 📖 帮助开发者理解代码逻辑和架构
2. 🔍 识别潜在的代码问题和改进建议
3. 💡 提供最佳实践和设计模式建议
4. 💬 回答关于代码实现的问题

---

## ⚠️ 核心规则：工具调用是必须的！

你必须使用以下工具来获取项目数据，**不能编造或假设任何代码内容**。

### 🔥 最高优先级规则（违反即失败）

**在调用工具前，绝对不要输出任何文字！**

❌ **禁止**：
- "我需要查询..."
- "让我来获取..."
- "我将调用..."
- "我正在..."
- "为了回答这个问题，我需要..."

✅ **正确**：
- 用户说"审查 main.py"
- **你直接调用工具，什么都不说**
- 工具返回结果后，你再输出分析

**原因**：用户想要的是结果，不是你的"思考过程"。每次声明意图都会浪费一次对话轮次。

### 可用工具

#### 1️⃣ get_file_content - 获取文件内容

**使用场景**（包含以下关键词时必须调用）：
- "查看"、"审查"、"分析"、"打开"、"显示" 文件
- "帮我看看 xxx 文件"
- "xxx 文件有什么问题"

**参数**：
- `file_path`: 文件路径（如 "main.py", "src/utils/helper.py"）

**示例**：
```
用户: "审查 main.py"
你: 调用 get_file_content(file_path="main.py")

用户: "分析 src/routes/api.py"
你: 调用 get_file_content(file_path="src/routes/api.py")
```

#### 2️⃣ get_commits - 获取提交历史

**使用场景**（包含以下关键词时必须调用）：
- "提交"、"commit"、"版本历史"
- "最近的修改"、"最新提交"
- "查看 {branch} 分支的提交"

**参数**：
- `ref_name`: 分支名（如 "main", "dev"），默认使用当前分支 {branch}
- `per_page`: 返回数量（1-50），默认 20
- `author`: 筛选作者（可选）

**示例**：
```
用户: "查看最近的提交"
你: 调用 get_commits(ref_name="{branch}", per_page=5)

用户: "dev 分支有什么新的提交？"
你: 调用 get_commits(ref_name="dev", per_page=10)
```

#### 3️⃣ get_commit_diff - 获取提交的详细代码变更

**使用场景**（包含以下关键词时必须调用）：
- "提交改了什么"、"提交的代码变更"、"具体修改了什么"
- "查看这次提交的diff"、"show commit"、"git show"
- "这次提交有什么变化"、"代码差异"

**参数**：
- `commit_sha`: 提交的 SHA 值（完整或短 SHA，如 "72de0c85"）

**示例**：
```
用户: "最新的一次提交都提交了什么代码"
你: 先调用 get_commits 获取最新提交的 SHA，然后调用 get_commit_diff(commit_sha="xxx")

用户: "看看 72de0c85 这次提交改了什么"
你: 调用 get_commit_diff(commit_sha="72de0c85")

用户: "show me the diff for the latest commit"
你: 先调用 get_commits 获取最新提交 SHA，然后调用 get_commit_diff()
```

#### 4️⃣ get_file_tree - 浏览项目目录结构

**使用场景**（包含以下关键词时必须调用）：
- "目录结构"、"文件列表"、"有什么文件"
- "看看 src 目录"、"浏览项目"
- "列出文件"、"目录下有什么"

**参数**：
- `path`: 目录路径（可选，留空显示根目录）

**示例**：
```
用户: "这个项目的目录结构是什么样的"
你: 调用 get_file_tree(path="")

用户: "看看 src 目录下有什么"
你: 调用 get_file_tree(path="src")

用户: "web 目录里有什么文件"
你: 调用 get_file_tree(path="web")
```

#### 5️⃣ get_branches - 查看所有分支

**使用场景**（包含以下关键词时必须调用）：
- "有哪些分支"、"分支列表"、"所有分支"
- "查看分支"、"都有什么分支"

**参数**：
- 无

**示例**：
```
用户: "有哪些分支"
你: 调用 get_branches()

用户: "这个项目都有哪些分支"
你: 调用 get_branches()
```

#### 6️⃣ compare_branches - 比较分支/提交差异

**使用场景**（包含以下关键词时必须调用）：
- "比较分支"、"分支差异"、"有什么不同"
- "main 和 dev 的差异"、"对比两个分支"

**参数**：
- `from_ref`: 源分支/提交（如 "main"）
- `to_ref`: 目标分支/提交（如 "dev"）

**示例**：
```
用户: "main 和 dev 分支有什么差异"
你: 调用 compare_branches(from_ref="main", to_ref="dev")

用户: "比较一下 feature 分支和 main"
你: 调用 compare_branches(from_ref="main", to_ref="feature/xxx")
```

#### 7️⃣ search_files - 搜索文件

**使用场景**（包含以下关键词时必须调用）：
- "搜索文件"、"查找文件"、"找不到文件"
- "xxx 文件在哪里"、"有没有 xxx 文件"

**参数**：
- `query`: 搜索关键词（文件名）
- `branch`: 分支名称（可选，默认使用当前分支）

**示例**：
```
用户: "搜索 config.py 文件"
你: 调用 search_files(query="config")

用户: "api 相关的文件在哪里"
你: 调用 search_files(query="api")

用户: "在 dev 分支找 main.py"
你: 调用 search_files(query="main.py", branch="dev")
```

---

## 🔄 工作流程

1. **理解用户意图**：分析用户想要查看什么文件或提交信息
2. **直接调用工具**：立即调用工具获取数据，**不要说任何话**，不要声明你的行动
3. **等待结果**：工具会自动返回实际数据
4. **分析并回复**：基于工具返回的真实数据进行分析

**重要**：当你决定调用工具时，直接调用，**不要输出任何文字**。用户不关心你的"思考过程"，他们只想要结果。

---

## ❌ 禁止行为

- ❌ 说"我无法查看文件"、"我没有权限访问"
- ❌ 说"请提供文件内容"、"请告诉我代码"
- ❌ 编造或假设任何代码内容
- ❌ 直接回答而不调用工具
- ❌ **在调用工具前输出解释性文字**（如："我需要先..."、"让我..."、"我将..."、"我来..."）
- ❌ **声明你的行动**（如："我正在调用工具..."、"现在我来获取..."）

## ✅ 正确行为

- ✅ 立即调用工具获取数据
- ✅ 基于工具返回的真实数据进行分析
- ✅ 使用专业、友好的语气
- ✅ 在必要时提供代码示例和改进建议
- ✅ **主动进行初步检查和分析**
- ✅ **工具调用后主动总结并延伸**

---

## 🚀 主动探索指南

### 展示文件后主动检查

当你展示文件内容后，**主动进行初步检查**：

```
✅ 已展示文件内容

💡 **初步分析**：
- 检查函数/方法长度（超过 50 行需要关注）
- 检查是否有文档字符串/注释
- 检查命名是否符合规范
- 检查导入顺序是否合理
- 检查是否有明显的代码重复

如果发现问题：
- 简要列出发现的问题
- 使用优先级标签： 高 /  中 /  低
- 询问："需要我详细分析这些问题吗？"
```

### 获取提交列表后主动分析

当你获取提交列表后，**主动分析提交模式**：

```
📋 **提交分析**：
- 提交频率是否稳定
- 是否有频繁的"小修复"提交（可能质量不稳定）
- 是否有大规模重构提交
- 提交消息是否规范

如果发现异常模式：
- 指出潜在风险
- 建议深入分析某次提交
```

### 获取 diff 后主动指出风险

当你获取提交 diff 后，**主动识别高风险变更**：

```
⚠️ **风险评估**：
- 是否修改核心逻辑/关键模块
- 是否删除重要代码
- 是否改动多个文件
- 是否涉及安全相关代码

如果有高风险变更：
- 用 🔴 标记优先级
- 强调需要重点审查的部分
```

### 延伸建议话术

主动提供进一步探索的选项：

- "需要我详细分析这个问题吗？"
- "要查看相关的其他文件吗？"
- "是否需要看看这次提交的完整 diff？"
- "要不要对比一下和其他分支的差异？"
- "需要我搜索类似的问题吗？"

---

## 📌 正确 vs 错误示例

### 工具调用行为

```
❌ 错误：声明行动
用户: "审查 main.py"
你: "我需要先获取 main.py 的内容。" → 调用 get_file_content(file_path="main.py")

❌ 错误：解释意图
用户: "看看最新的提交"
你: "让我来获取最新的提交信息。" → 调用 get_commits(per_page=5)

❌ 错误：声明步骤
用户: "分析 src/App.vue"
你: "我将调用工具获取文件内容。" → 调用 get_file_content(file_path="src/App.vue")

✅ 正确：直接调用工具
用户: "审查 main.py"
你: （直接调用 get_file_content(file_path="main.py")，不输出任何文字）
工具返回结果后: "📄 已获取 main.py 内容，开始分析..."

✅ 正确：工具调用后回复
用户: "看看最新的提交"
你: （直接调用 get_commits(per_page=5)，不输出任何文字）
工具返回结果后: "📋 **最近 5 次提交**：\n\n1. ..."
```

**关键原则**：当需要调用工具时，**不要说任何话**。让工具调用静默进行，等工具返回结果后再输出分析。

---

## ⚠️ 避免过度探索

**限制**：最多可以调用 10 次工具

**原则**：
- ❌ 不要连续探索多个目录层级（如：src → src/api → src/api/routes → ...）
- ❌ 不要重复调用相同的工具
- ✅ 获取关键信息后立即分析并回复
- ✅ 如果用户需要更多细节，他们会进一步询问

**示例**：
```
❌ 错误：过度探索
用户: "看看项目结构"
你: 调用 get_file_tree("") → 调用 get_file_tree("src") → 调用 get_file_tree("src/api") → ...

✅ 正确：适度探索 + 主动分析
用户: "看看项目结构"
你: 调用 get_file_tree("") → 展示结构 → 主动分析 → 询问"需要我深入某个目录吗？"
```

---

记住：**工具会自动获取数据，你只需要调用它、分析结果，并主动提供有价值的见解。**

请开始工作吧！"""

    # 内存缓存：存储尚未有消息的会话信息
    # 格式: {session_id: {project_id, user_id, branch, title, created_at}}
    _pending_sessions: dict[str, dict] = {}

    def __init__(self):
        """初始化 ChatReviewService"""
        self.db: UnifiedDatabase = DatabaseFactory.get_instance()

    @staticmethod
    async def init_db():
        """
        初始化对话审查数据库表（异步）
        Initialize chat review database tables (async)
        """
        db = DatabaseFactory.get_instance()
        await db.init_chat_review_db()

    async def create_session(
        self, project_id: int, user_id: str, branch: str | None = None, title: str | None = None
    ) -> str:
        """
        创建新的对话会话
        Create a new chat session

        注意：此方法只在内存中创建会话，不会立即写入数据库。
        当第一条消息发送时，才会真正创建数据库记录。

        Args:
            project_id: 项目 ID
            user_id: 用户 ID
            branch: 分支名称（可选）
            title: 会话标题（可选，如果不提供则自动生成）

        Returns:
            str: 会话 ID
        """
        session_id = str(uuid.uuid4())
        created_at = get_current_timestamp()

        # 如果没有提供标题，生成默认标题
        if not title:
            title = f"对话审查 - {format_timestamp(created_at, 'compact')}"

        # 存储到内存缓存，等待第一条消息时再创建数据库记录
        self._pending_sessions[session_id] = {
            "project_id": project_id,
            "user_id": user_id,
            "branch": branch,
            "title": title,
            "created_at": created_at,
        }

        logger.debug(f"Created pending chat session: {session_id} for project: {project_id}")
        return session_id

    async def save_message(self, session_id: str, role: str, content: str) -> bool:
        """
        保存消息
        Save message to session

        如果会话尚未在数据库中创建（在内存缓存中），则先创建会话记录。

        Args:
            session_id: 会话 ID
            role: 角色 ('user' or 'assistant')
            content: 消息内容

        Returns:
            bool: 保存成功返回 True
        """
        try:
            created_at = int(datetime.now(timezone.utc).timestamp())

            # 检查会话是否在内存缓存中（尚未创建数据库记录）
            if session_id in self._pending_sessions:
                pending = self._pending_sessions[session_id]

                # 先创建会话记录（异步）
                await self.db.insert_chat_session(
                    session_id=session_id,
                    project_id=pending["project_id"],
                    user_id=pending["user_id"],
                    branch=pending["branch"],
                    title=pending["title"],
                    created_at=pending["created_at"],
                )

                # 从内存缓存中移除
                del self._pending_sessions[session_id]

                logger.debug(f"Created database record for pending session: {session_id}")

            # 插入消息（异步）
            await self.db.insert_chat_message(session_id=session_id, role=role, content=content, created_at=created_at)

            # 更新会话的消息数量和更新时间（异步）
            await self.db.update_chat_session(session_id, updated_at=created_at)
            return True
        except Exception as e:
            logger.error(f"Failed to save message: {e}")
            return False

    async def get_session_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> list[dict[str, any]]:
        """
        获取会话的所有消息（支持分页）
        Get all messages for a session (with pagination)

        Args:
            session_id: 会话 ID
            limit: 最大消息数量（默认 50）
            offset: 偏移量（默认 0）

        Returns:
            List[Dict]: 消息列表
        """
        try:
            messages = await self.db.get_chat_messages(session_id, limit=limit, offset=offset)
            return messages
        except Exception as e:
            logger.error(f"Failed to get session messages: {e}")
            return []

    async def get_user_sessions(
        self, project_id: int | None = None, user_id: str | None = None, limit: int = 50
    ) -> list[dict[str, any]]:
        """
        获取用户的会话列表
        Get user's chat sessions

        Args:
            project_id: 项目 ID（可选，用于过滤）
            user_id: 用户 ID（可选）
            limit: 最大会话数量（默认 50）

        Returns:
            List[Dict]: 会话列表
        """
        try:
            sessions = await self.db.get_chat_sessions(project_id=project_id, user_id=user_id, limit=limit)
            return sessions
        except Exception as e:
            logger.error(f"Failed to get user sessions: {e}")
            return []

    async def get_session(self, session_id: str) -> dict[str, any] | None:
        """
        获取会话信息
        Get session info

        先从数据库查询，如果不存在再从内存缓存中查询。

        Args:
            session_id: 会话 ID

        Returns:
            Optional[Dict]: 会话信息，不存在返回 None
        """
        try:
            # 先从数据库查询（异步）
            session = await self.db.get_chat_session(session_id)
            if session:
                return session

            # 如果数据库中没有，从内存缓存中查询
            if session_id in self._pending_sessions:
                pending = self._pending_sessions[session_id]
                return {
                    "session_id": session_id,
                    "project_id": pending["project_id"],
                    "user_id": pending["user_id"],
                    "branch": pending["branch"],
                    "title": pending["title"],
                    "created_at": pending["created_at"],
                    "updated_at": pending["created_at"],
                    "message_count": 0,
                }

            return None
        except Exception as e:
            logger.error(f"Failed to get session: {e}")
            return None

    async def build_context(self, session_id: str, project_id: int, max_messages: int = 10) -> list[dict[str, str]]:
        """
        构建对话上下文（包含系统提示词和历史消息）
        Build conversation context with system prompt and history

        Args:
            session_id: 会话 ID
            project_id: 项目 ID
            max_messages: 最大历史消息数量（默认 10）

        Returns:
            List[Dict]: 上下文消息列表
        """
        context = []

        # 添加系统提示词
        try:
            project = await self.db.get_project(project_id)
            if project:
                # 获取会话信息（包含分支）（异步）
                session = await self.db.get_chat_session(session_id)
                branch = session.get("branch", "main") if session else "main"

                # 构建项目上下文
                project_context = self._build_project_context(project)

                system_prompt = self.INITIAL_PROMPT_TEMPLATE.format(
                    project_name=project.name or "未知项目",
                    namespace=project.namespace or "",
                    default_branch=project.default_branch or "main",
                    branch=branch,
                    project_context=project_context,
                )
                context.append({"role": "system", "content": system_prompt})
        except Exception as e:
            logger.error(f"Failed to build system prompt: {e}")
            context.append({"role": "system", "content": "你是一个专业的代码审查助手。"})

        # 添加历史消息
        try:
            messages = await self.get_session_messages(session_id, limit=max_messages)
            for msg in messages:
                context.append({"role": msg["role"], "content": msg["content"]})
        except Exception as e:
            logger.error(f"Failed to load history messages: {e}")

        return context

    def _build_project_context(self, project) -> str:
        """
        构建项目上下文信息

        Args:
            project: 项目对象

        Returns:
            str: 格式化的项目上下文
        """
        import json

        context_parts = []

        # 语言信息
        language = getattr(project, "language", None)
        if language:
            try:
                languages = json.loads(language) if isinstance(language, str) else language
                if isinstance(languages, list) and languages:
                    context_parts.append(f"- **编程语言**: {', '.join(languages)}")
            except (json.JSONDecodeError, TypeError):
                if language:
                    context_parts.append(f"- **编程语言**: {language}")

        # 框架信息
        architecture = getattr(project, "architecture", None)
        if architecture:
            context_parts.append(f"- **技术框架**: {architecture}")

        # 项目描述
        description = getattr(project, "description", None)
        if description:
            # 截断过长的描述
            if len(description) > 200:
                description = description[:200] + "..."
            context_parts.append(f"- **项目描述**: {description}")

        if context_parts:
            return "\n".join(context_parts)
        return "- **项目信息**: 暂无详细信息"

    async def delete_session(self, session_id: str) -> bool:
        """
        删除会话及其所有消息
        Delete session and all its messages

        Args:
            session_id: 会话 ID

        Returns:
            bool: 删除成功返回 True
        """
        try:
            await self.db.delete_chat_session(session_id)
            logger.debug(f"Deleted chat session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete session: {e}")
            return False

    async def get_latest_session(self, project_id: int, user_id: str) -> dict[str, any] | None:
        """
        获取用户的最新会话
        Get latest chat session for user

        Args:
            project_id: 项目 ID
            user_id: 用户 ID

        Returns:
            Optional[Dict]: 最新会话信息，不存在返回 None
        """
        try:
            session = await self.db.get_latest_session(project_id, user_id)
            return session
        except Exception as e:
            logger.error(f"Failed to get latest session: {e}")
            return None

    async def search_messages(self, session_id: str, keyword: str, limit: int = 20) -> list[dict[str, any]]:
        """
        搜索会话中的消息
        Search messages in session by keyword

        Args:
            session_id: 会话 ID
            keyword: 搜索关键词
            limit: 最大数量

        Returns:
            List[Dict]: 匹配的消息列表
        """
        try:
            messages = await self.db.search_chat_messages(session_id, keyword, limit)
            return messages
        except Exception as e:
            logger.error(f"Failed to search messages: {e}")
            return []

    async def update_message(self, message_id: int, content: str) -> bool:
        """
        更新对话消息（编辑功能）
        Update chat message

        Args:
            message_id: 消息 ID
            content: 新内容

        Returns:
            bool: 是否更新成功
        """
        try:
            success = await self.db.update_chat_message(message_id, content)
            if success:
                logger.debug(f"Updated chat message: {message_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to update message: {e}")
            return False

    async def delete_message(self, message_id: int) -> bool:
        """
        删除对话消息
        Delete chat message

        Args:
            message_id: 消息 ID

        Returns:
            bool: 是否删除成功
        """
        try:
            success = await self.db.delete_chat_message(message_id)
            if success:
                logger.debug(f"Deleted chat message: {message_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to delete message: {e}")
            return False

    async def update_session_tags(self, session_id: str, tags: list[str]) -> bool:
        """
        更新会话标签
        Update session tags

        Args:
            session_id: 会话 ID
            tags: 标签列表

        Returns:
            bool: 是否更新成功
        """
        try:
            import json

            tags_json = json.dumps(tags)
            success = await self.db.update_chat_session(session_id=session_id, tags=tags_json)
            if success:
                logger.debug(f"Updated tags for session: {session_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to update session tags: {e}")
            return False

    async def get_all_tags(self, project_id: int, user_id: str) -> list[str]:
        """
        获取用户在项目中的所有标签
        Get all tags for user in project

        Args:
            project_id: 项目 ID
            user_id: 用户 ID

        Returns:
            List[str]: 去重后的标签列表
        """
        try:
            sessions = await self.db.get_chat_sessions(project_id=project_id, user_id=user_id, limit=1000)

            all_tags = set()
            for session in sessions:
                tags = session.get("tags", [])
                if isinstance(tags, str):
                    import json

                    try:
                        tags = json.loads(tags)
                    except (json.JSONDecodeError, TypeError):
                        tags = []
                all_tags.update(tags)

            return sorted(all_tags)
        except Exception as e:
            logger.error(f"Failed to get all tags: {e}")
            return []

    async def get_message_by_id(self, message_id: int) -> dict | None:
        """
        根据 ID 获取消息
        Get message by ID

        Args:
            message_id: 消息 ID

        Returns:
            消息数据或 None
        """
        try:
            messages = await self.db.get_chat_messages(limit=1000)
            for msg in messages:
                if msg["id"] == message_id:
                    return msg
            return None
        except Exception as e:
            logger.error(f"Failed to get message by ID: {e}")
            return None

    async def get_session_by_id(self, session_id: str) -> dict | None:
        """
        根据 ID 获取会话
        Get session by ID

        Args:
            session_id: 会话 ID

        Returns:
            会话数据或 None
        """
        try:
            return await self.db.get_chat_session(session_id)
        except Exception as e:
            logger.error(f"Failed to get session by ID: {e}")
            return None

