from src.llm.client.ollama import OllamaClient

__all__ = ["OllamaClient"]


def get_llm_client() -> OllamaClient:
    """获取 LLM 客户端实例"""
    return OllamaClient()
