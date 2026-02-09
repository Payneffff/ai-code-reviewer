# 对话审查文件访问功能设计

**日期**: 2025-02-09
**状态**: 设计完成，待实施
**优先级**: 高

## 一、问题背景

当前对话审查功能中，用户无法直接让 AI 访问项目文件进行审查。用户需要手动复制粘贴代码内容，体验不佳。

**用户场景**：
```
用户: "审查 main.js 的语法规范问题"
AI: "我看不到文件内容，请粘贴代码..."
```

**期望行为**：
```
用户: "审查 main.js 的语法规范问题"
AI: 自动获取文件内容并进行审查分析
```

## 二、核心设计

### 2.1 整体架构

采用 **Function Calling** 方案，让 LLM 主动调用文件获取工具：

```
用户消息
  ↓
LLM 分析（携带工具定义）
  ↓
AI 识别文件名 → 调用 get_file_content 工具
  ↓
系统执行工具 → 调用 GitLab API 获取文件
  ↓
文件内容注入上下文 → AI 继续审查
  ↓
流式输出审查结果
```

### 2.2 技术选型

| 项目 | 方案 |
|------|------|
| 文件访问范围 | 用户明确指定的文件 |
| 获取方式 | 后端自动检测并获取 |
| 文件名识别 | AI 工具调用（Function Calling）|
| LLM 模型 | GLM-4.7-Flash（通过 Ollama）|
| Git 平台 | GitLab API |

## 三、实现方案

### 3.1 工具定义（Tool Definition）

定义 `get_file_content` 工具供 GLM-4 调用：

```python
FILE_CONTENT_TOOL = {
    "type": "function",
    "function": {
        "name": "get_file_content",
        "description": "获取项目中指定文件的内容，用于代码审查和分析。"
                      "当用户提到文件路径或文件名时调用此工具。",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "文件路径，如 'src/main.js' 或 'main.js'"
                },
                "ref": {
                    "type": "string",
                    "description": "Git 引用（分支名、提交 ID 或 tag），默认使用会话分支"
                }
            },
            "required": ["file_path"]
        }
    }
}
```

### 3.2 文件工具执行器

创建 `src/utils/file_tool_executor.py`：

```python
class FileToolExecutor:
    """文件内容获取工具执行器"""

    MAX_FILE_SIZE = 100 * 1024  # 100KB
    MAX_FILE_LINES = 1000

    def __init__(self, project_id: int, branch: str):
        self.project_id = project_id
        self.branch = branch
        self.db = DatabaseFactory.create_database()
        self.project = self.db.get_project(project_id)
        self._cache = {}

    def execute(self, file_path: str, ref: str = None) -> dict:
        """执行文件获取"""
        # 1. 调用 GitLab API
        # 2. 处理错误
        # 3. 返回文件内容或错误信息

    def format_file_context(self, file_path: str, content: str) -> str:
        """格式化文件内容用于注入对话"""
```

### 3.3 LLM 客户端扩展

#### 修改 BaseClient 接口

`src/llm/client/base.py`:

```python
def chat(
    self,
    messages: list[dict],
    tools: list[dict] | None = None  # 新增
) -> dict:
    pass

def stream_completions(
    self,
    messages: list[dict],
    tools: list[dict] | None = None  # 新增
) -> Iterator[str]:
    pass
```

#### Ollama 客户端实现

`src/llm/client/ollama.py`:

```python
def stream_completions(self, messages, tools=None):
    payload = {
        "model": self.model,
        "messages": messages,
        "stream": True,
    }

    if tools:
        payload["tools"] = tools

    # 处理 tool_calls 响应
    response = requests.post(...)
    # 检测并保存工具调用信息
```

### 3.4 路由层集成

修改 `routes/chat_review.py` 的 `chat_review_stream` 函数：

```python
async def chat_review_stream(...):
    # 获取会话信息
    session = service.get_session(session_id)
    branch = session.get('branch') or 'main'

    # 创建工具执行器
    executor = FileToolExecutor(project_id, branch)

    # 构建上下文
    context = service.build_context(session_id, project_id, max_messages=10)
    context.append({"role": "user", "content": message})

    # 工具定义
    tools = [FILE_CONTENT_TOOL]

    async def generate():
        max_iterations = 5  # 防止无限循环

        for i in range(max_iterations):
            # 调用 LLM
            chunks = await loop.run_in_executor(
                get_global_executor(),
                llm_client.stream_completions,
                context,
                tools
            )

            # 收集响应并流式输出
            response_text = ""
            for chunk in chunks:
                response_text += chunk
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

            # 检查是否有工具调用
            if not hasattr(llm_client, 'last_tool_calls'):
                break

            # 执行工具调用
            tool_results = executor.execute_tool_calls(llm_client.last_tool_calls)

            # 将结果注入上下文
            for result in tool_results:
                if result['success']:
                    context.append({
                        "role": "tool",
                        "content": result['content'],
                        "tool_call_id": result['id']
                    })
                else:
                    context.append({
                        "role": "system",
                        "content": f"[系统提示] {result['error']}"
                    })
```

## 四、错误处理

### 4.1 文件获取错误

| 错误类型 | 处理方式 |
|---------|---------|
| 文件不存在 (404) | 返回友好提示："文件 xxx 不存在，请检查路径" |
| 权限不足 (403) | 提示检查 GitLab Token 权限 |
| 文件过大 | 截断或提示只支持 100KB 以内文件 |
| 网络错误 | 返回错误信息，让 AI 告知用户 |

### 4.2 工具调用降级

如果工具调用失败，将错误信息作为系统消息注入上下文，让 AI 自己回复用户：

```python
if not result['success']:
    context.append({
        "role": "system",
        "content": f"[系统提示] {result['error']}"
    })
```

## 五、性能优化

### 5.1 文件缓存

使用 `lru_cache` 缓存已获取的文件：

```python
from functools import lru_cache

class FileToolExecutor:
    @lru_cache(maxsize=100)
    def get_file_cached(self, file_path: str, ref: str) -> str:
        return self.gitlab_client.get_file(file_path, ref)
```

### 5.2 大文件限制

- 文件大小限制：100KB
- 行数限制：1000 行
- 超出部分截断并提示

## 六、文件清单

### 新增文件

- `src/utils/file_tool_executor.py` - 文件工具执行器

### 修改文件

- `src/llm/client/base.py` - 添加 tools 参数
- `src/llm/client/ollama.py` - 实现 Function Calling
- `routes/chat_review.py` - 集成工具调用流程
- `src/service/chat_review_service.py` - 更新系统提示词

## 七、测试计划

### 7.1 功能测试

- [ ] 用户说"审查 main.js"，AI 能正确获取文件
- [ ] 用户说"分析 src/utils/helper.js"，路径正确解析
- [ ] 文件不存在时返回友好错误
- [ ] 文件过大时正确截断
- [ ] 多次工具调用正常工作

### 7.2 边界测试

- [ ] 不支持的文件类型（如图片）
- [ ] 超大文件（> 1MB）
- [ ] 特殊字符路径
- [ ] 不存在的分支

## 八、后续优化

1. **支持更多文件操作**：读取目录结构、搜索文件内容
2. **多文件审查**：一次性审查多个文件
3. **Diff 分析**：对比两个分支的文件差异
4. **智能补全**：根据已有文件自动补全路径

## 九、风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| GLM-4 工具调用不稳定 | 高 | 添加降级方案（正则匹配） |
| 大文件导致 Token 超限 | 中 | 文件大小限制和截断 |
| GitLab API 限流 | 中 | 添加缓存和错误重试 |
| 恶意路径注入 | 低 | 路径验证和沙箱 |
