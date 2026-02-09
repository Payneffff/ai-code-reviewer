"""
工具定义 - 用于 LLM Function Calling
Tool Definitions for LLM Function Calling
"""

# 文件内容获取工具
FILE_CONTENT_TOOL = {
    "type": "function",
    "function": {
        "name": "get_file_content",
        "description": "获取项目中指定文件的内容，用于代码审查和分析。"
                      "当用户提到文件路径或文件名时调用此工具。"
                      "例如：用户说'审查 main.js'，你应该调用此工具获取 main.js 的内容。",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "文件路径，如 'src/main.js' 或 'main.js'"
                },
                "ref": {
                    "type": "string",
                    "description": "Git 引用（分支名、提交 ID 或 tag），可选。默认使用当前会话分支。"
                }
            },
            "required": ["file_path"]
        }
    }
}
