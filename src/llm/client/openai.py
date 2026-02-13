"""
OpenAI 客户端

使用 OpenAICompatibleClient 基类
"""

from src.llm.client.openai_compatible import OpenAICompatibleClient


class OpenAIClient(OpenAICompatibleClient):
    """OpenAI API 客户端"""

    env_prefix = "OPENAI"
    default_base_url = "https://api.openai.com"
    default_model = "gpt-4o-mini"
