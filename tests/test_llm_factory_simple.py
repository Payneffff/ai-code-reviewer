#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 LLM 工厂（基于实际代码）
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from src.llm.factory import Factory
from src.llm.client.base import BaseClient
from src.llm.client.openai import OpenAIClient
from src.llm.client.ollama import OllamaClient


class TestLLMFactory:
    """测试 LLM 工厂"""

    @patch.dict(os.environ, {'LLM_PROVIDER': 'ollama'})
    def test_create_ollama_client(self):
        """测试创建 Ollama 客户端"""
        client = Factory.getClient()
        assert isinstance(client, OllamaClient)
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {'LLM_PROVIDER': 'openai'})
    @patch('src.llm.client.openai.OpenAI')
    def test_create_openai_client(self, mock_openai):
        """测试创建 OpenAI 客户端"""
        client = Factory.getClient()
        assert isinstance(client, OpenAIClient)
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {})
    def test_create_client_default(self):
        """测试默认客户端"""
        # 没有环境变量，应该使用默认值
        client = Factory.getClient()
        assert isinstance(client, BaseClient)

    @patch.dict(os.environ, {'LLM_PROVIDER': 'invalid_provider'})
    def test_create_invalid_client(self):
        """测试无效提供商"""
        with pytest.raises(Exception) as exc_info:
            Factory.getClient()
        assert "Unknown chat model provider" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
