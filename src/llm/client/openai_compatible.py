"""
OpenAI 兼容客户端 - 用于代码审查、问题分类等基础 LLM 功能
支持：Ollama、vLLM、OpenAI 等 OpenAI 兼容服务

注意：工具调用（Function Calling）功能已迁移到 ToolCallService（基于 LangChain）
"""
import os
from collections.abc import Generator

from openai import OpenAI

from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class OpenAICompatibleClient:
    """OpenAI 兼容客户端 - 支持 Ollama、vLLM、OpenAI 等服务"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        """
        初始化 OpenAI 兼容客户端

        Args:
            api_key: API 密钥（Ollama/vLLM 不需要，OpenAI 需要）
            base_url: API 基础地址
            model: 默认模型名称
        """
        self.api_key = api_key or os.getenv("LLM_API_KEY", "not-needed")
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
        self.default_model = model or os.getenv("LLM_MODEL", "qwen3-coder:latest")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def ping(self) -> bool:
        """
        测试模型连接

        Returns:
            bool: 连接成功返回 True
        """
        try:
            result = self.completions(messages=[{"role": "user", "content": '请仅返回 "ok"。'}])
            return result and result == "ok"
        except Exception:
            logger.error("尝试连接 LLM 失败")
            return False

    def completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
    ) -> str:
        """
        发送补全请求到 LLM 服务

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）

        Returns:
            str: 模型响应内容
        """
        try:
            model = model or self.default_model
            logger.debug(f"发送请求到 LLM API. 模型: {model}, 消息数: {len(messages)}")

            completion = self.client.chat.completions.create(
                model=model,
                messages=messages,
            )

            if not completion or not completion.choices:
                logger.error("LLM API 返回空响应")
                return "AI 服务返回为空，请稍后重试"

            return completion.choices[0].message.content

        except Exception as e:
            logger.error(f"LLM API 错误: {str(e)}")
            # 检查是否是连接错误
            if "Connection" in str(e) or "connect" in str(e).lower():
                return "无法连接到 LLM 服务，请确保服务正在运行"
            else:
                return f"调用 LLM API 时出错: {str(e)}"

    def stream_completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
    ) -> Generator[str, None, None]:
        """
        流式补全请求到 LLM 服务

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）

        Yields:
            str: 响应内容片段
        """
        try:
            model = model or self.default_model
            logger.debug(f"发送流式请求到 LLM API. 模型: {model}")

            stream = self.client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True,
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, "content") and delta.content:
                        yield delta.content

        except Exception as e:
            logger.error(f"LLM 流式 API 错误: {str(e)}")
            error_msg = (
                "无法连接到 LLM 服务"
                if "Connection" in str(e) or "connect" in str(e).lower()
                else f"调用 LLM API 时出错: {str(e)}"
            )
            yield error_msg


# 全局客户端实例（单例模式）
_llm_client: OpenAICompatibleClient | None = None


def get_llm_client() -> OpenAICompatibleClient:
    """
    获取全局 LLM 客户端实例（单例）

    Returns:
        OpenAICompatibleClient: LLM 客户端实例
    """
    global _llm_client
    if _llm_client is None:
        _llm_client = OpenAICompatibleClient()
    return _llm_client
