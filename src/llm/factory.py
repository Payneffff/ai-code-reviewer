import os

from src.llm.client.base import BaseClient
from src.llm.client.deepseek import DeepSeekClient
from src.llm.client.ollama import OllamaClient
from src.llm.client.openai import OpenAIClient
from src.llm.client.qwen import QwenClient


class Factory:
    @staticmethod
    def get_client(provider: str = None) -> BaseClient:
        provider = provider or os.getenv("LLM_PROVIDER", "openai")
        chat_model_providers = {
            "openai": lambda: OpenAIClient(),
            "deepseek": lambda: DeepSeekClient(),
            "qwen": lambda: QwenClient(),
            "ollama": lambda: OllamaClient(),
        }

        provider_func = chat_model_providers.get(provider)
        if provider_func:
            return provider_func()
        else:
            raise Exception(f"Unknown chat model provider: {provider}")

    @staticmethod
    def getClient(provider: str = None) -> BaseClient:
        return Factory.get_client(provider)
