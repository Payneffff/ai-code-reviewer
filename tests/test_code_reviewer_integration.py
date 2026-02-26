"""
code_reviewer 集成测试
测试规则服务和策略引擎集成到审查流程
"""

from unittest.mock import Mock, patch

import pytest


class MockDatabase:
    """模拟数据库"""

    def __init__(self):
        self._rules = []
        self._file_patterns = {}
        self._next_id = 1

    def save_review_rule(self, rule_data):
        rule = dict(rule_data)
        rule["id"] = self._next_id
        self._next_id += 1
        self._rules.append(rule)
        return rule["id"]

    def save_rule_file_pattern(self, rule_id, file_pattern):
        if rule_id not in self._file_patterns:
            self._file_patterns[rule_id] = []
        self._file_patterns[rule_id].append(file_pattern)

    def get_review_rules(self, project_id=None, enabled=None):
        rules = self._rules
        if project_id is not None:
            rules = [r for r in rules if r.get("project_id") == project_id or r.get("project_id") is None]
        if enabled is not None:
            rules = [r for r in rules if r.get("enabled") == enabled]
        return sorted(rules, key=lambda x: x.get("priority", 0), reverse=True)

    def get_rule_file_patterns(self, rule_id):
        return self._file_patterns.get(rule_id, [])


@pytest.fixture
def mock_db():
    """创建模拟数据库"""
    return MockDatabase()


class TestCodeReviewerIntegration:
    """代码审查器集成测试"""

    @patch("src.utils.code_reviewer.Factory")
    def test_reviewer_initializes_rule_service(self, mock_factory, mock_db):
        """测试审查器初始化规则服务"""
        mock_client = Mock()
        mock_client.completions.return_value = "代码审查完成"
        mock_factory.return_value.getClient.return_value = mock_client

        from src.utils.code_reviewer import CodeReviewer

        reviewer = CodeReviewer()

        assert reviewer.rule_service is not None
        assert reviewer.strategy_engine is not None

    @patch("src.utils.code_reviewer.Factory")
    def test_call_llm_with_custom_rules(self, mock_factory, mock_db):
        """测试使用自定义规则进行审查"""
        mock_client = Mock()
        mock_client.completions.return_value = "审查结果：发现密码安全问题"
        mock_factory.return_value.getClient.return_value = mock_client

        rule_id = mock_db.save_review_rule(
            {
                "name": "密码安全检查",
                "rule_type": "security",
                "keywords": '["password"]',
                "prompt_template": "特别注意：请检查代码中是否包含硬编码的密码",
                "priority": 10,
                "enabled": True,
            }
        )
        mock_db.save_rule_file_pattern(rule_id, "*.py")

        from src.utils.code_reviewer import CodeReviewer

        reviewer = CodeReviewer()

        messages = [
            {"role": "system", "content": "你是一个代码审查助手"},
            {"role": "user", "content": "请审查这段代码：\npassword = '123456'"},
        ]

        result = reviewer.call_llm(messages=messages, project_id=1, file_path="auth.py")

        assert result is not None
        assert mock_client.completions.called

        call_args = mock_client.completions.call_args
        sent_messages = call_args[1]["messages"]
        user_content = sent_messages[-1]["content"]

        assert "自定义审查规则" in user_content
        assert "密码安全检查" in user_content

    @patch("src.utils.code_reviewer.Factory")
    def test_call_llm_without_project_info(self, mock_factory, mock_db):
        """测试不提供项目信息时不应用自定义规则"""
        mock_client = Mock()
        mock_client.completions.return_value = "代码审查完成"
        mock_factory.return_value.getClient.return_value = mock_client

        from src.utils.code_reviewer import CodeReviewer

        reviewer = CodeReviewer()

        messages = [
            {"role": "system", "content": "你是一个代码审查助手"},
            {"role": "user", "content": "请审查这段代码"},
        ]

        result = reviewer.call_llm(messages)

        assert result is not None

        call_args = mock_client.completions.call_args
        sent_messages = call_args[1]["messages"]
        user_content = sent_messages[-1]["content"]

        assert "自定义审查规则" not in user_content

    @patch("src.utils.code_reviewer.Factory")
    def test_call_llm_handles_gracefully(self, mock_factory, mock_db):
        """测试 call_llm 正常处理各种情况"""
        mock_client = Mock()
        mock_client.completions.return_value = "代码审查完成，没有发现问题"
        mock_factory.return_value.getClient.return_value = mock_client

        from src.utils.code_reviewer import CodeReviewer

        reviewer = CodeReviewer()

        test_cases = [
            ([{"role": "user", "content": "test"}], None, None, "无项目信息"),
            ([{"role": "user", "content": "test"}], 999, "test.py", "项目不存在"),
        ]

        for messages, project_id, file_path, desc in test_cases:
            result = reviewer.call_llm(messages, project_id=project_id, file_path=file_path)
            assert result is not None, f"{desc} 应该返回结果"

        assert mock_client.completions.call_count == len(test_cases)
