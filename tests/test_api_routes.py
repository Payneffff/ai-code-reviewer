"""
API路由集成测试
测试所有主要API端点的功能性和响应格式
"""

import pytest
from fastapi.testclient import TestClient

from app import create_app


class TestAuthAPI:
    """测试认证相关API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    def test_login_endpoint_exists(self, client):
        """测试登录端点存在"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        assert response.status_code in [200, 401]

    def test_login_wrong_password(self, client):
        """测试错误密码登录"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "wrong_password"})

        assert response.status_code == 401
        data = response.json()
        assert "message" in data or "detail" in data

    def test_login_missing_fields(self, client):
        """测试缺少字段登录"""
        response = client.post("/api/auth/login", json={})
        assert response.status_code == 422

    def test_me_endpoint_requires_auth(self, client):
        """测试获取当前用户需要认证"""
        response = client.get("/api/auth/me")
        assert response.status_code in [401, 403]


class TestProjectsAPI:
    """测试项目管理API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_projects_requires_auth(self, client):
        """测试项目列表需要认证"""
        response = client.get("/api/projects")
        assert response.status_code in [401, 403]

    def test_projects_list_with_auth(self, client, auth_token):
        """测试获取项目列表"""
        if not auth_token:
            pytest.skip("No auth token - database not available")

        response = client.get("/api/projects", headers={"Authorization": f"Bearer {auth_token}"})

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "data" in data
        assert "total" in data

    def test_project_detail_requires_auth(self, client):
        """测试项目详情需要认证"""
        response = client.get("/api/projects/1")
        assert response.status_code in [401, 403]


class TestReviewAPI:
    """测试审查记录API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_review_logs_requires_auth(self, client):
        """测试审查日志需要认证"""
        response = client.get("/api/review/logs")
        assert response.status_code in [401, 403]

    def test_review_logs_with_auth(self, client, auth_token):
        """测试获取审查日志"""
        if not auth_token:
            pytest.skip("No auth token - database not available")

        response = client.get(
            "/api/review/logs?type=push&page=1&page_size=10", headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"

    def test_review_stats_requires_auth(self, client):
        """测试审查统计需要认证"""
        response = client.get("/api/review/stats")
        assert response.status_code in [401, 403]


class TestSettingsAPI:
    """测试设置API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_timezone_config_public(self, client):
        """测试获取时区配置（公开）"""
        response = client.get("/api/settings/timezone")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "timezone" in data["data"]

    def test_notification_settings_requires_auth(self, client):
        """测试通知配置需要认证"""
        response = client.get("/api/settings/notification")
        assert response.status_code in [401, 403]


class TestResponseFormat:
    """测试统一响应格式"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    def test_404_response_format(self, client):
        """测试404响应格式"""
        response = client.get("/api/nonexistent-endpoint")

        assert response.status_code == 404

    def test_405_response_format(self, client):
        """测试405响应格式"""
        response = client.delete("/api/auth/login")

        assert response.status_code == 405

    def test_422_response_format(self, client):
        """测试422响应格式"""
        response = client.post("/api/auth/login", json={"invalid": "data"})

        assert response.status_code == 422
