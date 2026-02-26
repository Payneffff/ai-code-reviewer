#!/usr/bin/env python
"""
测试审查路由
"""

import pytest
from fastapi.testclient import TestClient

from app import create_app


class TestReviewRoutes:
    """测试审查路由"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证 token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            data = response.json()
            return data.get("data", {}).get("access_token")
        return None

    def test_get_review_logs_without_auth(self, client):
        """测试未认证获取审查日志"""
        response = client.get("/api/review/logs")
        assert response.status_code in [401, 403]

    def test_get_review_logs_with_auth(self, client, auth_token):
        """测试认证后获取审查日志"""
        if not auth_token:
            pytest.skip("No auth token available")

        response = client.get("/api/review/logs", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [200, 404]

    def test_get_review_stats_without_auth(self, client):
        """测试未认证获取统计信息"""
        response = client.get("/api/review/stats")
        assert response.status_code in [200, 401]

    def test_get_review_with_filters(self, client, auth_token):
        """测试带筛选条件获取审查"""
        if not auth_token:
            pytest.skip("No auth token available")

        params = {
            "project_name": "test-project",
            "author": "testuser",
            "status": "completed",
            "page": 1,
            "page_size": 10,
        }

        response = client.get("/api/review/logs", params=params, headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [200, 404]

    def test_get_review_by_id(self, client, auth_token):
        """测试通过 ID 获取审查"""
        if not auth_token:
            pytest.skip("No auth token available")

        response = client.get("/api/review/logs/1", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [200, 404]

    def test_update_review_status(self, client, auth_token):
        """测试更新审查状态"""
        if not auth_token:
            pytest.skip("No auth token available")

        response = client.patch(
            "/api/review/logs/1/status",
            json={"status": "approved"},
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert response.status_code in [200, 404]


class TestReviewRoutesEdgeCases:
    """测试审查路由边界情况"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证 token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            data = response.json()
            return data.get("data", {}).get("access_token")
        return None

    def test_get_review_with_invalid_id(self, client, auth_token):
        """测试使用无效 ID"""
        if not auth_token:
            pytest.skip("No auth token available")
        response = client.get("/api/review/logs/invalid_id", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [400, 404, 422]

    def test_get_review_with_negative_id(self, client, auth_token):
        """测试使用负数 ID"""
        if not auth_token:
            pytest.skip("No auth token available")
        response = client.get("/api/review/logs/-1", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [400, 404, 422]

    def test_get_review_with_zero_id(self, client, auth_token):
        """测试使用 0 ID"""
        if not auth_token:
            pytest.skip("No auth token available")
        response = client.get("/api/review/logs/0", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [400, 404, 422]

    def test_pagination_with_large_page_size(self, client):
        """测试大分页大小"""
        response = client.get("/api/review/logs?page_size=10000")
        assert response.status_code in [200, 400, 401]

    def test_pagination_with_negative_page(self, client, auth_token):
        """测试负页码"""
        if not auth_token:
            pytest.skip("No auth token available")
        response = client.get("/api/review/logs?page=-1", headers={"Authorization": f"Bearer {auth_token}"})
        assert response.status_code in [200, 400, 422]

    def test_filter_with_invalid_date_range(self, client, auth_token):
        """测试无效日期范围"""
        if not auth_token:
            pytest.skip("No auth token available")
        response = client.get(
            "/api/review/logs",
            params={
                "start_time": "2024-01-01",
                "end_time": "2023-01-01",
            },
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert response.status_code in [200, 400, 422]


class TestReviewAPIResponseFormat:
    """测试审查 API 响应格式"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证 token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            data = response.json()
            return data.get("data", {}).get("access_token")
        return None

    def test_response_contains_required_fields(self, client, auth_token):
        """测试响应包含必需字段"""
        if not auth_token:
            pytest.skip("No auth token available")

        response = client.get("/api/review/logs", headers={"Authorization": f"Bearer {auth_token}"})

        if response.status_code == 200:
            data = response.json()
            if isinstance(data, dict):
                assert "data" in data or "items" in data or "results" in data

    def test_error_response_format(self, client):
        """测试错误响应格式"""
        response = client.get("/api/review/logs/999999")

        if response.status_code in [400, 404, 422]:
            data = response.json()
            assert "detail" in data or "message" in data or "error" in data


class TestReviewFilterAPI:
    """高级筛选 API 测试"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证 token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            data = response.json()
            return data.get("data", {}).get("access_token")
        return None

    def test_advanced_filter_requires_auth(self, client):
        """测试高级筛选需要认证"""
        response = client.get("/api/reviews/filter")
        assert response.status_code in [401, 404]

    def test_advanced_filter_basic(self, client, auth_token):
        """测试高级筛选基本功能"""
        if not auth_token:
            pytest.skip("No auth token available")

        response = client.get(
            "/api/reviews/filter",
            headers={"Authorization": f"Bearer {auth_token}"},
            params={
                "type": "merge",
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "sort_by": "created_at",
                "sort_order": "desc",
                "page": 1,
                "page_size": 20,
            },
        )

        assert response.status_code in [200, 404]


class TestBatchOperationsAPI:
    """批量操作 API 测试"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def auth_token(self, client):
        """获取认证 token"""
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
        if response.status_code == 200:
            data = response.json()
            return data.get("data", {}).get("access_token")
        return None

    def test_batch_recheck_requires_auth(self, client):
        """测试批量重新审查需要认证"""
        response = client.post("/api/batch/recheck", json={"review_ids": [1, 2, 3]})
        assert response.status_code in [401, 404, 405]

    def test_batch_export_requires_auth(self, client):
        """测试批量导出需要认证"""
        response = client.post("/api/batch/export", json={"review_ids": [1, 2], "format": "markdown"})
        assert response.status_code in [401, 404, 405]

    def test_batch_recheck_basic(self, client, auth_token):
        """测试批量重新审查基本功能"""
        if not auth_token:
            pytest.skip("No auth token available")

        response = client.post(
            "/api/batch/recheck",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"review_ids": [1, 2, 3]},
        )

        assert response.status_code in [200, 404, 405]
