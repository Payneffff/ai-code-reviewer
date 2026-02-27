import os
from collections.abc import Generator

from openai import OpenAI

from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class OllamaClient:
    """Ollama client for local LLM models."""

    def __init__(self, api_key: str = None):
        # Ollama doesn't require API Key, but OpenAI SDK needs it
        self.api_key = api_key or "ollama"
        self.base_url = os.getenv("OLLAMA_API_BASE_URL", "http://localhost:11434/v1")
        self.default_model = os.getenv("OLLAMA_API_MODEL", "llama3")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

        # 存储最后一次的工具调用信息
        self.last_tool_calls = None

    def ping(self) -> bool:
        """Ping the model to check connectivity."""
        try:
            result = self.completions(messages=[{"role": "user", "content": '请仅返回 "ok"。'}])
            return result and result == "ok"
        except Exception:
            logger.error("尝试连接LLM失败")
            return False

    def completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
        tools: list[dict] | None = None,
    ) -> str:
        """Send completion request to Ollama.

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            tools: 工具定义列表（Function Calling）
        """
        try:
            model = model or self.default_model
            logger.debug(f"Sending request to Ollama API. Model: {model}, Messages: {messages}")

            # 构建请求参数
            request_params = {"model": model, "messages": messages}

            # 如果提供了工具定义，添加到请求中
            if tools:
                request_params["tools"] = tools
                logger.debug(f"Providing {len(tools)} tools to LLM")

            completion = self.client.chat.completions.create(**request_params)

            if not completion or not completion.choices:
                logger.error("Empty response from Ollama API")
                return "AI服务返回为空,请稍后重试"

            message = completion.choices[0].message

            # 检查是否有工具调用
            if hasattr(message, "tool_calls") and message.tool_calls:
                self.last_tool_calls = self._extract_tool_calls(message.tool_calls)
                logger.info(f"LLM 请求调用 {len(self.last_tool_calls)} 个工具")
                # 返回空字符串，由调用者处理工具调用
                return ""

            self.last_tool_calls = None
            return message.content

        except Exception as e:
            logger.error(f"Ollama API error: {str(e)}")
            # Check if it's a connection error
            if "Connection" in str(e) or "connect" in str(e).lower():
                return "无法连接到 Ollama 服务,请确保 Ollama 正在运行 (使用 'ollama serve' 启动)"
            else:
                return f"调用 Ollama API 时出错: {str(e)}"

    def stream_completions(
        self,
        messages: list[dict[str, str]],
        model: str | None | NotGiven = NOT_GIVEN,
        tools: list[dict] | None = None,
    ) -> Generator[str, None, None]:
        """Stream completion request to Ollama.

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            tools: 工具定义列表（Function Calling）

        Yields:
            str: Chunks of the response content
        """
        try:
            model = model or self.default_model
            logger.info(f"Sending streaming request to Ollama API. Model: {model}, Tools: {len(tools) if tools else 0}")

            # 构建请求参数
            request_params = {"model": model, "messages": messages, "stream": True}

            # 如果提供了工具定义，添加到请求中
            if tools:
                request_params["tools"] = tools
                logger.info(f"Providing {len(tools)} tools to LLM: {[t['function']['name'] for t in tools]}")

            stream = self.client.chat.completions.create(**request_params)

            # 收集完整的消息（用于检测工具调用）
            collected_tool_calls = []
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta:
                    delta = chunk.choices[0].delta

                    # 检查是否有工具调用（Ollama 可能在 delta 中返回 tool_calls）
                    if hasattr(delta, "tool_calls") and delta.tool_calls:
                        for tc in delta.tool_calls:
                            if tc not in collected_tool_calls:
                                collected_tool_calls.append(tc)
                        logger.info(f"收集到工具调用片段: {len(collected_tool_calls)} 个")

                    # 流式输出内容
                    if hasattr(delta, "content") and delta.content:
                        yield delta.content

            # 处理收集到的工具调用
            if collected_tool_calls:
                self.last_tool_calls = self._extract_tool_calls(collected_tool_calls)
                logger.info(f"LLM 请求调用 {len(self.last_tool_calls)} 个工具 (streaming)")
                return  # 工具调用时停止流式输出

            self.last_tool_calls = None

        except Exception as e:
            logger.error(f"Ollama streaming API error: {str(e)}")
            error_msg = (
                "无法连接到 Ollama 服务"
                if "Connection" in str(e) or "connect" in str(e).lower()
                else f"调用 Ollama API 时出错: {str(e)}"
            )
            yield error_msg

    def _extract_tool_calls(self, tool_calls) -> list[dict]:
        """从 OpenAI SDK 或 Ollama 的 tool_calls 格式提取为标准格式"""
        extracted = []
        import json

        for call in tool_calls:
            # 处理 OpenAI SDK 格式 (有 function 属性)
            if hasattr(call, "function"):
                function = call.function
                try:
                    args = function.arguments
                    arguments = json.loads(args) if isinstance(args, str) else args
                except (json.JSONDecodeError, TypeError):
                    arguments = {}

                extracted.append(
                    {
                        "id": getattr(call, "id", f"call_{len(extracted)}"),
                        "type": getattr(call, "type", "function"),
                        "function": {"name": function.name, "arguments": arguments},
                    }
                )
            # 处理 Ollama 原生格式 (字典格式)
            elif isinstance(call, dict):
                function = call.get("function", {})
                arguments = function.get("arguments", {})
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except json.JSONDecodeError:
                        arguments = {}

                extracted.append(
                    {
                        "id": call.get("id", f"call_{len(extracted)}"),
                        "type": call.get("type", "function"),
                        "function": {"name": function.get("name"), "arguments": arguments},
                    }
                )

        return extracted
