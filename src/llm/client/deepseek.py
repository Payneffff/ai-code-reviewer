"""
DeepSeek 客户端

DeepSeek API 完全兼容 OpenAI API，因此使用 OpenAICompatibleClient 基类
"""

from src.llm.client.openai_compatible import OpenAICompatibleClient


class DeepSeekClient(OpenAICompatibleClient):
    """DeepSeek API 客户端"""

    env_prefix = "DEEPSEEK"
    default_base_url = "https://api.deepseek.com"
    default_model = "deepseek-chat"
