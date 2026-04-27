"""
OpenAI 兼容客户端 - 用于代码审查、问题分类等基础 LLM 功能
支持：智谱 GLM 与 llama.cpp 暴露的 OpenAI 兼容服务

注意：工具调用（Function Calling）功能已迁移到 ToolCallService（基于 LangChain）
"""
import os
import re
import time
from collections.abc import Generator

from openai import OpenAI

from src.llm.types import NOT_GIVEN, NotGiven
from src.utils.log import logger


class OpenAICompatibleClient:
    """OpenAI 兼容客户端 - 支持智谱 GLM 与 llama.cpp 服务"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        """
        初始化 OpenAI 兼容客户端

        Args:
            api_key: API 密钥（智谱必填，llama.cpp 可填占位值）
            base_url: API 基础地址
            model: 默认模型名称
        """
        self.api_key = api_key or os.getenv("LLM_API_KEY", "not-needed")
        self.base_url = (
            base_url
            or os.getenv("LLM_API_BASE_URL")
            or os.getenv("LLM_BASE_URL")
            or "https://open.bigmodel.cn/api/paas/v4"
        )
        self.default_model = model or os.getenv("LLM_MODEL", "glm-4.7-flash")
        self.backend = os.getenv("LLM_BACKEND", "zhipu").strip().lower()
        self.enable_thinking = (
            os.getenv("LLM_ENABLE_THINKING", "false").strip().lower() in {"1", "true", "yes", "on"}
        )

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    @staticmethod
    def _is_glm47_model(model_name: str) -> bool:
        """判断是否为当前项目支持的 GLM-4.7 模型"""
        return "glm-4.7-flash" in (model_name or "").lower()

    @staticmethod
    def _is_qwen35_model(model_name: str) -> bool:
        """判断是否为当前项目支持的 Qwen3.5 模型"""
        normalized = (model_name or "").lower()
        return any(flag in normalized for flag in ("qwen3.5", "qwen-3.5", "qwen_3.5"))

    @staticmethod
    def _is_gemma4_model(model_name: str) -> bool:
        """判断是否为当前项目支持的 Gemma4 模型"""
        normalized = (model_name or "").lower()
        return "gemma" in normalized and any(flag in normalized for flag in ("gemma4", "gemma-4"))

    def _build_extra_body(self, model_name: str) -> dict | None:
        """为当前项目支持的三类模型构建禁思考参数"""
        extra_body = {}

        if self._is_glm47_model(model_name) and not self.enable_thinking:
            extra_body["thinking"] = {"type": "disabled"}

        if self.backend in {"llama_cpp", "llama.cpp", "llamacpp"} and (
            self._is_qwen35_model(model_name) or self._is_gemma4_model(model_name)
        ):
            extra_body["chat_template_kwargs"] = {
                "enable_thinking": self.enable_thinking
            }

        return extra_body or None

    @classmethod
    def build_extra_body_for_model(
        cls,
        model_name: str,
        backend: str,
        enable_thinking: bool,
    ) -> dict | None:
        """提供给其他调用链路复用的思考控制参数构建方法"""
        temp_client = cls(model=model_name)
        temp_client.backend = (backend or "").strip().lower()
        temp_client.enable_thinking = enable_thinking
        return temp_client._build_extra_body(model_name)

    def _build_completion_kwargs(
        self,
        messages: list[dict[str, str]],
        model: str,
        timeout: float | None = None,
        stream: bool = False,
    ) -> dict:
        """统一构建请求参数，避免不同调用点控制不一致"""
        kwargs = {
            "model": model,
            "messages": messages,
            "stream": stream,
        }
        if timeout is not None:
            kwargs["timeout"] = timeout

        extra_body = self._build_extra_body(model)
        if extra_body:
            kwargs["extra_body"] = extra_body

        return kwargs

    @staticmethod
    def _sanitize_response_content(content: str | None) -> str:
        """清理 llama.cpp / 模板残留的思考标签，避免污染审查结果"""
        if content is None:
            return ""

        cleaned = content
        cleaned = re.sub(r"^\s*<think>\s*</think>\s*", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"^\s*</think>\s*", "", cleaned)
        return cleaned.strip()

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
        max_retries: int = 2,
        request_timeout: float = 120.0,
    ) -> str:
        """
        发送补全请求到 LLM 服务（带重试和超时）

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            max_retries: 最大重试次数（默认 2 次）
            request_timeout: 请求超时时间（秒，默认 120 秒）

        Returns:
            str: 模型响应内容
        """
        model = model or self.default_model

        for attempt in range(max_retries + 1):
            try:
                logger.debug(
                    f"发送请求到 LLM API. 模型: {model}, 消息数: {len(messages)}, "
                    f"尝试: {attempt + 1}/{max_retries + 1}, 超时: {request_timeout}s"
                )

                completion = self.client.chat.completions.create(
                    **self._build_completion_kwargs(
                        messages=messages,
                        model=model,
                        timeout=request_timeout,
                    )
                )

                if not completion or not completion.choices:
                    logger.error("LLM API 返回空响应")
                    return "AI 服务返回为空，请稍后重试"

                content = completion.choices[0].message.content
                if content is None:
                    logger.error("LLM API 返回空内容")
                    return "AI 服务返回空内容，请稍后重试"

                return self._sanitize_response_content(content)

            except Exception as e:
                pass  # 占位符
                error_type = type(e).__name__
                error_msg = str(e)

                # 判断是否是可重试的错误
                is_retryable = any(
                    keyword in error_msg.lower()
                    for keyword in ["timeout", "connection", "network", "temporary", "rate limit"]
                )

                if attempt < max_retries and is_retryable:
                    wait_time = 2**attempt  # 指数退避: 1s, 2s, 4s
                    logger.warning(
                        f"LLM API 请求失败（{error_type}），{wait_time}秒后重试: {error_msg[:200]}"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    # 不可重试的错误或已达最大重试次数
                    logger.error(f"LLM API 错误（尝试 {attempt + 1} 次）: {error_type}: {error_msg[:200]}")

                    # 返回用户友好的错误信息
                    if "timeout" in error_msg.lower() or "ReadTimeout" in error_type:
                        return "LLM 服务响应超时，请稍后重试或检查模型状态"
                    elif "connection" in error_msg.lower():
                        return "无法连接到 LLM 服务，请确保服务正在运行"
                    elif "rate limit" in error_msg.lower():
                        return "LLM API 调用频率过高，请稍后重试"
                    else:
                        return f"调用 LLM API 时出错: {error_type}"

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
                **self._build_completion_kwargs(
                    messages=messages,
                    model=model,
                    stream=True,
                )
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, "content") and delta.content:
                        yield self._sanitize_response_content(delta.content)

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
