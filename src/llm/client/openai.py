import os
from collections.abc import Generator

from openai import OpenAI

from src.llm.client.base import BaseClient
from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class OpenAIClient(BaseClient):
    """OpenAI client for chat models."""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com")
        if not self.api_key:
            raise ValueError("API key is required. Please provide it or set it in the environment variables.")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        self.default_model = os.getenv("OPENAI_API_MODEL", "gpt-4o-mini")

    def completions(self,
                    messages: list[dict[str, str]],
                    model: str | None | NotGiven = NOT_GIVEN,
                    tools: list[dict] | None = None,
                    ) -> str:
        model = model or self.default_model
        request_params = {
            "model": model,
            "messages": messages,
        }
        if tools:
            request_params["tools"] = tools
        completion = self.client.chat.completions.create(**request_params)
        return completion.choices[0].message.content

    def stream_completions(self,
                          messages: list[dict[str, str]],
                          model: str | None | NotGiven = NOT_GIVEN,
                          tools: list[dict] | None = None,
                          ) -> Generator[str, None, None]:
        """Stream completion request to OpenAI.

        Yields:
            str: Chunks of the response content
        """
        try:
            model = model or self.default_model
            logger.debug(f"Sending streaming request to OpenAI API. Model: {model}")

            stream = self.client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"OpenAI streaming API error: {str(e)}")
            yield f"调用 OpenAI API 时出错: {str(e)}"
