# 提交历史审查功能设计

**日期**: 2025-02-09
**设计者**: Claude Code
**状态**: 待实施

## 功能概述

让用户可以在对话中通过自然语言查询提交历史，例如：
- "审查最近5次提交"
- "看看 liupf 昨天的提交"
- "显示 main 分支的最新变更"

## 技术方案

### 1. 工具定义

新增 `get_commits` 工具，使用 GitLab API 标准参数格式：

```python
GET_COMMITS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_commits",
        "description": "获取项目的提交历史列表。支持按作者、时间范围、数量筛选。"
                      "例如：用户说'审查最近5次提交'，调用此工具。",
        "parameters": {
            "type": "object",
            "properties": {
                "ref_name": {
                    "type": "string",
                    "description": "分支名称或标签，默认为当前会话分支"
                },
                "since": {
                    "type": "string",
                    "description": "起始时间戳（Unix timestamp），例如：1704067200"
                },
                "until": {
                    "type": "string",
                    "description": "结束时间戳（Unix timestamp），例如：1704153600"
                },
                "author": {
                    "type": "string",
                    "description": "按作者筛选，例如：'liupf'"
                },
                "per_page": {
                    "type": "integer",
                    "description": "返回数量，默认20，最大100"
                }
            },
            "required": []
        }
    }
}
```

### 2. 执行器设计

创建 `CommitToolExecutor` 类：

```python
class CommitToolExecutor:
    """提交历史工具执行器"""

    def __init__(self, project_id: int, branch: str):
        self.project_id = project_id
        self.branch = branch
        # 初始化 GitLab API 客户端

    def execute(self, ref_name=None, since=None, until=None, author=None, per_page=20):
        """调用 GitLab API 获取提交列表"""
        commits = self.gitlab.get_commits(
            ref_name=ref_name or self.branch,
            since=since,
            until=until,
            author=author,
            per_page=min(per_page, 100)
        )
        return self.format_commits(commits)

    def format_commits(self, commits):
        """格式化为易读的摘要"""
        return [
            {
                "id": commit["id"],
                "short_id": commit["short_id"],
                "title": commit["title"],
                "author": commit["author_name"],
                "created_at": commit["created_at"],
                "message": commit["message"][:200] + "..." if len(commit["message"]) > 200 else commit["message"]
            }
            for commit in commits
        ]

    def get_commit_diff(self, commit_id):
        """获取指定提交的详细变更（按需加载）"""
        return self.gitlab.get_commit_diff(commit_id)
```

### 3. 数据流

```
用户输入
    ↓
LLM 解析意图 → 调用 get_commits 工具
    ↓
CommitToolExecutor 查询 GitLab API
    ↓
返回提交摘要列表（不含详细 diff）
    ↓
LLM 生成回复（展示摘要）
    ↓
用户可以进一步要求"查看第3个提交的详细变更"
    ↓
LLM 调用 get_commit_diff 工具（可选扩展）
    ↓
返回详细 diff 内容
```

### 4. 系统提示词更新

在 `INITIAL_PROMPT_TEMPLATE` 中添加：

```
**提交历史访问能力**：
你可以查询项目的提交历史。当用户问及"最近提交"、"某某作者的提交"、"某时间段的变更"时，调用 get_commits 工具获取提交列表。返回的数据包含提交摘要（标题、作者、时间）。
```

## 文件结构

```
src/utils/
├── commit_tool_executor.py    # 新增：CommitToolExecutor
├── tool_definitions.py        # 修改：添加 GET_COMMITS_TOOL
```

## 实施步骤

1. 在 `tool_definitions.py` 添加 `GET_COMMITS_TOOL`
2. 创建 `commit_tool_executor.py` 实现 `CommitToolExecutor`
3. 在 `chat_review.py` 路由中集成新工具
4. 更新系统提示词
5. 测试自然语言查询

## 设计决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 解析方式 | 智能 LLM 解析 | 灵活性最高，无需编写复杂的解析逻辑 |
| 筛选维度 | 时间 + 数量 + 作者 | GitLab API 原生支持，覆盖常见场景 |
| 加载策略 | 摘要 + 按需加载 | 减少初始数据量，提升响应速度 |
| 时间戳计算 | LLM 直接计算 | 减少中间转换，让 LLM 处理自然语言 |
| 参数格式 | GitLab API 格式 | 无需额外映射，降低复杂度 |
