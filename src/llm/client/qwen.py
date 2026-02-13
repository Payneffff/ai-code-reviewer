"""
Qwen 客户端

Qwen API 完全兼容 OpenAI API，因此使用 OpenAICompatibleClient 基类
特殊处理：extra_body 参数和 dashscope.api_key 设置
"""

import os

import dashscope

from src.llm.client.openai_compatible import OpenAICompatibleClient
from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class QwenClient(OpenAICompatibleClient):
    """Qwen API 客户端"""

    env_prefix = "QWEN"
    default_base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    default_model = "qwen-turbo"

    def __init__(self, api_key: str = None):
        """初始化 Qwen 客户端"""
        super().__init__(api_key)
        # Qwen 特殊配置
        self.extra_body = {"enable_thinking": False}
        dashscope.api_key = self.api_key

    def completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
        tools: list[dict] | None = None,
    ) -> str:
        """发送补全请求到 Qwen API（带 extra_body 参数）"""
        try:
            model = model or self.default_model
            logger.debug(f"Sending request to Qwen API. Model: {model}, Messages: {messages}")

            request_params = {
                "model": model,
                "messages": messages,
                "extra_body": self.extra_body,
            }
            if tools:
                request_params["tools"] = tools

            completion = self.client.chat.completions.create(**request_params)

            if not completion or not completion.choices:
                logger.error(f"Empty response from Qwen API")
                return f"AI服务返回为空，请稍后重试"

            return completion.choices[0].message.content

        except Exception as e:
            logger.error(f"Qwen API error: {str(e)}")
            return self._handle_error(e)
