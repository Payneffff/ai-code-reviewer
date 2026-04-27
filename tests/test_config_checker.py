"""
测试配置检查器
"""

from src.utils import config_checker


class StubLogger:
    """用于捕获日志输出的简单桩对象"""

    def __init__(self):
        self.errors = []
        self.debugs = []

    def error(self, message):
        self.errors.append(message)

    def debug(self, message):
        self.debugs.append(message)


def test_llama_cpp_requires_openai_provider(monkeypatch):
    """llama.cpp 也必须走 openai 提供商语义"""
    logger = StubLogger()

    monkeypatch.setenv("LLM_PROVIDER", "legacy")
    monkeypatch.setenv("LLM_BACKEND", "llama_cpp")
    monkeypatch.setenv("LLM_MODEL", "Qwen3.5")
    monkeypatch.setenv("LLM_API_KEY", "not-needed")
    monkeypatch.setattr(config_checker, "logger", logger)

    config_checker.check_llm_provider()

    assert any(
        "LLM_PROVIDER 必须为 openai" in message
        or "不支持的 LLM 提供商" in message
        or "LLM_PROVIDER 值错误" in message
        for message in logger.errors
    )


def test_openai_with_llama_cpp_is_valid(monkeypatch):
    """openai + llama.cpp 配置应通过检查"""
    logger = StubLogger()

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_BACKEND", "llama_cpp")
    monkeypatch.setenv("LLM_MODEL", "Gemma4")
    monkeypatch.setenv("LLM_API_KEY", "not-needed")
    monkeypatch.setattr(config_checker, "logger", logger)

    config_checker.check_llm_provider()

    assert not logger.errors
    assert any("配置项已设置" in message for message in logger.debugs)
