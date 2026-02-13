"""
OpenAI 兼容客户端基类

支持所有兼容 OpenAI API 的 LLM 提供商，如：
- OpenAI
- DeepSeek
- 通义千问
- 其他兼容 OpenAI API 的服务
"""

import os
from collections.abc import Generator

from openai import OpenAI

from src.llm.client.base import BaseClient
from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class OpenAICompatibleClient(BaseClient):
    """
    OpenAI 兼容客户端基类

    子类只需要配置环境变量前缀和默认值即可使用
    """

    # 子类需要覆盖这些配置
    env_prefix: str = ""  # 如 "OPENAI", "DEEPSEEK"
    default_base_url: str = ""
    default_model: str = ""

    def __init__(self, api_key: str = None):
        """初始化 OpenAI 兼容客户端"""
        if not self.env_prefix:
            raise ValueError(f"{self.__class__.__name__} 必须定义 env_prefix")

        self.api_key = api_key or os.getenv(f"{self.env_prefix}_API_KEY")
        self.base_url = os.getenv(f"{self.env_prefix}_API_BASE_URL", self.default_base_url)

        if not self.api_key:
            raise ValueError(
                f"API key is required. Please provide it or set {self.env_prefix}_API_KEY environment variable."
            )

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        self.default_model = os.getenv(f"{self.env_prefix}_API_MODEL", self.default_model)

        logger.info(f"✅ {self.__class__.__name__} 初始化成功 (base_url={self.base_url}, model={self.default_model})")

    def completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
        tools: list[dict] | None = None,
    ) -> str:
        """发送补全请求到 OpenAI 兼容 API"""
        try:
            model = model or self.default_model
            logger.debug(f"Sending request to {self.env_prefix} API. Model: {model}, Messages: {messages}")

            request_params = {"model": model, "messages": messages}
            if tools:
                request_params["tools"] = tools

            completion = self.client.chat.completions.create(**request_params)

            if not completion or not completion.choices:
                logger.error(f"Empty response from {self.env_prefix} API")
                return f"AI服务返回为空，请稍后重试"

            return completion.choices[0].message.content

        except Exception as e:
            logger.error(f"{self.env_prefix} API error: {str(e)}")
            return self._handle_error(e)

    def stream_completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
        tools: list[dict] | None = None,
    ) -> Generator[str, None, None]:
        """流式补全请求到 OpenAI 兼容 API"""
        try:
            model = model or self.default_model
            logger.debug(f"Sending streaming request to {self.env_prefix} API. Model: {model}")

            stream = self.client.chat.completions.create(
                model=model, messages=messages, stream=True, **({"tools": tools} if tools else {})
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"{self.env_prefix} streaming API error: {str(e)}")
            yield self._handle_error(e)

    def _handle_error(self, error: Exception) -> str:
        """
        处理 API 错误，子类可以覆盖此方法来自定义错误消息

        Args:
            error: 异常对象

        Returns:
            用户友好的错误消息
        """
        error_str = str(error)
        provider_name = self.env_prefix.lower()

        if "401" in error_str:
            return f"{provider_name} API认证失败，请检查API密钥是否正确"
        elif "404" in error_str:
            return f"{provider_name} API接口未找到，请检查API地址是否正确"
        elif "429" in error_str:
            return f"{provider_name} API请求过于频繁，请稍后重试"
        else:
            return f"调用 {provider_name} API 时出错: {error_str}"
