"""
Git 服务层 - 统一处理 GitLab API 调用（MVP 仅支持 GitLab）
"""

import os
from urllib.parse import urljoin, urlparse

import requests

from src.utils.log import logger


class GitLabPlatform:
    """GitLab 平台实现"""

    def __init__(self, project_info: dict):
        self.project_info = project_info
        self.url = project_info.get("url", "")
        self.repository_url = project_info.get("repository_url", "")
        self.default_branch = project_info.get("default_branch", "main")
        self.ssl_verify = os.getenv("SSL_VERIFY", "true").lower() == "true"
        self.timeout = int(os.getenv("REQUEST_TIMEOUT", "30"))

    def get_token(self) -> str:
        """从环境变量获取 GitLab Access Token"""
        return os.getenv("GITLAB_ACCESS_TOKEN", "")

    def get_api_base_url(self) -> str:
        """从项目 URL 中提取 GitLab 实例地址"""
        parsed = urlparse(self.url)
        return f"{parsed.scheme}://{parsed.netloc}"

    def get_project_id(self) -> str:
        """获取项目 ID，优先使用 GitLab 数字 ID，否则使用 URL 编码的项目路径"""
        # 优先使用 GitLab 数字项目 ID（如果存在）
        if "gitlab_project_id" in self.project_info and self.project_info["gitlab_project_id"]:
            return str(self.project_info["gitlab_project_id"])

        # 否则从 URL 中提取项目路径并 URL 编码
        parsed = urlparse(self.url)
        project_path = parsed.path.strip("/").removesuffix(".git")
        import urllib.parse

        return urllib.parse.quote(project_path, safe="")

    def get_branches(self) -> list[dict]:
        """获取分支列表"""
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/branches")

        headers = {"Private-Token": self.get_token()}
        params = {"per_page": 100}

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                branches = response.json()
                return [{"name": b["name"], "commit": b["commit"]["id"]} for b in branches]
            else:
                logger.error(f"获取 GitLab 分支失败: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"获取 GitLab 分支异常: {e}")
            return []

    def get_file_tree(self, branch: str, path: str = "") -> list[dict]:
        """获取文件树"""
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/tree")

        headers = {"Private-Token": self.get_token()}
        params = {
            "ref": branch,
            "path": path,
            "per_page": 100,
            "recursive": False,  # 只获取当前目录
        }

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                items = response.json()

                # 过滤只显示代码文件
                supported_extensions = os.getenv("SUPPORTED_EXTENSIONS", ".java,.py,.php,.js,.ts,.vue").split(",")

                return [
                    {
                        "name": item["name"],
                        "path": item["path"],
                        "type": item["type"],  # 'tree' or 'blob'
                        "size": item.get("size", 0),
                    }
                    for item in items
                    # 目录始终显示，文件根据扩展名过滤
                    if item["type"] == "tree" or any(item["name"].endswith(ext) for ext in supported_extensions)
                ]
            else:
                logger.error(f"获取 GitLab 文件树失败: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"获取 GitLab 文件树异常: {e}")
            return []

    def get_file_content(self, branch: str, file_path: str) -> str:
        """获取文件内容"""
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()

        # URL 编码文件路径（GitLab API 需要将所有 / 编码为 %2F）
        import urllib.parse

        encoded_path = urllib.parse.quote(file_path, safe="")  # safe='' 确保所有特殊字符包括 / 都被编码
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/files/{encoded_path}/raw")

        headers = {"Private-Token": self.get_token()}
        params = {"ref": branch}

        logger.info(f"正在获取文件: project_id={project_id}, branch={branch}, file_path='{file_path}'")
        logger.info(f"编码后路径: {encoded_path}")
        logger.info(f"请求URL: {url}?ref={branch}")

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                logger.info(f"✅ 成功获取文件: {file_path}, 大小={len(response.text)} 字符")
                return response.text
            elif response.status_code == 404:
                # 404 错误通常意味着文件路径不正确或文件不存在
                logger.error(
                    f"❌ 文件不存在(404):\n"
                    f"  项目ID: {project_id}\n"
                    f"  分支: {branch}\n"
                    f"  文件路径: {file_path}\n"
                    f"  编码后路径: {encoded_path}\n"
                    f"  请求URL: {url}?ref={branch}\n"
                    f"  提示: 请确认该分支中是否存在此文件"
                )
                return ""
            else:
                logger.error(
                    f"❌ 获取文件失败({response.status_code}):\n"
                    f"  project_id={project_id}\n"
                    f"  branch={branch}\n"
                    f"  file_path='{file_path}'\n"
                    f"  response={response.text[:200]}"
                )
                return ""
        except Exception as e:
            logger.error(
                f"❌ 获取文件异常: {e}\n  project_id={project_id}\n  branch={branch}\n  file_path='{file_path}'"
            )
            return ""

    def get_commits(
        self, ref_name: str = None, since: str = None, until: str = None, author: str = None, per_page: int = 20
    ) -> list[dict]:
        """获取提交历史列表

        Args:
            ref_name: 分支名称或标签
            since: 起始时间戳（Unix timestamp）
            until: 结束时间戳（Unix timestamp）
            author: 按作者筛选
            per_page: 返回数量

        Returns:
            List[Dict]: 提交列表
        """
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/commits")

        headers = {"Private-Token": self.get_token()}
        params = {"per_page": min(per_page, 100)}

        if ref_name:
            params["ref_name"] = ref_name
        if since:
            params["since"] = since
        if until:
            params["until"] = until
        if author:
            params["author"] = author

        logger.info(
            f"正在获取提交历史: project_id={project_id}, ref_name={ref_name}, author={author}, per_page={per_page}"
        )

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                commits = response.json()
                logger.info(f"✅ 成功获取提交历史: {len(commits)} 条记录")
                return commits
            else:
                logger.error(f"❌ 获取提交历史失败({response.status_code}): {response.text[:200]}")
                return []
        except Exception as e:
            logger.error(f"❌ 获取提交历史异常: {e}")
            return []

    def get_commit_diff(self, commit_sha: str) -> dict:
        """获取单个提交的详细代码变更（diff）

        Args:
            commit_sha: 提交的 SHA 值

        Returns:
            Dict: 包含提交信息和 diff 的字典
                {
                    'id': str,           # 提交 SHA
                    'short_id': str,     # 短 SHA
                    'title': str,        # 提交标题
                    'message': str,      # 提交消息
                    'author_name': str,  # 作者
                    'created_at': str,   # 创建时间
                    'web_url': str,      # Web URL
                    'diffs': list[dict]  # 文件变更列表
                }
        """
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()

        # 1. 先获取提交基本信息
        commit_url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/commits/{commit_sha}")
        headers = {"Private-Token": self.get_token()}

        logger.info(f"正在获取提交信息: project_id={project_id}, commit_sha={commit_sha}")

        try:
            response = requests.get(commit_url, headers=headers, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code != 200:
                logger.error(f"❌ 获取提交信息失败({response.status_code}): {response.text[:200]}")
                return {}

            commit_data = response.json()

            # 提取关键信息
            result = {
                "id": commit_data.get("id"),
                "short_id": commit_data.get("short_id"),
                "title": commit_data.get("title"),
                "message": commit_data.get("message"),
                "author_name": commit_data.get("author_name"),
                "created_at": commit_data.get("created_at"),
                "web_url": commit_data.get("web_url"),
                "stats": commit_data.get("stats", {}),
            }

            parent_ids = commit_data.get("parent_ids", [])
            is_merge = len(parent_ids) > 1
            result["is_merge"] = is_merge

            # 2. 使用专门的 diff 端点获取 diff
            diff_url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/commits/{commit_sha}/diff")
            logger.info(f"正在获取提交 diff: {diff_url}")

            diff_response = requests.get(diff_url, headers=headers, verify=self.ssl_verify, timeout=self.timeout)

            if diff_response.status_code == 200:
                diffs_data = diff_response.json()
                logger.info(
                    f"✅ 成功获取提交 diff: {commit_sha}, diffs 数量: {len(diffs_data) if isinstance(diffs_data, list) else 0}"
                )

                # 处理 diffs
                formatted_diffs = []
                if isinstance(diffs_data, list):
                    for diff in diffs_data:
                        formatted_diffs.append(
                            {
                                "old_path": diff.get("old_path"),
                                "new_path": diff.get("new_path"),
                                "new_file": diff.get("new_file", False),
                                "renamed_file": diff.get("renamed_file", False),
                                "deleted_file": diff.get("deleted_file", False),
                                "diff": diff.get("diff", ""),
                            }
                        )
                result["diffs"] = formatted_diffs
                return result
            else:
                logger.error(f"❌ 获取提交 diff 失败({diff_response.status_code}): {diff_response.text[:200]}")
                # 即使 diff 获取失败，也返回基本信息
                result["diffs"] = []
                return result

        except Exception as e:
            logger.error(f"❌ 获取提交 diff 异常: {e}")
            return {}

    def compare(self, from_ref: str, to_ref: str) -> dict:
        """比较两个分支/提交之间的差异

        Args:
            from_ref: 源分支/提交（如 "main", "dev", "abc123"）
            to_ref: 目标分支/提交（如 "dev", "feature/xxx", "def456"）

        Returns:
            Dict: 比较结果
                {
                    'diff': list[dict],   # 文件变更列表
                    'commits': list[dict], # 提交列表
                    'compare_same_ref': bool,
                    'compare_timeout': bool,
                }
        """
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/compare")

        headers = {"Private-Token": self.get_token()}
        params = {"from": from_ref, "to": to_ref}

        logger.info(f"正在比较分支: project_id={project_id}, from={from_ref}, to={to_ref}")

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                compare_data = response.json()
                logger.info(f"✅ 成功比较分支: {from_ref} -> {to_ref}")

                return {
                    "diff": compare_data.get("diff", []),
                    "commits": compare_data.get("commits", []),
                    "compare_same_ref": compare_data.get("compare_same_ref", False),
                    "compare_timeout": compare_data.get("compare_timeout", False),
                }
            else:
                logger.error(f"❌ 比较分支失败({response.status_code}): {response.text[:200]}")
                return {}
        except Exception as e:
            logger.error(f"❌ 比较分支异常: {e}")
            return {}

    def search_files(self, branch: str, query: str, per_page: int = 20) -> list[dict]:
        """在项目中搜索文件（按文件名搜索）

        Args:
            branch: 分支名称
            query: 搜索关键词（文件名）
            per_page: 返回数量

        Returns:
            List[Dict]: 匹配的文件列表
        """
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/files")

        headers = {"Private-Token": self.get_token()}
        params = {"ref": branch, "search": query, "per_page": min(per_page, 100)}

        logger.info(f"正在搜索文件: project_id={project_id}, branch={branch}, query={query}")

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                files = response.json()
                logger.info(f"✅ 成功搜索文件: {len(files)} 个结果")
                return files
            else:
                logger.error(f"❌ 搜索文件失败({response.status_code}): {response.text[:200]}")
                return []
        except Exception as e:
            logger.error(f"❌ 搜索文件异常: {e}")
            return []

    def search_code(self, branch: str, query: str, per_page: int = 20) -> list[dict]:
        """在代码内容中搜索（GitLab Premium 功能）

        Args:
            branch: 分支名称
            query: 搜索关键词（代码内容）
            per_page: 返回数量

        Returns:
            List[Dict]: 搜索结果列表
        """
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/search")

        headers = {"Private-Token": self.get_token()}
        params = {"scope": "blobs", "search": query, "ref": branch, "per_page": min(per_page, 100)}

        logger.info(f"正在搜索代码: project_id={project_id}, branch={branch}, query={query}")

        try:
            response = requests.get(url, headers=headers, params=params, verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                results = response.json()
                logger.info(f"✅ 成功搜索代码: {len(results)} 个结果")
                return results
            elif response.status_code == 403:
                # GitLab Premium 功能，免费版不支持
                logger.warning(f"⚠️ 代码搜索功能需要 GitLab Premium")
                return []
            else:
                logger.error(f"❌ 搜索代码失败({response.status_code}): {response.text[:200]}")
                return []
        except Exception as e:
            logger.error(f"❌ 搜索代码异常: {e}")
            return []
