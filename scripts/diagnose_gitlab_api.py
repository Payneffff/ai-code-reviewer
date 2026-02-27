#!/usr/bin/env python3
"""
GitLab API 诊断工具
Diagnose GitLab API Issues
"""
import os
import sys
from urllib.parse import urljoin, urlparse

import requests

from src.utils.log import logger


class GitLabAPIDiagnostic:
    """GitLab API 诊断工具"""

    def __init__(self, project_url: str):
        self.project_url = project_url
        self.token = os.getenv("GITLAB_ACCESS_TOKEN", "")
        self.ssl_verify = os.getenv("SSL_VERIFY", "true").lower() == "true"
        self.timeout = int(os.getenv("REQUEST_TIMEOUT", "30"))
        self.api_base = f"{urlparse(project_url).scheme}://{urlparse(project_url).netloc}"

        # 从 URL 提取项目路径
        parsed = urlparse(project_url)
        self.project_path = parsed.path.strip("/").removesuffix(".git")
        import urllib.parse

        self.encoded_project_path = urllib.parse.quote(self.project_path, safe="")

    def test_api_access(self):
        """测试 API 访问"""
        print("=" * 60)
        print("测试 1: API 基本访问")
        print("=" * 60)

        url = f"{self.api_base}/api/v4/version"
        headers = {"Private-Token": self.token}

        try:
            response = requests.get(url, headers=headers, verify=self.ssl_verify, timeout=self.timeout)
            print(f"状态码: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ GitLab 版本: {response.json().get('version', 'Unknown')}")
                return True
            else:
                print(f"❌ 响应: {response.text[:200]}")
                return False
        except Exception as e:
            print(f"❌ 异常: {e}")
            return False

    def find_project_id(self):
        """查找项目数字 ID"""
        print("\n" + "=" * 60)
        print("测试 2: 查找项目数字 ID")
        print("=" * 60)

        # 尝试通过搜索查找项目
        url = f"{self.api_base}/api/v4/projects"
        headers = {"Private-Token": self.token}
        params = {"search": self.project_path.split("/")[-1], "per_page": 20}

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                projects = response.json()
                print(f"找到 {len(projects)} 个匹配项目")

                for p in projects:
                    path_with_namespace = p.get("path_with_namespace", "")
                    if path_with_namespace.replace("/", "%2F") == self.encoded_project_path or path_with_namespace == self.project_path:
                        project_id = p.get("id")
                        print(f"✅ 找到匹配项目!")
                        print(f"   ID: {project_id}")
                        print(f"   Path: {path_with_namespace}")
                        return project_id

                print("未找到精确匹配的项目，显示前几个结果:")
                for p in projects[:5]:
                    print(f"   - ID {p.get('id')}: {p.get('path_with_namespace')}")
            else:
                print(f"❌ 响应: {response.text[:200]}")

        except Exception as e:
            print(f"❌ 异常: {e}")

        return None

    def test_commit_api(self, commit_sha: str, use_numeric_id: bool = False):
        """测试提交 API"""
        print("\n" + "=" * 60)
        print(f"测试 3: 提交 API (commit={commit_sha[:8]}, use_numeric_id={use_numeric_id})")
        print("=" * 60)

        project_id = str(use_numeric_id) if use_numeric_id else self.encoded_project_path
        url = f"{self.api_base}/api/v4/projects/{project_id}/repository/commits/{commit_sha}"
        headers = {"Private-Token": self.token}

        # 测试不带 diff
        print(f"请求 URL: {url}")
        try:
            response = requests.get(url, headers=headers, verify=self.ssl_verify, timeout=self.timeout)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                print(f"✅ 提交信息:")
                print(f"   标题: {data.get('title', 'N/A')}")
                print(f"   作者: {data.get('author_name', 'N/A')}")
                print(f"   Stats: {data.get('stats', {})}")
                print(f"   Parent IDs 数量: {len(data.get('parent_ids', []))}")
                print(f"   响应 keys: {list(data.keys())}")
                print(f"   包含 diffs: {'diffs' in data}")
                if 'diffs' in data:
                    print(f"   Diffs 数量: {len(data.get('diffs', []))}")
                return True
            else:
                print(f"❌ 响应: {response.text[:200]}")
                return False

        except Exception as e:
            print(f"❌ 异常: {e}")
            return False

    def test_commit_api_with_diff(self, commit_sha: str, use_numeric_id: bool = False):
        """测试提交 API (带 diff 参数)"""
        print("\n" + "=" * 60)
        print(f"测试 4: 提交 API 带 diff 参数 (use_numeric_id={use_numeric_id})")
        print("=" * 60)

        project_id = str(use_numeric_id) if use_numeric_id else self.encoded_project_path
        url = f"{self.api_base}/api/v4/projects/{project_id}/repository/commits/{commit_sha}"
        headers = {"Private-Token": self.token}
        params = {"with_diff": True}

        print(f"请求 URL: {url}?with_diff=true")
        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                print(f"✅ 提交信息:")
                print(f"   标题: {data.get('title', 'N/A')}")
                print(f"   Stats: {data.get('stats', {})}")
                print(f"   响应 keys: {list(data.keys())}")

                diffs = data.get("diffs", [])
                print(f"   包含 diffs: {'diffs' in data}")
                print(f"   Diffs 数量: {len(diffs)}")

                if diffs:
                    print(f"\n   前 3 个文件变更:")
                    for i, diff in enumerate(diffs[:3], 1):
                        new_path = diff.get("new_path", "")
                        old_path = diff.get("old_path", "")
                        print(f"     {i}. {new_path}")
                        diff_content = diff.get("diff", "")
                        preview = diff_content[:100] + "..." if len(diff_content) > 100 else diff_content
                        if preview:
                            print(f"        {preview}")
                else:
                    print("\n   ⚠️ 没有返回 diffs 数据")
                    print(f"   可能原因:")
                    print(f"   - 这是一个二进制文件提交")
                    print(f"   - GitLab 对大文件不返回完整 diff")
                    print(f"   - 特殊提交类型（如 merge commit）")

                return len(diffs) > 0
            else:
                print(f"❌ 响应: {response.text[:200]}")
                return False

        except Exception as e:
            print(f"❌ 异常: {e}")
            return False

    def run_all_tests(self, commit_sha: str):
        """运行所有测试"""
        print(f"\n{'='*60}")
        print(f"GitLab API 诊断")
        print(f"项目: {self.project_url}")
        print(f"提交: {commit_sha}")
        print(f"{'='*60}\n")

        # 测试 1: API 访问
        if not self.test_api_access():
            print("\n❌ GitLab API 不可访问，请检查:")
            print("   - GITLAB_URL 是否正确")
            print("   - GITLAB_ACCESS_TOKEN 是否有效")
            print("   - 网络连接是否正常")
            return

        # 测试 2: 查找项目 ID
        numeric_id = self.find_project_id()

        # 测试 3-4: 使用路径编码测试
        print("\n" + "📌 " + "=" * 58)
        print("使用 URL 编码路径测试")
        print("📌 " + "=" * 58)
        self.test_commit_api(commit_sha, use_numeric_id=False)
        self.test_commit_api_with_diff(commit_sha, use_numeric_id=False)

        # 测试 5-6: 使用数字 ID 测试
        if numeric_id:
            print("\n" + "📌 " + "=" * 58)
            print(f"使用数字 ID ({numeric_id}) 测试")
            print("📌 " + "=" * 58)
            self.test_commit_api(commit_sha, use_numeric_id=numeric_id)
            self.test_commit_api_with_diff(commit_sha, use_numeric_id=numeric_id)

            print("\n" + "=" * 60)
            print("建议修复:")
            print("=" * 60)
            print(f"请在数据库中执行:")
            print(f"UPDATE projects SET gitlab_project_id = {numeric_id} WHERE id = 1;")

        print("\n" + "=" * 60)
        print("诊断完成")
        print("=" * 60)


def main():
    """主函数"""
    if len(sys.argv) < 3:
        print("用法: python diagnose_gitlab_api.py <project_url> <commit_sha>")
        print("示例: python diagnose_gitlab_api.py http://192.168.10.10:3380/portal/portal-mms-biz 12383402f02922f0e8ee0020cfaa96453ebcc0df")
        sys.exit(1)

    project_url = sys.argv[1]
    commit_sha = sys.argv[2]

    diagnostic = GitLabAPIDiagnostic(project_url)
    diagnostic.run_all_tests(commit_sha)


if __name__ == "__main__":
    main()
