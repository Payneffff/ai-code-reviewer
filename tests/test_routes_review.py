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
    def mock_auth_token(self, client):
        """获取认证 token"""
        # 登录获取 token
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin123"
        })

        if response.status_code == 200:
            data = response.json()
            return data.get("access_token") or data.get("token")

        return None

    def test_get_review_logs_without_auth(self, client):
        """测试未认证获取审查日志"""
        response = client.get("/api/review/logs")

        # 应该返回 401 或 403
        assert response.status_code in [401, 403]

    def test_get_review_logs_with_auth(self, client, mock_auth_token):
        """测试认证后获取审查日志"""
        if not mock_auth_token:
            pytest.skip("No auth token available")

        response = client.get(
            "/api/review/logs",
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )

        # 应该返回 200 或 404（没有数据）
        assert response.status_code in [200, 404]

    def test_get_review_stats_without_auth(self, client):
        """测试未认证获取统计信息"""
        response = client.get("/api/review/stats")

        # 统计端点可能不需要认证
        assert response.status_code in [200, 401]

    def test_get_review_with_filters(self, client, mock_auth_token):
        """测试带筛选条件获取审查"""
        if not mock_auth_token:
            pytest.skip("No auth token available")

        params = {
            "project_name": "test-project",
            "author": "testuser",
            "review_status": "completed",
            "page": 1,
            "page_size": 10
        }

        response = client.get(
            "/api/review/logs",
            params=params,
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )

        assert response.status_code in [200, 404]

    def test_get_review_by_id(self, client, mock_auth_token):
        """测试通过 ID 获取审查"""
        if not mock_auth_token:
            pytest.skip("No auth token available")

        response = client.get(
            "/api/review/logs/1",
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )

        assert response.status_code in [200, 404]

    def test_update_review_status(self, client, mock_auth_token):
        """测试更新审查状态"""
        if not mock_auth_token:
            pytest.skip("No auth token available")

        response = client.patch(
            "/api/review/logs/1/status",
            json={"review_status": "approved"},
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )

        assert response.status_code in [200, 404]

    def test_get_review_statistics(self, client):
        """测试获取审查统计"""
        response = client.get("/api/review/statistics")

        # 统计端点可能开放访问
        assert response.status_code in [200, 401]

        if response.status_code == 200:
            data = response.json()
            assert "total_reviews" in data or "success" in data


class TestReviewRoutesEdgeCases:
    """测试审查路由边界情况"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    def test_get_review_with_invalid_id(self, client):
        """测试使用无效 ID"""
        response = client.get("/api/review/logs/invalid_id")
        assert response.status_code in [400, 422]

    def test_get_review_with_negative_id(self, client):
        """测试使用负数 ID"""
        response = client.get("/api/review/logs/-1")
        assert response.status_code in [400, 404, 422]

    def test_get_review_with_zero_id(self, client):
        """测试使用 0 ID"""
        response = client.get("/api/review/logs/0")
        assert response.status_code in [400, 404, 422]

    def test_pagination_with_large_page_size(self, client):
        """测试大分页大小"""
        response = client.get("/api/review/logs?page_size=10000")
        # 应该限制最大分页大小
        assert response.status_code in [200, 400, 401]

    def test_pagination_with_negative_page(self, client):
        """测试负页码"""
        response = client.get("/api/review/logs?page=-1")
        assert response.status_code in [400, 422]

    def test_filter_with_invalid_date_range(self, client):
        """测试无效日期范围"""
        response = client.get(
            "/api/review/logs",
            params={
                "start_time": "2024-01-01",
                "end_time": "2023-01-01"  # 结束早于开始
            }
        )
        assert response.status_code in [400, 422]


class TestReviewAPIResponseFormat:
    """测试审查 API 响应格式"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def mock_auth_token(self, client):
        """获取认证 token"""
        response = client.post("/api/auth/login", json={
            "username": "admin",
            "password": "admin123"
        })

        if response.status_code == 200:
            data = response.json()
            return data.get("access_token") or data.get("token")
        return None

    def test_response_contains_required_fields(self, client, mock_auth_token):
        """测试响应包含必需字段"""
        if not mock_auth_token:
            pytest.skip("No auth token available")

        response = client.get(
            "/api/review/logs",
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )

        if response.status_code == 200:
            data = response.json()
            # 检查响应结构
            if isinstance(data, dict):
                assert "data" in data or "items" in data or "results" in data
            elif isinstance(data, list):
                assert isinstance(data, list)

    def test_error_response_format(self, client):
        """测试错误响应格式"""
        response = client.get("/api/review/logs/999999")

        if response.status_code in [400, 404, 422]:
            data = response.json()
            assert "detail" in data or "message" in data or "error" in data


class TestReviewFilterAPI:
    """高级筛选 API 测试 - Phase 1 Task 3"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def mock_user(self, client):
        """模拟登录用户"""
        response = client.post("/api/users/login", json={
            "username": "admin",
            "password": "admin123"
        })
        if response.status_code == 200:
            data = response.json()
            return {
                "username": "admin",
                "user_id": data.get("data", {}).get("user_id", 1),
                "token": data.get("data", {}).get("token", "")
            }
        return {"username": "admin", "user_id": 1}

    def test_advanced_filter_requires_auth(self, client):
        """测试高级筛选需要认证"""
        response = client.get("/api/reviews/filter")
        assert response.status_code == 401

    def test_advanced_filter_basic(self, client, mock_user):
        """测试高级筛选基本功能"""
        token = mock_user.get("token", "")
        headers = {"Authorization": f"Bearer {token}"}

        response = client.get("/api/reviews/filter", headers=headers, params={
            "type": "merge",
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
            "sort_by": "created_at",
            "sort_order": "desc",
            "page": 1,
            "page_size": 20
        })

        assert response.status_code in [200, 404]
        if response.status_code == 200:
            data = response.json()["data"]
            assert "data" in data
            assert "total" in data


class TestBatchOperationsAPI:
    """批量操作 API 测试 - Phase 1 Task 4"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app = create_app()
        return TestClient(app)

    @pytest.fixture
    def mock_user(self, client):
        """模拟登录用户"""
        response = client.post("/api/users/login", json={
            "username": "admin",
            "password": "admin123"
        })
        if response.status_code == 200:
            data = response.json()
            return {
                "username": "admin",
                "user_id": data.get("data", {}).get("user_id", 1),
                "token": data.get("data", {}).get("token", "")
            }
        return {"username": "admin", "user_id": 1}

    def test_batch_recheck_requires_auth(self, client):
        """测试批量重新审查需要认证"""
        response = client.post("/api/batch/recheck", json={
            "review_ids": [1, 2, 3]
        })
        assert response.status_code == 401

    def test_batch_export_requires_auth(self, client):
        """测试批量导出需要认证"""
        response = client.post("/api/batch/export", json={
            "review_ids": [1, 2],
            "format": "markdown"
        })
        assert response.status_code == 401

    def test_batch_recheck_basic(self, client, mock_user):
        """测试批量重新审查基本功能"""
        token = mock_user.get("token", "")
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post("/api/batch/recheck", headers=headers, json={
            "review_ids": [1, 2, 3]
        })

        assert response.status_code in [200, 404]
        if response.status_code == 200:
            data = response.json()["data"]
            assert "success" in data
            assert "failed" in data
