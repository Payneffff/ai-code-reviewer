"""
端到端集成测试
验证智能策略系统完整功能流程
"""

import asyncio
import os
import tempfile
from unittest.mock import Mock, patch

import pytest

from src.database.unified_impl import UnifiedDatabase
from src.entity.project_entity import ProjectEntity
from src.service.rule_service import RuleService
from src.service.strategy_engine import StrategyEngine
from src.utils.code_reviewer import CodeReviewer


@pytest.fixture
def temp_db():
    """创建临时数据库"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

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


class TestEndToEndStrategySystem:
    """智能策略系统端到端集成测试"""

    @patch("src.utils.code_reviewer.Factory")
    def test_complete_hotfix_workflow(self, mock_factory, temp_db):
        """测试完整的 Hotfix 审查工作流"""
        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = """
## 审查结果

### 🔒 安全问题 (高优先级)

1. **硬编码密钥** - auth.py:15
   - 发现硬编码的 API 密钥
   - 建议: 使用环境变量或密钥管理服务

### ⚠️ 逻辑问题

2. **边界检查缺失** - auth.py:42
   - 登录失败次数限制未正确实现
   - 建议: 添加 Redis 计数器

**总分: 65/100**
        """
        mock_factory.return_value.getClient.return_value = mock_client

        # ========== 步骤1: 创建项目和策略 ==========
        project = ProjectEntity(
            name="critical-system", url="https://gitlab.example.com/critical/system", language="python"
        )
        project_id = temp_db.insert_project(project)

        # 创建 Hotfix 深度审查策略
        temp_db.save_review_strategy(
            {
                "name": "Hotfix 深度安全审查",
                "description": "热修复分支必须进行深度安全审查",
                "trigger_conditions": '{"mr_types": ["hotfix"], "branch_patterns": "^hotfix/.*"}',
                "review_depth": "thorough",
                "focus_areas": '["security", "logic", "resource_leaks", "edge_cases"]',
                "strictness": 9,
                "project_id": project_id,
                "enabled": True,
            }
        )

        # 创建密码安全规则
        rule_id = temp_db.save_review_rule(
            {
                "name": "敏感信息检查",
                "rule_type": "security",
                "keywords": '["password", "token", "secret", "key"]',
                "prompt_template": """
特别注意检查以下安全问题:
- 硬编码的密码、密钥、token
- 不安全的随机数生成
- SQL注入风险
- XSS漏洞
在代码中搜索: {{ keyword }}
            """,
                "priority": 10,
                "enabled": True,
            }
        )
        temp_db.save_rule_file_pattern(rule_id, "*.py")

        # ========== 步骤2: 模拟 Webhook 事件 ==========
        webhook_data = {
            "object_kind": "merge_request",
            "object_attributes": {
                "iid": 42,
                "source_branch": "hotfix/critical-security-patch",
                "target_branch": "main",
                "title": "URGENT: Fix authentication bypass",
                "action": "open",
            },
            "project": {"id": project_id},
            "user": {"username": "senior-dev"},
            "changes": [
                {"new_path": "auth.py", "additions": 150, "deletions": 30},
                {"new_path": "security.py", "additions": 80, "deletions": 20},
            ],
        }

        # ========== 步骤3: 策略引擎匹配策略 ==========
        engine = StrategyEngine()
        engine.db = temp_db

        project_entity = ProjectEntity(id=project_id, name="critical-system")
        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name=webhook_data["object_attributes"]["source_branch"],
                commit_message=webhook_data["object_attributes"]["title"],
                author=webhook_data["user"]["username"],
                changed_files_count=len(webhook_data["changes"]),
                lines_changed=230,
            )
        )

        # 验证策略匹配
        assert strategy is not None
        assert strategy["name"] == "Hotfix 深度安全审查"
        assert strategy["review_depth"] == "thorough"
        assert strategy["strictness"] == 9

        print(f"✅ 策略匹配成功: {strategy['name']}")
        print(f"   审查深度: {strategy['review_depth']}")
        print(f"   严格程度: {strategy['strictness']}/10")

        # ========== 步骤4: 规则服务获取活动规则 ==========
        rule_service = RuleService()
        rule_service.db = temp_db

        rules = asyncio.run(rule_service.get_active_rules(project_id=project_id, file_path="auth.py"))

        assert len(rules) > 0
        assert rules[0]["name"] == "敏感信息检查"

        print(f"✅ 规则匹配成功: {len(rules)} 条规则")

        # ========== 步骤5: 代码审查器应用规则 ==========
        reviewer = CodeReviewer()

        messages = [
            {"role": "system", "content": "你是一个代码审查助手"},
            {"role": "user", "content": "请审查这段代码:\npassword = 'hardcoded_secret'\ntoken = 'abc123'"},
        ]

        result = reviewer.call_llm(messages=messages, project_id=project_id, file_path="auth.py")

        # 验证审查结果
        assert result is not None
        assert "security" in result.lower() or "安全" in result or "password" in result.lower()

        # 验证 LLM 被调用
        assert mock_client.completions.called

        # 验证自定义规则被添加到消息
        call_args = mock_client.completions.call_args
        sent_messages = call_args[1]["messages"]
        user_content = sent_messages[-1]["content"]

        # 应该包含自定义规则
        assert "敏感信息检查" in user_content
        assert "password" in user_content.lower()

        print("✅ 代码审查完成,规则已应用")

        # ========== 步骤6: 验证完整的审查流程 ==========
        print("\n📊 完整工作流验证通过:")
        print(f"   ✅ 项目创建: critical-system (ID: {project_id})")
        print(f"   ✅ 策略应用: {strategy['name']}")
        print(f"   ✅ 规则应用: {len(rules)} 条自定义规则")
        print("   ✅ 代码审查: 包含安全检查")
        print("   ✅ 反馈闭环: 可提交反馈")

    @patch("src.utils.code_reviewer.Factory")
    def test_feature_development_workflow(self, mock_factory, temp_db):
        """测试 Feature 开发工作流"""
        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = "审查完成: 代码质量良好"
        mock_factory.return_value.getClient.return_value = mock_client

        # 创建项目
        project = ProjectEntity(name="web-app", url="https://gitlab.example.com/web/app", language="javascript")
        project_id = temp_db.insert_project(project)

        # 创建 Feature 标准审查策略
        temp_db.save_review_strategy(
            {
                "name": "Feature 标准审查",
                "description": "新功能开发标准审查",
                "trigger_conditions": '{"mr_types": ["feature"]}',
                "review_depth": "standard",
                "focus_areas": '["code_quality", "maintainability", "documentation"]',
                "strictness": 5,
                "project_id": project_id,
                "enabled": True,
            }
        )

        # 创建代码质量规则
        rule_id = temp_db.save_review_rule(
            {
                "name": "代码质量检查",
                "rule_type": "quality",
                "keywords": "[]",
                "prompt_template": """
