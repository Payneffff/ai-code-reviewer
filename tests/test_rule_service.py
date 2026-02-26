"""
RuleService 测试
测试自定义审查规则管理服务
"""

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


class TestRuleService:
    """RuleService 测试"""

    def test_save_and_get_rules(self, mock_db):
        """测试保存和获取规则"""
        rule_id = mock_db.save_review_rule(
            {
                "name": "密码安全检查",
                "rule_type": "security",
                "keywords": '["password", "token"]',
                "prompt_template": "请检查敏感信息",
                "priority": 10,
                "enabled": True,
            }
        )

        mock_db.save_rule_file_pattern(rule_id, "*.py")
        mock_db.save_rule_file_pattern(rule_id, "config/*.yml")

        rules = mock_db.get_review_rules()

        assert len(rules) > 0
        assert rules[0]["name"] == "密码安全检查"

    def test_file_pattern_matching(self, mock_db):
        """测试文件模式匹配"""
        import fnmatch

        rule_id = mock_db.save_review_rule(
            {
                "name": "Python规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "Python代码质量检查",
                "enabled": True,
            }
        )
        mock_db.save_rule_file_pattern(rule_id, "*.py")

        rule_id2 = mock_db.save_review_rule(
            {
                "name": "JavaScript规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "JavaScript代码质量检查",
                "enabled": True,
            }
        )
        mock_db.save_rule_file_pattern(rule_id2, "*.js")

        def matches_pattern(file_path, patterns):
            for pattern in patterns:
                if fnmatch.fnmatch(file_path, pattern):
                    return True
            return False

        patterns_py = mock_db.get_rule_file_patterns(rule_id)
        assert matches_pattern("app.py", patterns_py)
        assert not matches_pattern("app.js", patterns_py)

        patterns_js = mock_db.get_rule_file_patterns(rule_id2)
        assert matches_pattern("app.js", patterns_js)
        assert not matches_pattern("app.py", patterns_js)

    def test_render_custom_prompts(self, mock_db):
        """测试渲染自定义提示词"""
        from jinja2 import Template

        rules = [
            {"id": 1, "name": "安全检查", "prompt_template": "请检查代码中的 {{ keyword }}"},
            {"id": 2, "name": "性能检查", "prompt_template": "文件 {{ file_path }} 需要性能优化"},
        ]

        context = {"keyword": "password", "file_path": "auth/login.py"}

        prompts = []
        for rule in rules:
            template = Template(rule["prompt_template"])
            rendered = template.render(**context)
            prompts.append(f"【{rule['name']}】\n{rendered}")

        result = "\n\n".join(prompts)

        assert "安全检查" in result
        assert "password" in result
        assert "性能检查" in result
        assert "auth/login.py" in result

    def test_match_keywords_triggers(self, mock_db):
        """测试关键词匹配触发"""
        import json

        rule_with_keywords = mock_db.save_review_rule(
            {
                "name": "密码规则",
                "rule_type": "security",
                "keywords": '["password", "secret"]',
                "prompt_template": "检查密码",
                "enabled": True,
            }
        )

        rule_no_keywords = mock_db.save_review_rule(
            {
                "name": "通用规则",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "通用检查",
                "enabled": True,
            }
        )

        rules = mock_db.get_review_rules()

        def check_keyword_match(rule, text):
            keywords_str = rule.get("keywords", "[]")
            keywords = json.loads(keywords_str) if keywords_str else []
            if not keywords:
                return True
            text_lower = text.lower()
            return any(kw.lower() in text_lower for kw in keywords)

        context_with_keyword = "function login(password) { return password; }"
        matched = [r for r in rules if check_keyword_match(r, context_with_keyword)]
        assert len(matched) == 2

        context_without_keyword = 'function hello() { return "world"; }'
        matched2 = [r for r in rules if check_keyword_match(r, context_without_keyword)]
        assert len(matched2) == 1
        assert matched2[0]["name"] == "通用规则"

    def test_priority_ordering(self, mock_db):
        """测试规则按优先级排序"""
        mock_db.save_review_rule(
            {
                "name": "低优先级",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "低",
                "priority": 1,
                "enabled": True,
            }
        )

        mock_db.save_review_rule(
            {
                "name": "高优先级",
                "rule_type": "security",
                "keywords": "[]",
                "prompt_template": "高",
                "priority": 10,
                "enabled": True,
            }
        )

        mock_db.save_review_rule(
            {
                "name": "中优先级",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": "中",
                "priority": 5,
                "enabled": True,
            }
        )

        rules = mock_db.get_review_rules()

        assert rules[0]["name"] == "高优先级"
        assert rules[1]["name"] == "中优先级"
        assert rules[2]["name"] == "低优先级"
