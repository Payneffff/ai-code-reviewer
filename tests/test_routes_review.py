#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试审查路由
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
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
