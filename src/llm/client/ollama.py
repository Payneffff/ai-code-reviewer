import os
from typing import Dict, List, Optional, Union

from openai import OpenAI

from src.llm.client.base import BaseClient
from src.llm.types import NotGiven, NOT_GIVEN
from src.utils.log import logger


class OllamaClient(BaseClient):
    """Ollama client for local LLM models."""

    def __init__(self, api_key: str = None):
        # Ollama doesn't require API Key, but OpenAI SDK needs it
        self.api_key = api_key or "ollama"
        self.base_url = os.getenv("OLLAMA_API_BASE_URL", "http://localhost:11434/v1")
        self.default_model = os.getenv("OLLAMA_API_MODEL", "llama3")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def completions(self,
                    messages: List[Dict[str, str]],
                    model: Union[Optional[str], NotGiven] = NOT_GIVEN,
                    ) -> str:
        """Send completion request to Ollama."""
        try:
            model = model or self.default_model
            logger.debug(f"Sending request to Ollama API. Model: {model}, Messages: {messages}")

            completion = self.client.chat.completions.create(
                model=model,
                messages=messages
            )

            if not completion or not completion.choices:
                logger.error("Empty response from Ollama API")
                return "AI服务返回为空,请稍后重试"

            return completion.choices[0].message.content

        except Exception as e:
            logger.error(f"Ollama API error: {str(e)}")
            # Check if it's a connection error
            if "Connection" in str(e) or "connect" in str(e).lower():
                return "无法连接到 Ollama 服务,请确保 Ollama 正在运行 (使用 'ollama serve' 启动)"
            else:
                return f"调用 Ollama API 时出错: {str(e)}"
