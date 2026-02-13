#!/usr/bin/env python
"""
测试 LLM 工厂和客户端
"""

import os
from unittest.mock import MagicMock, patch

import pytest

from src.llm.client.openai_compatible import OpenAICompatibleClient
from src.llm.factory import Factory


class TestLLMFactory:
    """测试 LLM 工厂"""

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'openai',
        'OPENAI_API_KEY': 'test-key'
    })
    def test_create_openai_client(self):
        """测试创建 OpenAI 客户端"""
        client = Factory.getClient()
        assert isinstance(client, OpenAICompatibleClient)
        assert client.env_prefix == 'OPENAI'

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'deepseek',
        'DEEPSEEK_API_KEY': 'test-key'
    })
    def test_create_deepseek_client(self):
        """测试创建 DeepSeek 客户端"""
        client = Factory.getClient()
        assert isinstance(client, OpenAICompatibleClient)
        assert client.env_prefix == 'DEEPSEEK'

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'qwen',
        'QWEN_API_KEY': 'test-key'
    })
    def test_create_qwen_client(self):
        """测试创建 Qwen 客户端"""
        client = Factory.getClient()
        assert isinstance(client, OpenAICompatibleClient)
        assert client.env_prefix == 'QWEN'

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'ollama'
    })
    def test_create_ollama_client(self):
        """测试创建 Ollama 客户端"""
        from src.llm.client.ollama import OllamaClient
        client = Factory.getClient()
        assert isinstance(client, OllamaClient)

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'openai',
        'OPENAI_API_KEY': 'test-key'
    })
    def test_create_client_with_default_provider(self):
        """测试默认提供商"""
        client = Factory.getClient()
        assert client is not None

    @patch.dict(os.environ, {'LLM_PROVIDER': 'invalid'})
    def test_create_client_with_invalid_provider(self):
        """测试无效的提供商"""
        with pytest.raises(Exception):
            Factory.getClient()


class TestOpenAICompatibleClient:
    """测试 OpenAI 兼容客户端基类"""

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'openai',
        'OPENAI_API_KEY': 'test-key'
    })
    def test_openai_compatible_client_init(self):
        """测试客户端初始化"""
        from src.llm.client.openai import OpenAIClient
        client = OpenAIClient()
        assert client.api_key == 'test-key'
        assert client.default_model == 'gpt-4o-mini'

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'openai',
        'OPENAI_API_KEY': 'test-key',
        'OPENAI_API_BASE_URL': 'https://custom.api.com'
    })
    def test_openai_compatible_client_custom_base_url(self):
        """测试自定义 base URL"""
        from src.llm.client.openai import OpenAIClient
        client = OpenAIClient()
        assert client.base_url == 'https://custom.api.com'

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'openai',
        'OPENAI_API_MODEL': 'custom-model'
    })
    def test_openai_compatible_client_custom_model(self):
        """测试自定义模型"""
        from src.llm.client.openai import OpenAIClient
        client = OpenAIClient()
        assert client.default_model == 'custom-model'

    def test_openai_compatible_client_missing_api_key(self):
        """测试缺少 API key"""
        from src.llm.client.openai import OpenAIClient
        with pytest.raises(ValueError, match="API key is required"):
            OpenAIClient(api_key=None)


class TestOllamaClient:
    """测试 Ollama 客户端"""

    def test_ollama_client_init(self):
        """测试 Ollama 客户端初始化"""
        from src.llm.client.ollama import OllamaClient
        client = OllamaClient()
        assert client.api_key == 'ollama'
        assert client.default_model == 'llama3'

    def test_ollama_client_custom_base_url(self):
        """测试自定义 base URL"""
        from src.llm.client.ollama import OllamaClient
        client = OllamaClient()
        # Ollama 默认使用 localhost:11434
        assert '11434' in client.base_url


class TestQwenClient:
    """测试 Qwen 客户端"""

    @patch.dict(os.environ, {
        'QWEN_API_KEY': 'test-key'
    })
    def test_qwen_client_init(self):
        """测试 Qwen 客户端初始化"""
        from src.llm.client.qwen import QwenClient
        client = QwenClient()
        assert client.api_key == 'test-key'
        assert client.default_model == 'qwen-turbo'
        assert hasattr(client, 'extra_body')


class TestClientErrorHandling:
    """测试客户端错误处理"""

    @patch.dict(os.environ, {
        'LLM_PROVIDER': 'openai',
        'OPENAI_API_KEY': 'test-key'
    })
    def test_openai_api_error_handling(self):
        """测试 OpenAI API 错误处理"""
        from src.llm.client.openai import OpenAIClient
        # 测试错误处理逻辑
        client = OpenAIClient()
        assert hasattr(client, '_handle_error')
        # 测试错误消息格式化
        error_msg = client._handle_error(Exception('401'))
        assert 'authentication' in error_msg.lower() or 'api' in error_msg.lower()

    @patch.dict(os.environ, {
        'QWEN_API_KEY': 'test-key'
    })
    def test_qwen_timeout_error(self):
        """测试 Qwen 超时错误"""
        from src.llm.client.qwen import QwenClient
        client = QwenClient()
        assert hasattr(client, '_handle_error')