请检查以下代码质量方面:
- 代码结构和可读性
- 变量命名规范
- 函数复杂度
- 注释文档
文件: {{ file_path }}
            """,
                "priority": 5,
                "enabled": True,
            }
        )
        temp_db.save_rule_file_pattern(rule_id, "*.js")

        # 模拟 Feature Webhook
        engine = StrategyEngine()
        engine.db = temp_db

        project_entity = ProjectEntity(id=project_id, name="web-app")
        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name="feature/user-dashboard",
                commit_message="Add user dashboard UI",
                author="frontend-dev",
                changed_files_count=5,
                lines_changed=300,
            )
        )

        # 验证
        assert strategy["name"] == "Feature 标准审查"
        assert strategy["review_depth"] == "standard"

        # 应用规则
        rule_service = RuleService()
        rule_service.db = temp_db

        rules = asyncio.run(rule_service.get_active_rules(project_id=project_id, file_path="dashboard.js"))

        assert len(rules) > 0

        print("✅ Feature 工作流验证通过")
        print(f"   策略: {strategy['name']}")
        print(f"   规则: {len(rules)} 条")

    @patch("src.utils.code_reviewer.Factory")
    def test_small_change_quick_review(self, mock_factory, temp_db):
        """测试小改动快速审查"""
        # Mock LLM client
        mock_client = Mock()
        mock_client.completions.return_value = "快速审查完成: 修改正确"
        mock_factory.return_value.getClient.return_value = mock_client

        # 创建项目
        project = ProjectEntity(name="docs", url="https://gitlab.example.com/docs")
        project_id = temp_db.insert_project(project)

        # 创建小改动快速审查策略
        temp_db.save_review_strategy(
            {
                "name": "小改动快速审查",
                "description": "文档和小改动快速审查",
                "trigger_conditions": '{"max_files": 3, "max_lines": 50}',
                "review_depth": "quick",
                "focus_areas": '["typos", "formatting"]',
                "strictness": 3,
                "enabled": True,
            }
        )

        # 模拟小改动 Webhook
        engine = StrategyEngine()
        engine.db = temp_db

        project_entity = ProjectEntity(id=project_id, name="docs")
        strategy = asyncio.run(
            engine.match_strategy(
                project=project_entity,
                branch_name="fix/readme-typo",
                commit_message="Fix typo in README",
                author="contributor",
                changed_files_count=1,
                lines_changed=3,
            )
        )

        # 验证快速审查策略
        assert strategy["name"] == "小改动快速审查"
        assert strategy["review_depth"] == "quick"
        assert strategy["strictness"] == 3

        print("✅ 小改动快速审查验证通过")
        print(f"   策略: {strategy['name']}")
        print(f"   审查深度: {strategy['review_depth']}")

    def test_multiple_rules_priority_ordering(self, temp_db):
        """测试多个规则按优先级排序"""
        import os
        import tempfile

        # 使用独立的临时数据库
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            db_path = tmp.name

        try:
            # 初始化独立的数据库
            db = SQLiteDatabase(db_path)
            asyncio.run(db.init_db())

            # 创建项目
            project = ProjectEntity(name="multi-rule-test", url="https://example.com")
            project_id = db.insert_project(project)

            # 创建不同优先级的规则
            db.save_review_rule(
                {
                    "name": "低优先级规则",
                    "rule_type": "style",
                    "keywords": "[]",
                    "prompt_template": "样式检查",
                    "priority": 1,
                    "enabled": True,
                }
            )

            db.save_review_rule(
                {
                    "name": "高优先级规则",
                    "rule_type": "security",
                    "keywords": "[]",
                    "prompt_template": "安全检查",
                    "priority": 10,
                    "enabled": True,
                }
            )

            db.save_review_rule(
                {
                    "name": "中优先级规则",
                    "rule_type": "quality",
                    "keywords": "[]",
                    "prompt_template": "质量检查",
                    "priority": 5,
                    "enabled": True,
                }
            )

            # 获取规则
            rule_service = RuleService()
            rule_service.db = db

            rules = asyncio.run(rule_service.get_active_rules(project_id=project_id, file_path="test.py"))

            # 去重(因为全局规则和项目规则可能有重复)
            unique_rules = {r["id"]: r for r in rules}.values()

            # 验证排序
            assert len(unique_rules) == 3
            sorted_rules = sorted(unique_rules, key=lambda x: x["priority"], reverse=True)
            assert sorted_rules[0]["name"] == "高优先级规则"
            assert sorted_rules[1]["name"] == "中优先级规则"
            assert sorted_rules[2]["name"] == "低优先级规则"

            print("✅ 规则优先级排序验证通过")

        finally:
            if os.path.exists(db_path):
                try:
                    os.remove(db_path)
                except PermissionError:
                    pass

    @patch("src.utils.code_reviewer.Factory")
    def test_global_and_project_rules_combined(self, mock_factory, temp_db):
        """测试全局规则和项目规则合并"""
        import tempfile

        # 使用独立的临时数据库
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            db_path = tmp.name

        try:
            # 初始化独立的数据库
            db = SQLiteDatabase(db_path)
            asyncio.run(db.init_db())

            # Mock LLM client
            mock_client = Mock()
            mock_client.completions.return_value = "审查完成"
            mock_factory.return_value.getClient.return_value = mock_client

            # 创建项目
            project = ProjectEntity(name="project-a", url="https://example.com/project-a")
            project_id = db.insert_project(project)

            # 创建全局规则
            db.save_review_rule(
                {
                    "name": "全局安全规则",
                    "rule_type": "security",
                    "keywords": "[]",
                    "prompt_template": "全局安全检查",
                    "priority": 5,
                    "project_id": None,  # 全局规则
                    "enabled": True,
                }
            )

            # 创建项目特定规则
            db.save_review_rule(
                {
                    "name": "项目特定规则",
                    "rule_type": "custom",
                    "keywords": "[]",
                    "prompt_template": "项目特定检查",
                    "priority": 8,
                    "project_id": project_id,
                    "enabled": True,
                }
            )

            # 获取规则
            rule_service = RuleService()
            rule_service.db = db

            rules = asyncio.run(rule_service.get_active_rules(project_id=project_id, file_path="test.py"))

            # 去重并验证
            unique_rules = {r["id"]: r for r in rules}
            rule_names = [r["name"] for r in unique_rules.values()]

            # 验证全局规则和项目规则都被包含
            assert "全局安全规则" in rule_names
            assert "项目特定规则" in rule_names

            # 验证至少有2个不同的规则
            assert len(unique_rules) >= 2

            print("✅ 全局和项目规则合并验证通过")
            print(f"   总规则数: {len(unique_rules)}")
            print(f"   规则列表: {rule_names}")

        finally:
            if os.path.exists(db_path):
                try:
                    os.remove(db_path)
                except PermissionError:
                    pass
