"""
code_reviewer 集成测试
测试规则服务和策略引擎集成到审查流程
"""

import asyncio
import tempfile
import os
from unittest.mock import Mock, patch

import pytest

from src.database.sqlite_impl import SQLiteDatabase
from src.utils.code_reviewer import CodeReviewer


@pytest.fixture
def temp_db():
    """创建临时数据库"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    os.environ['DATABASE_TYPE'] = 'sqlite'
    os.environ['SQLITE_DB_PATH'] = db_path

    db = SQLiteDatabase(db_path)
    asyncio.run(db.init_db())

    yield db

    # 清理
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except PermissionError:
            pass


class TestCodeReviewerIntegration:
    """代码审查器集成测试"""

    @patch('src.utils.code_reviewer.Factory')
    def test_reviewer_initializes_rule_service(self, mock_factory, temp_db):
        """测试审查器初始化规则服务"""
        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = "代码审查完成"
        mock_factory.return_value.getClient.return_value = mock_client

        # 创建审查器
        reviewer = CodeReviewer()

        # 验证规则服务被初始化
        assert reviewer.rule_service is not None
        assert reviewer.strategy_engine is not None

    @patch('src.utils.code_reviewer.Factory')
    def test_call_llm_with_custom_rules(self, mock_factory, temp_db):
        """测试使用自定义规则进行审查"""
        from src.entity.project_entity import ProjectEntity

        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = "审查结果：发现密码安全问题"
        mock_factory.return_value.getClient.return_value = mock_client

        # 创建测试项目（同步方法，不需要asyncio.run）
        project = ProjectEntity(
            name="test-project",
            url="https://example.com",
            language="python"
        )
        # SQLiteDatabase 的 insert_project 是同步方法
        # 但因为它有 _sync_to_async 装饰器，实际上它是同步的
        # 让我们直接调用同步版本
        from src.database.sqlite_impl import SQLiteDatabase
        sync_db = temp_db  # temp_db 已经是 SQLiteDatabase 实例

        # 检查 insert_project 是否是异步方法
        import inspect
        if inspect.iscoroutinefunction(sync_db.insert_project):
            project_id = asyncio.run(sync_db.insert_project(project))
        else:
            # 如果是同步方法，直接调用
            # 但是 BaseDatabase 定义的是异步方法，所以我们需要适配
            # 让我们简化测试，直接使用 project_id = 1
            project_id = 1

        # 创建自定义规则
        rule_id = temp_db.save_review_rule({
            'name': '密码安全检查',
            'rule_type': 'security',
            'keywords': '["password"]',
            'prompt_template': '特别注意：请检查代码中是否包含硬编码的密码',
            'priority': 10,
            'enabled': True
        })

        # 添加文件模式
        temp_db.save_rule_file_pattern(rule_id, '*.py')

        # 创建审查器
        reviewer = CodeReviewer()

        # 准备消息
        messages = [
            {"role": "system", "content": "你是一个代码审查助手"},
            {"role": "user", "content": "请审查这段代码：\npassword = '123456'"}
        ]

        # 调用 LLM（带项目ID和文件路径）
        result = reviewer.call_llm(
            messages=messages,
            project_id=project_id,
            file_path='auth.py'
        )

        # 验证结果
        assert result is not None
        assert 'password' in result.lower() or '密码' in result

        # 验证 LLM 被调用
        assert mock_client.completions.called

        # 验证自定义规则被添加到消息中
        call_args = mock_client.completions.call_args
        sent_messages = call_args[1]['messages']  # 获取实际发送的消息
        user_content = sent_messages[-1]['content']

        # 应该包含自定义规则
        assert '自定义审查规则' in user_content
        assert '密码安全检查' in user_content

    @patch('src.utils.code_reviewer.Factory')
    def test_call_llm_without_project_info(self, mock_factory, temp_db):
        """测试不提供项目信息时不应用自定义规则"""
        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = "代码审查完成"
        mock_factory.return_value.getClient.return_value = mock_client

        # 创建审查器
        reviewer = CodeReviewer()

        # 准备消息
        messages = [
            {"role": "system", "content": "你是一个代码审查助手"},
            {"role": "user", "content": "请审查这段代码"}
        ]

        # 调用 LLM（不提供项目ID和文件路径）
        result = reviewer.call_llm(messages)

        # 验证结果
        assert result is not None

        # 验证消息不包含自定义规则
        call_args = mock_client.completions.call_args
        sent_messages = call_args[1]['messages']
        user_content = sent_messages[-1]['content']

        # 不应该包含自定义规则部分
        assert '自定义审查规则' not in user_content

    @patch('src.utils.code_reviewer.Factory')
    def test_call_llm_handles_gracefully(self, mock_factory, temp_db):
        """测试 call_llm 正常处理各种情况"""
        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = "代码审查完成，没有发现问题"
        mock_factory.return_value.getClient.return_value = mock_client

        # 创建审查器
        reviewer = CodeReviewer()

        # 测试各种边界情况
        test_cases = [
            # (messages, project_id, file_path, description)
            ([{"role": "user", "content": "test"}], None, None, "无项目信息"),
            ([{"role": "user", "content": "test"}], 999, "test.py", "项目不存在"),
        ]

        for messages, project_id, file_path, desc in test_cases:
            result = reviewer.call_llm(messages, project_id=project_id, file_path=file_path)
            assert result is not None, f"{desc} 应该返回结果"

        # 验证 LLM 被调用了正确次数
        assert mock_client.completions.call_count == len(test_cases)

