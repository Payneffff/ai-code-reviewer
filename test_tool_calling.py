"""测试 Ollama 模型的 Function Calling 支持"""
import os
from openai import OpenAI

# 从环境变量读取配置
api_base = os.getenv("OLLAMA_API_BASE_URL", "http://localhost:11434/v1")
model = os.getenv("OLLAMA_API_MODEL", "qwen3-coder:latest")

print(f"测试配置:")
print(f"  API Base: {api_base}")
print(f"  模型: {model}")
print()

client = OpenAI(api_key="ollama", base_url=api_base)

# 定义工具
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_file_content",
            "description": "获取文件内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "文件路径"}
                },
                "required": ["file_path"]
            }
        }
    }
]

print("发送测试请求...")
response = client.chat.completions.create(
    model=model,
    messages=[
        {"role": "system", "content": "你是一个代码审查助手。当用户请求查看文件时，必须调用 get_file_content 工具。"},
        {"role": "user", "content": "请帮我查看 main.py 文件的内容"}
    ],
    tools=tools
)

print("\n响应结果:")
print(f"  内容: {response.choices[0].message.content}")
print(f"  工具调用: {response.choices[0].message.tool_calls}")

if response.choices[0].message.tool_calls:
    print(f"\n✅ 模型 {model} 支持 Function Calling!")
    for call in response.choices[0].message.tool_calls:
        print(f"  - 调用工具: {call.function.name}")
        print(f"  - 参数: {call.function.arguments}")
else:
    print(f"\n❌ 模型 {model} 不支持或未触发 Function Calling")
    print("  建议：")
    print("  1. 尝试使用支持 Function Calling 的模型（如 llama3.1, llama3.2, qwen2.5-coder）")
    print("  2. 或者在提示词中使用更明确的指令格式")
