"""LLM 思考控制测试"""

from src.llm.client.openai_compatible import OpenAICompatibleClient


def test_glm47_disable_thinking_uses_official_thinking_flag(monkeypatch):
    """GLM-4.7-flash 禁思考时应走官方 thinking.disabled 参数"""
    monkeypatch.setenv("LLM_BACKEND", "zhipu")
    monkeypatch.setenv("LLM_ENABLE_THINKING", "false")

    client = OpenAICompatibleClient(model="glm-4.7-flash")
    extra_body = client._build_extra_body("glm-4.7-flash")

    assert extra_body == {"thinking": {"type": "disabled"}}


def test_llama_cpp_qwen35_disable_thinking_uses_chat_template_kwargs(monkeypatch):
    """llama.cpp 上的 Qwen3.5 应通过 chat_template_kwargs 控制思考"""
    monkeypatch.setenv("LLM_BACKEND", "llama_cpp")
    monkeypatch.setenv("LLM_ENABLE_THINKING", "false")

    client = OpenAICompatibleClient(model="Qwen3.5-Coder-30B-A3B-Instruct")
    extra_body = client._build_extra_body("Qwen3.5-Coder-30B-A3B-Instruct")

    assert extra_body == {"chat_template_kwargs": {"enable_thinking": False}}


def test_llama_cpp_gemma4_disable_thinking_uses_chat_template_kwargs(monkeypatch):
    """llama.cpp 上的 Gemma4 应通过 chat_template_kwargs 控制思考"""
    monkeypatch.setenv("LLM_BACKEND", "llama_cpp")
    monkeypatch.setenv("LLM_ENABLE_THINKING", "false")

    client = OpenAICompatibleClient(model="gemma-4-27b-it")
    extra_body = client._build_extra_body("gemma-4-27b-it")

    assert extra_body == {"chat_template_kwargs": {"enable_thinking": False}}


def test_supported_models_do_not_rewrite_messages(monkeypatch):
    """当前项目支持的三类模型都不通过改写消息禁思考"""
    monkeypatch.setenv("LLM_BACKEND", "llama_cpp")
    monkeypatch.setenv("LLM_ENABLE_THINKING", "false")

    client = OpenAICompatibleClient(model="gemma-4-27b-it")
    messages = [{"role": "user", "content": "请审查这段代码"}]
    kwargs = client._build_completion_kwargs(messages=messages, model="gemma-4-27b-it")

    assert kwargs["messages"] == messages


def test_sanitize_response_content_removes_empty_think_tags():
    """空 think 标签不应泄漏到最终审查结果"""
    cleaned = OpenAICompatibleClient._sanitize_response_content("<think></think>\n\n发现一个空指针风险")

    assert cleaned == "发现一个空指针风险"


def test_default_glm_settings_and_api_base_url_alias(monkeypatch):
    """默认配置应指向 glm-4.7-flash，并兼容读取 LLM_API_BASE_URL"""
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.setenv("LLM_API_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_BACKEND", raising=False)

    client = OpenAICompatibleClient()

    assert client.default_model == "glm-4.7-flash"
    assert client.base_url == "https://open.bigmodel.cn/api/paas/v4"
    assert client.backend == "zhipu"
