from abc import abstractmethod
from collections.abc import Generator

from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class BaseClient:
    """ Base class for chat models client. """

    def ping(self) -> bool:
        """Ping the model to check connectivity."""
        try:
            result = self.completions(messages=[{"role": "user", "content": '请仅返回 "ok"。'}])
            return result and result == 'ok'
        except Exception:
            logger.error("尝试连接LLM失败， {e}")
            return False

    @abstractmethod
    def completions(self,
                    messages: list[dict[str, str]],
                    model: str | None | NotGiven = NOT_GIVEN,
                    tools: list[dict] | None = None,
                    ) -> str:
        """Chat with the model.

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            tools: 工具定义列表（Function Calling）
        """

    def stream_completions(self,
                          messages: list[dict[str, str]],
                          model: str | None | NotGiven = NOT_GIVEN,
                          tools: list[dict] | None = None,
                          ) -> Generator[str, None, None]:
        """Stream completions from the model.

        Default implementation falls back to non-streaming mode.
        Subclasses can override this for true streaming support.

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            tools: 工具定义列表（Function Calling）

        Yields:
            str: Chunks of the response content
        """
        # Default implementation: yield entire response at once
        response = self.completions(messages, model, tools)
        yield response
