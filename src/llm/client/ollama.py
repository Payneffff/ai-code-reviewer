"""
Ollama 客户端 - 用于代码审查、问题分类等基础 LLM 功能
Ollama Client - Basic LLM client for code review and classification

注意：工具调用（Function Calling）功能已迁移到 ToolCallService（基于 LangChain）
"""
import os
from collections.abc import Generator

from openai import OpenAI

from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class OllamaClient:
    """Ollama 客户端 - 提供基础的文本生成功能"""

    def __init__(self, api_key: str = None):
        """
        初始化 Ollama 客户端

        Args:
            api_key: API 密钥（Ollama 不需要，但 OpenAI SDK 需要）
        """
        # Ollama doesn't require API Key, but OpenAI SDK needs it
        self.api_key = api_key or "ollama"
        self.base_url = os.getenv("OLLAMA_API_BASE_URL", "http://localhost:11434/v1")
        self.default_model = os.getenv("OLLAMA_API_MODEL", "llama3")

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
        think: bool = False,
    ) -> str:
        """
        发送补全请求到 Ollama

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            think: 是否启用思考模式（默认关闭）

        Returns:
            str: 模型响应内容
        """
        try:
            model = model or self.default_model
            logger.debug(f"发送请求到 Ollama API. 模型: {model}, 消息数: {len(messages)}")

            completion = self.client.chat.completions.create(
                model=model,
                messages=messages,
                extra_body={"think": think},
            )

            if not completion or not completion.choices:
                logger.error("Ollama API 返回空响应")
                return "AI 服务返回为空，请稍后重试"

            return completion.choices[0].message.content

        except Exception as e:
            logger.error(f"Ollama API 错误: {str(e)}")
            # 检查是否是连接错误
            if "Connection" in str(e) or "connect" in str(e).lower():
                return "无法连接到 Ollama 服务，请确保 Ollama 正在运行（使用 'ollama serve' 启动）"
            else:
                return f"调用 Ollama API 时出错: {str(e)}"

    def stream_completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
        think: bool = False,
    ) -> Generator[str, None, None]:
        """
        流式补全请求到 Ollama

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            think: 是否启用思考模式（默认关闭）

        Yields:
            str: 响应内容片段
        """
        try:
            model = model or self.default_model
            logger.info(f"发送流式请求到 Ollama API. 模型: {model}")

            stream = self.client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True,
                extra_body={"think": think},
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, "content") and delta.content:
                        yield delta.content

        except Exception as e:
            logger.error(f"Ollama 流式 API 错误: {str(e)}")
            error_msg = (
                "无法连接到 Ollama 服务"
                if "Connection" in str(e) or "connect" in str(e).lower()
                else f"调用 Ollama API 时出错: {str(e)}"
            )
            yield error_msg
