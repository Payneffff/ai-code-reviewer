import os
from collections.abc import Generator

from openai import OpenAI

from src.llm.client.base import BaseClient
from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class DeepSeekClient(BaseClient):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_API_BASE_URL", "https://api.deepseek.com")
        if not self.api_key:
            raise ValueError("API key is required. Please provide it or set it in the environment variables.")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url) # DeepSeek supports OpenAI API SDK
        self.default_model = os.getenv("DEEPSEEK_API_MODEL", "deepseek-chat")

    def completions(self,
                    messages: list[dict[str, str]],
                    model: str | None | NotGiven = NOT_GIVEN,
                    tools: list[dict] | None = None,
                    ) -> str:
        try:
            model = model or self.default_model
            logger.debug(f"Sending request to DeepSeek API. Model: {model}, Messages: {messages}")

            request_params = {
                "model": model,
                "messages": messages
            }
            if tools:
                request_params["tools"] = tools

            completion = self.client.chat.completions.create(**request_params)

            if not completion or not completion.choices:
                logger.error("Empty response from DeepSeek API")
                return "AI服务返回为空，请稍后重试"

            return completion.choices[0].message.content

        except Exception as e:
            logger.error(f"DeepSeek API error: {str(e)}")
            # 检查是否是认证错误
            if "401" in str(e):
                return "DeepSeek API认证失败，请检查API密钥是否正确"
            elif "404" in str(e):
                return "DeepSeek API接口未找到，请检查API地址是否正确"
            else:
                return f"调用DeepSeek API时出错: {str(e)}"

    def stream_completions(self,
                          messages: list[dict[str, str]],
                          model: str | None | NotGiven = NOT_GIVEN,
                          tools: list[dict] | None = None,
                          ) -> Generator[str, None, None]:
        """Stream completion request to DeepSeek.

        Yields:
            str: Chunks of the response content
        """
        try:
            model = model or self.default_model
            logger.debug(f"Sending streaming request to DeepSeek API. Model: {model}")

            stream = self.client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"DeepSeek streaming API error: {str(e)}")
            if "401" in str(e):
                yield "DeepSeek API认证失败，请检查API密钥是否正确"
            elif "404" in str(e):
                yield "DeepSeek API接口未找到，请检查API地址是否正确"
            else:
                yield f"调用 DeepSeek API 时出错: {str(e)}"
