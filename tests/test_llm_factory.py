#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 LLM 工厂和客户端
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from src.llm.factory import LLMFactory
from src.llm.client.base import BaseClient
from src.llm.client.openai import OpenAIClient
from src.llm.client.deepseek import DeepSeekClient
from src.llm.client.qwen import QwenClient
from src.llm.client.ollama import OllamaClient


class TestLLMFactory:
    """测试 LLM 工厂"""

    @patch.dict(os.environ, {'LLM_PROVIDER': 'openai'})
    @patch('src.llm.client.openai.OpenAI')
    def test_create_openai_client(self, mock_openai):
        """测试创建 OpenAI 客户端"""
        client = LLMFactory.create_client()

        assert isinstance(client, OpenAIClient)
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {'LLM_PROVIDER': 'deepseek'})
    def test_create_deepseek_client(self):
        """测试创建 DeepSeek 客户端"""
        client = LLMFactory.create_client()

        assert isinstance(client, DeepSeekClient)
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {'LLM_PROVIDER': 'qwen'})
    def test_create_qwen_client(self):
        """测试创建 Qwen 客户端"""
        client = LLMFactory.create_client()

        assert isinstance(client, QwenClient)
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {'LLM_PROVIDER': 'ollama'})
    def test_create_ollama_client(self):
        """测试创建 Ollama 客户端"""
        client = LLMFactory.create_client()

        assert isinstance(client, OllamaClient)
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {}, clear=True)
    def test_create_client_with_no_provider(self):
        """测试没有指定提供商"""
        # 应该使用默认提供商
        client = LLMFactory.create_client()
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {'LLM_PROVIDER': 'invalid'})
    def test_create_client_with_invalid_provider(self):
        """测试无效的提供商"""
        with pytest.raises(ValueError):
            LLMFactory.create_client()

    def test_client_singleton(self):
        """测试客户端单例（如果有实现）"""
        if hasattr(LLMFactory, '_client_instance'):
            LLMFactory._client_instance = None

            client1 = LLMFactory.create_client()
            client2 = LLMFactory.create_client()

            # 检查是否是单例
            if LLMFactory._client_instance is not None:
                assert client1 is client2


class TestBaseClient:
    """测试 LLM 客户端基类"""

    def test_base_client_is_abstract(self):
        """测试基类是抽象的"""
        with pytest.raises(TypeError):
            BaseClient()

    def test_base_client_defines_chat_method(self):
        """测试基类定义 chat 方法"""
        abstract_methods = BaseClient.__abstractmethods__
        assert 'chat' in abstract_methods or \
              hasattr(BaseClient, 'chat')


class TestOpenAIClient:
    """测试 OpenAI 客户端"""

    @patch.dict(os.environ, {
        'OPENAI_API_KEY': 'test_key',
        'OPENAI_MODEL': 'gpt-4'
    })
    @patch('src.llm.client.openai.OpenAI')
    def test_openai_client_init(self, mock_openai):
        """测试 OpenAI 客户端初始化"""
        client = OpenAIClient()

        assert client.model_name == 'gpt-4'
        assert client.api_key == 'test_key'

    @patch('src.llm.client.openai.OpenAI')
    def test_openai_client_chat(self, mock_openai):
        """测试 OpenAI chat 方法"""
        # Mock 响应
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]
        mock_openai.return_value.chat.completions.create.return_value = mock_response

        client = OpenAIClient(api_key="test_key", model_name="gpt-4")
        response = client.chat([{"role": "user", "content": "Hello"}])

        assert response == "Test response"

    @patch('src.llm.client.openai.OpenAI')
    def test_openai_client_chat_stream(self, mock_openai):
        """测试 OpenAI 流式 chat"""
        # Mock 流式响应
        mock_chunk1 = MagicMock()
        mock_chunk1.delta.content = "Hello "
        mock_chunk2 = MagicMock()
        mock_chunk2.delta.content = "World"

        mock_openai.return_value.chat.completions.create.return_value = [
            mock_chunk1,
            mock_chunk2
        ]

        client = OpenAIClient(api_key="test_key", model_name="gpt-4")

        chunks = list(client.chat_stream([{"role": "user", "content": "Hello"}]))
        assert len(chunks) == 2
        assert chunks[0] == "Hello "
        assert chunks[1] == "World"


