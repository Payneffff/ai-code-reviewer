from abc import abstractmethod
from typing import List, Dict, Optional, Union, Generator

from src.llm.types import NotGiven, NOT_GIVEN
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
                    messages: List[Dict[str, str]],
                    model: Union[Optional[str], NotGiven] = NOT_GIVEN,
                    ) -> str:
        """Chat with the model.
        """

    def stream_completions(self,
                          messages: List[Dict[str, str]],
                          model: Union[Optional[str], NotGiven] = NOT_GIVEN,
                          ) -> Generator[str, None, None]:
        """Stream completions from the model.

        Default implementation falls back to non-streaming mode.
        Subclasses can override this for true streaming support.

        Yields:
            str: Chunks of the response content
        """
        # Default implementation: yield entire response at once
        response = self.completions(messages, model)
        yield response
