"""
API路由集成测试
测试所有主要API端点的功能性和响应格式
"""

import pytest
import json
from fastapi.testclient import TestClient

from app import create_app
from dependencies import create_access_token


class TestAuthAPI:
    """测试认证相关API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    def test_login_success(self, client):
        """测试成功登录"""
        # 使用配置文件中的默认账户
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "data" in data
        assert "access_token" in data["data"]
        assert data["message"] == "登录成功"

    def test_login_wrong_password(self, client):
        """测试错误密码登录"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "wrong_password"
        })

        assert response.status_code == 401
        data = response.json()
        assert "message" in data or "detail" in data

    def test_get_current_user(self, client):
        """测试获取当前用户信息"""
        # 先登录获取token
        login_response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })

        if login_response.status_code == 200:
            token = login_response.json()["data"]["access_token"]

            response = client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "SUCCESS"
            assert "data" in data


class TestProjectsAPI:
    """测试项目管理API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_get_projects_list(self, client, auth_token):
        """测试获取项目列表"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "data" in data
        assert "total" in data
        assert isinstance(data["data"], list)

    def test_get_projects_with_pagination(self, client, auth_token):
        """测试项目分页"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/projects?page=1&page_size=10",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "page" in data
        assert "page_size" in data
        assert data["page"] == 1
        assert data["page_size"] == 10

    def test_get_project_detail_success(self, client, auth_token):
        """测试获取项目详情"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/projects/1",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        # 可能404如果项目不存在
        assert response.status_code in [200, 404]

    def test_update_project_config(self, client, auth_token):
        """测试更新项目配置"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.put(
            "/api/projects/1/config",
            json={
                "language": "Python",
                "architecture": "Microservices"
            },
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        # 可能404如果项目不存在
        assert response.status_code in [200, 404]


class TestReviewAPI:
    """测试审查记录API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_get_review_logs_push(self, client, auth_token):
        """测试获取push类型审查日志"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/review/logs?type=push&page=1&page_size=10",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "data" in data
        assert "total" in data

    def test_get_review_logs_mr(self, client, auth_token):
        """测试获取MR类型审查日志"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/review/logs?type=mr&page=1&page_size=10",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"

    def test_get_review_logs_with_filters(self, client, auth_token):
        """测试带筛选条件的审查日志查询"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/review/logs?type=push&authors=testuser&page=1",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"

    def test_get_review_statistics(self, client, auth_token):
        """测试获取审查统计"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/review/stats?type=push",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"

    def test_get_review_trends(self, client, auth_token):
        """测试获取审查趋势"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/review/trends?days=30&interval=daily",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"


class TestFileReviewAPI:
    """测试文件审查API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_get_project_branches(self, client, auth_token):
        """测试获取项目分支列表"""
        if not auth_token:
            pytest.skip("No auth token")

        # 假设项目ID为1存在
        response = client.get(
            "/api/projects/1/branches",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        # 可能404如果项目不存在
        assert response.status_code in [200, 404]

    def test_get_project_filetree(self, client, auth_token):
        """测试获取项目文件树"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/projects/1/filetree?branch=main",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        # 可能404如果项目不存在
        assert response.status_code in [200, 404]

    def test_get_file_review_logs(self, client, auth_token):
        """测试获取文件审查记录"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/projects/1/file-review/logs?limit=50",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "data" in data


class TestSettingsAPI:
    """测试设置API"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_get_notification_settings(self, client, auth_token):
        """测试获取通知配置"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/settings/notification",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "data" in data
        assert "dingtalk" in data["data"]
        assert "wecom" in data["data"]
        assert "feishu" in data["data"]

    def test_get_timezone_config(self, client):
        """测试获取时区配置"""
        response = client.get("/api/settings/timezone")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert "timezone" in data["data"]


class TestResponseFormat:
    """测试统一响应格式"""

    @pytest.fixture
    def client(self):
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证token"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin"
        })
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        return None

    def test_success_response_format(self, client, auth_token):
        """测试成功响应格式"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        if response.status_code == 200:
            data = response.json()
            # 检查必需字段
            assert "data" in data
            assert "status" in data
            assert data["status"] == "SUCCESS"
            assert "message" in data

    def test_error_response_format(self, client):
        """测试错误响应格式"""
        response = client.get("/api/nonexistent-endpoint")

        assert response.status_code == 404
        data = response.json()
        # 检查错误字段
        assert "message" in data or "detail" in data

    def test_paginated_response_format(self, client, auth_token):
        """测试分页响应格式"""
        if not auth_token:
            pytest.skip("No auth token")

        response = client.get(
            "/api/review/logs?type=push&page=1&page_size=10",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        if response.status_code == 200:
            data = response.json()
            # 检查分页字段
            assert "total" in data
            assert "page" in data
            assert "page_size" in data
            assert "data" in data
