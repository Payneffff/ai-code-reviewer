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

# 提交历史获取工具
GET_COMMITS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_commits",
        "description": "获取项目的提交历史列表。支持按作者、时间范围、数量筛选。"
                      "当用户问及'最近提交'、'某作者的提交'、'某时间段的变更'时调用此工具。"
                      "例如：用户说'审查最近5次提交'、'看看 liupf 昨天的提交'，你应该调用此工具。",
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