class TestOllamaClient:
    """测试 Ollama 客户端"""

    @patch.dict(os.environ, {
        'OLLAMA_HOST': 'http://localhost:11434',
        'OLLAMA_MODEL': 'qwen2.5:14b'
    })
    @patch('requests.post')
    def test_ollama_client_init(self, mock_post):
        """测试 Ollama 客户端初始化"""
        client = OllamaClient()

        assert client.model_name == 'qwen2.5:14b'
        assert 'localhost:11434' in client.base_url

    @patch('requests.post')
    def test_ollama_client_chat(self, mock_post):
        """测试 Ollama chat 方法"""
        # Mock 响应
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Test response"
        }
        mock_post.return_value = mock_response

        client = OllamaClient()
        response = client.chat([{"role": "user", "content": "Hello"}])

        assert response == "Test response"

    @patch('requests.post')
    def test_ollama_client_chat_stream(self, mock_post):
        """测试 Ollama 流式 chat"""
        # Mock 流式响应
        mock_response = MagicMock()
        mock_response.iter_lines.return_value = [
            b'{"response": "Hello "}',
            b'{"response": "World"}'
        ]
        mock_post.return_value = mock_response

        client = OllamaClient()

        chunks = list(client.chat_stream([{"role": "user", "content": "Hello"}]))
        assert len(chunks) >= 2


class TestDeepSeekClient:
    """测试 DeepSeek 客户端"""

    @patch.dict(os.environ, {
        'DEEPSEEK_API_KEY': 'test_key',
        'DEEPSEEK_MODEL': 'deepseek-chat'
    })
    @patch('src.llm.client.openai.OpenAI')
    def test_deepseek_client_init(self, mock_openai):
        """测试 DeepSeek 客户端初始化"""
        client = DeepSeekClient()

        assert client.model_name == 'deepseek-chat'
        assert 'api.deepseek.com' in client.base_url


class TestQwenClient:
    """测试 Qwen 客户端"""

    @patch.dict(os.environ, {
        'DASHSCOPE_API_KEY': 'test_key',
        'QWEN_MODEL': 'qwen-turbo'
    })
    @patch('requests.post')
    def test_qwen_client_init(self, mock_post):
        """测试 Qwen 客户端初始化"""
        client = QwenClient()

        assert client.model_name == 'qwen-turbo'

    @patch('requests.post')
    def test_qwen_client_chat(self, mock_post):
        """测试 Qwen chat 方法"""
        # Mock 响应
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "output": {
                "text": "Test response"
            }
        }
        mock_post.return_value = mock_response

        client = QwenClient()
        response = client.chat([{"role": "user", "content": "Hello"}])

        assert response == "Test response"


class TestClientErrorHandling:
    """测试客户端错误处理"""

    @patch('src.llm.client.openai.OpenAI')
    def test_openai_api_error_handling(self, mock_openai):
        """测试 OpenAI API 错误处理"""
        import openai
        mock_openai.return_value.chat.completions.create.side_effect = \
            openai.APIError("API Error")

        client = OpenAIClient(api_key="test_key", model_name="gpt-4")

        with pytest.raises(Exception):
            client.chat([{"role": "user", "content": "Hello"}])

    @patch('requests.post')
    def test_ollama_connection_error(self, mock_post):
        """测试 Ollama 连接错误"""
        import requests
        mock_post.side_effect = requests.ConnectionError("Connection failed")

        client = OllamaClient()

        with pytest.raises(Exception):
            client.chat([{"role": "user", "content": "Hello"}])

    @patch('requests.post')
    def test_qwen_timeout_error(self, mock_post):
        """测试 Qwen 超时错误"""
        import requests
        mock_post.side_effect = requests.Timeout("Request timeout")

        client = QwenClient()

        with pytest.raises(Exception):
            client.chat([{"role": "user", "content": "Hello"}])
