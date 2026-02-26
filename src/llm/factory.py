import os

from src.llm.client.base import BaseClient
from src.llm.client.ollama import OllamaClient


class Factory:
    @staticmethod
    def get_client(provider: str = None) -> BaseClient:
        provider = provider or os.getenv("LLM_PROVIDER", "ollama")
        if provider == "ollama":
            return OllamaClient()
        else:
            raise Exception(f"Unknown chat model provider: {provider}")

    @staticmethod
    def getClient(provider: str = None) -> BaseClient:
        return Factory.get_client(provider)
