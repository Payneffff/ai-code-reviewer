"""
RuleService 测试
测试自定义审查规则管理服务
"""

import asyncio
import os
import tempfile

import pytest

from src.database.unified_impl import UnifiedDatabase


@pytest.fixture
def temp_db():
    """创建临时数据库"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    # 设置环境变量
    os.environ["DATABASE_TYPE"] = "sqlite"
    os.environ["SQLITE_DB_PATH"] = db_path

    db_url = f"sqlite+aiosqlite:///{db_path}"
    db = UnifiedDatabase(db_url)
    asyncio.run(db.connect())
    asyncio.run(db.init_db())

    yield db

    # 清理
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except PermissionError:
            pass


class TestRuleService:
    """RuleService 测试"""

    def test_get_active_rules(self, temp_db):
        """测试获取活动规则"""
        from src.service.rule_service import RuleService

        # 创建测试规则
        rule_id = temp_db.save_review_rule(
            {
                "name": "密码安全检查",
                "rule_type": "security",
                "keywords": '["password", "token"]',
                "prompt_template": "请检查敏感信息",
                "priority": 10,
                "enabled": True,
            }
        )

        # 添加文件模式
        temp_db.save_rule_file_pattern(rule_id, "*.py")
        temp_db.save_rule_file_pattern(rule_id, "config/*.yml")

        # 创建服务实例
        service = RuleService()
        service.db = temp_db

        # 获取活动规则
        rules = asyncio.run(service.get_active_rules(project_id=None, file_path="auth.py"))

        assert len(rules) > 0
        assert rules[0]["name"] == "密码安全检查"

    def test_get_active_rules_with_file_pattern_matching(self, temp_db):
        """测试文件模式匹配"""
        from src.service.rule_service import RuleService

        # 创建只匹配 .py 文件的规则
        rule_id = temp_db.save_review_rule(
            {
                "name": "Python规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "Python代码质量检查",
                "enabled": True,
            }
        )
        temp_db.save_rule_file_pattern(rule_id, "*.py")

        # 创建只匹配 .js 文件的规则
        rule_id2 = temp_db.save_review_rule(
            {
                "name": "JavaScript规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "JavaScript代码质量检查",
                "enabled": True,
            }
        )
        temp_db.save_rule_file_pattern(rule_id2, "*.js")

        service = RuleService()
        service.db = temp_db

        # 测试 Python 文件
        rules_py = asyncio.run(service.get_active_rules(project_id=None, file_path="app.py"))
        assert len(rules_py) == 1
        assert rules_py[0]["name"] == "Python规则"

        # 测试 JavaScript 文件
        rules_js = asyncio.run(service.get_active_rules(project_id=None, file_path="app.js"))
        assert len(rules_js) == 1
        assert rules_js[0]["name"] == "JavaScript规则"

    def test_render_custom_prompts(self, temp_db):
        """测试渲染自定义提示词"""
        from src.service.rule_service import RuleService

        rules = [
            {"id": 1, "name": "安全检查", "prompt_template": "请检查代码中的 {{ keyword }}"},
            {"id": 2, "name": "性能检查", "prompt_template": "文件 {{ file_path }} 需要性能优化"},
        ]

        service = RuleService()
        service.db = temp_db

        context = {"keyword": "password", "file_path": "auth/login.py"}

        prompts = asyncio.run(service.render_custom_prompts(rules, context))

        assert "安全检查" in prompts
        assert "password" in prompts
        assert "性能检查" in prompts
        assert "auth/login.py" in prompts

    def test_match_keywords_triggers(self, temp_db):
        """测试关键词匹配触发"""
        from src.service.rule_service import RuleService

        # 创建带关键词的规则
        temp_db.save_review_rule(
            {
                "name": "密码规则",
                "rule_type": "security",
                "keywords": '["password", "secret"]',
                "prompt_template": "检查密码",
                "enabled": True,
            }
        )

        # 创建无关键词的规则
        temp_db.save_review_rule(
            {
                "name": "通用规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "通用检查",
                "enabled": True,
            }
        )

        service = RuleService()
        service.db = temp_db

        rules = temp_db.get_review_rules()

        # 测试包含关键词的上下文
        context = {"diffs_text": "function login(password) { return password; }", "commits_text": "Add password field"}

        matched = asyncio.run(service.match_keywords_triggers(rules, context))

        # 两条规则都应该匹配（无关键词的规则默认匹配）
        assert len(matched) == 2

        # 测试不包含关键词的上下文
        context2 = {"diffs_text": 'function hello() { return "world"; }', "commits_text": "Add hello function"}

        matched2 = asyncio.run(service.match_keywords_triggers(rules, context2))

        # 只有通用规则匹配
        assert len(matched2) == 1
        assert matched2[0]["name"] == "通用规则"

    def test_priority_ordering(self, temp_db):
        """测试规则按优先级排序"""
        from src.service.rule_service import RuleService

        # 创建不同优先级的规则
        temp_db.save_review_rule(
            {
                "name": "低优先级",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "低",
                "priority": 1,
                "enabled": True,
            }
        )

        temp_db.save_review_rule(
            {
                "name": "高优先级",
                "rule_type": "security",
                "keywords": "[]",
                "prompt_template": "高",
                "priority": 10,
                "enabled": True,
            }
        )

        temp_db.save_review_rule(
            {
                "name": "中优先级",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "中",
                "priority": 5,
                "enabled": True,
            }
        )

        service = RuleService()
        service.db = temp_db

        rules = asyncio.run(service.get_active_rules(project_id=None, file_path="test.py"))

        # 验证排序：高优先级在前
        assert rules[0]["name"] == "高优先级"
        assert rules[1]["name"] == "中优先级"
        assert rules[2]["name"] == "低优先级"
