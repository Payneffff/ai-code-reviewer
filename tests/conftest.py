#!/usr/bin/env python
"""
测试配置文件
提供全局 fixtures 和测试工具
"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 设置测试环境变量
os.environ.setdefault('DATABASE_TYPE', 'sqlite')
os.environ.setdefault('LLM_PROVIDER', 'ollama')
os.environ.setdefault('JWT_SECRET_KEY', 'test_secret_key_for_testing_only')


@pytest.fixture(scope="session")
def test_data_dir():
    """测试数据目录"""
    data_dir = Path(__file__).parent / "data"
    data_dir.mkdir(exist_ok=True)
    return data_dir


@pytest.fixture(scope="function")
def temp_db_file():
    """临时数据库文件"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    yield db_path
    # 清理
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture(scope="function")
def mock_llm_response():
    """模拟 LLM 响应"""
    return """
## 代码审查报告

### 总体评价
代码质量良好，建议优化以下问题：

### 发现的问题

#### 1. 安全问题 - 高
**位置**: `auth.py:45`
**描述**: 未对用户输入进行验证
**建议**: 添加输入验证

#### 2. 性能问题 - 中
**位置**: `database.py:120`
**描述**: N+1 查询问题
**建议**: 使用 join 或预加载

### 总结
共发现 2 个问题，请及时修复。
"""


@pytest.fixture(scope="function")
def mock_webhook_payload():
    """模拟 GitLab Webhook payload"""
    return {
        "object_kind": "merge_request",
        "event_type": "merge_request",
        "user": {
            "id": 1,
            "name": "Test User",
            "email": "test@example.com",
            "username": "testuser"
        },
        "project": {
            "id": 123,
            "name": "test-project",
            "web_url": "https://gitlab.example.com/test-project",
            "path_with_namespace": "group/test-project"
        },
        "object_attributes": {
            "id": 456,
            "iid": 1,
            "title": "Test MR",
            "description": "Test description",
            "source_branch": "feature",
            "target_branch": "main",
            "author": {
                "id": 1,
                "name": "Test User"
            },
            "action": "open",
            "state": "opened",
            "merge_status": "can_be_merged"
        },
        "repository": {
            "homepage": "https://gitlab.example.com/test-project"
        }
    }


@pytest.fixture(scope="function")
def mock_project():
    """模拟项目数据"""
    return {
        "id": 1,
        "name": "test-project",
        "url": "https://gitlab.example.com/test-project",
        "namespace": "group",
        "gitlab_project_id": 123,
        "platform": "gitlab",
        "language": "Python",
        "webhook_url": "https://example.com/webhook"
    }


@pytest.fixture(scope="function")
def mock_user():
    """模拟用户数据"""
    return {
        "id": 1,
        "username": "testuser",
        "email": "test@example.com",
        "is_admin": True,
        "enabled": True
    }


@pytest.fixture(scope="function")
def mock_review_log():
    """模拟审查记录"""
    return {
        "id": 1,
        "project_name": "test-project",
        "mr_id": 456,
        "mr_title": "Test MR",
        "author": "testuser",
        "review_status": "completed",
        "llm_provider": "ollama",
        "model_name": "qwen2.5:14b",
        "total_tokens": 1000,
        "review_content": "Test review",
        "created_at": 1704067200
    }


@pytest.fixture(scope="function")
def mock_issue():
    """模拟问题数据"""
    return {
        "id": 1,
        "review_log_id": 1,
        "file_path": "test.py",
        "line_number": 42,
        "issue_type": "bug",
        "severity": "high",
        "title": "Test issue",
        "description": "Test description",
        "suggestion": "Fix it",
        "confidence": 0.9
    }


class MockLLMClient:
    """模拟 LLM 客户端"""

    def __init__(self, *args, **kwargs):
        self.model_name = "test-model"
        self.call_count = 0
        self.last_messages = None

    def chat(self, messages, **kwargs):
        """模拟 chat 方法"""
        self.call_count += 1
        self.last_messages = messages
        return "Test review response"

    def chat_stream(self, messages, **kwargs):
        """模拟流式 chat"""
        self.call_count += 1
        self.last_messages = messages
        yield "Test "
        yield "review "
        yield "response"


@pytest.fixture(scope="function")
def mock_llm_client():
    """模拟 LLM 客户端 fixture"""
    return MockLLMClient()


class MockDatabase:
    """模拟数据库"""

    def __init__(self):
        self.projects = []
        self.users = []
        self.review_logs = []
        self.issues = []
        self.query_count = 0

    def init_db(self):
        """初始化数据库"""
        pass

    def get_all_projects(self):
        """获取所有项目"""
        self.query_count += 1
        return self.projects

    def get_mr_review_logs(self, **kwargs):
        """获取 MR 审查日志"""
        self.query_count += 1
        return self.review_logs

    def save_mr_review_log(self, log_data):
        """保存 MR 审查日志"""
        self.query_count += 1
        log_data['id'] = len(self.review_logs) + 1
        self.review_logs.append(log_data)
        return log_data['id']

    def get_all_users(self):
        """获取所有用户"""
        self.query_count += 1
        return self.users

    def save_user(self, user_data):
        """保存用户"""
        self.query_count += 1
        user_data['id'] = len(self.users) + 1
        self.users.append(user_data)
        return user_data['id']


@pytest.fixture(scope="function")
def mock_database():
    """模拟数据库 fixture"""
    return MockDatabase()


@pytest.fixture(scope="function")
def temp_config_file():
    """临时配置文件"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
        f.write("# Test config\n")
        f.write("DATABASE_TYPE=sqlite\n")
        f.write("LLM_PROVIDER=ollama\n")
        config_path = f.name

    yield config_path

    # 清理
    if os.path.exists(config_path):
        os.unlink(config_path)


# 测试辅助函数
def create_test_diff():
    """创建测试 diff 数据"""
    return """
diff --git a/test.py b/test.py
index 1234567..abcdefg 100644
--- a/test.py
+++ b/test.py
@@ -1,5 +1,10 @@
 def hello():
-    print("Hello")
+    print("Hello World")
+    return True

 def test():
     pass
+    new_function()
"""


def create_test_code():
    """创建测试代码"""
    return '''
def calculate_sum(a, b):
    """计算两个数的和"""
    return a + b

class Calculator:
    def __init__(self):
        self.value = 0

    def add(self, num):
        self.value += num
        return self.value
'''


def pytest_collection_modifyitems(config, items):
    """pytest 集合修改 hook - 动态跳过 MySQL 测试"""
    import os

    # 当没有 MySQL 环境变量时，跳过所有 MySQL 测试
    skip_mysql = os.environ.get('MYSQL_HOST') is None
    if skip_mysql:
        for item in items:
            # 跳过 TestAsyncMySQLDatabase 类中的所有测试
            if item.parent and item.parent.name == 'TestAsyncMySQLDatabase':
                item.add_marker(
                    pytest.mark.skip(
                        reason="未设置 MYSQL_HOST 环境变量，跳过 MySQL 测试"
                    )
                )
