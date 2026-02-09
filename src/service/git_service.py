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
        self.url = project_info.get('url', '')
        self.repository_url = project_info.get('repository_url', '')
        self.default_branch = project_info.get('default_branch', 'main')
        self.ssl_verify = os.getenv('SSL_VERIFY', 'true').lower() == 'true'
        self.timeout = int(os.getenv('REQUEST_TIMEOUT', '30'))

    def get_token(self) -> str:
        """从环境变量获取 GitLab Access Token"""
        return os.getenv('GITLAB_ACCESS_TOKEN', '')

    def get_api_base_url(self) -> str:
        """从项目 URL 中提取 GitLab 实例地址"""
        parsed = urlparse(self.url)
        return f"{parsed.scheme}://{parsed.netloc}"

    def get_project_id(self) -> str:
        """获取项目 ID，优先使用 GitLab 数字 ID，否则使用 URL 编码的项目路径"""
        # 优先使用 GitLab 数字项目 ID（如果存在）
        if 'gitlab_project_id' in self.project_info and self.project_info['gitlab_project_id']:
            return str(self.project_info['gitlab_project_id'])

        # 否则从 URL 中提取项目路径并 URL 编码
        parsed = urlparse(self.url)
        project_path = parsed.path.strip('/').removesuffix('.git')
        import urllib.parse
        return urllib.parse.quote(project_path, safe='')

    def get_branches(self) -> list[dict]:
        """获取分支列表"""
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/branches")

        headers = {'Private-Token': self.get_token()}
        params = {'per_page': 100}

        try:
            response = requests.get(url, headers=headers, params=params,
                                  verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                branches = response.json()
                return [{'name': b['name'], 'commit': b['commit']['id']}
                       for b in branches]
            else:
                logger.error(f"获取 GitLab 分支失败: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"获取 GitLab 分支异常: {e}")
            return []

    def get_file_tree(self, branch: str, path: str = '') -> list[dict]:
        """获取文件树"""
        api_base = self.get_api_base_url()
        project_id = self.get_project_id()
        url = urljoin(api_base, f"/api/v4/projects/{project_id}/repository/tree")

        headers = {'Private-Token': self.get_token()}
        params = {
            'ref': branch,
            'path': path,
            'per_page': 100,
            'recursive': False  # 只获取当前目录
        }

        try:
            response = requests.get(url, headers=headers, params=params,
                                  verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                items = response.json()

                # 过滤只显示代码文件
                supported_extensions = os.getenv('SUPPORTED_EXTENSIONS', '.java,.py,.php,.js,.ts,.vue').split(',')

                return [
                    {
                        'name': item['name'],
                        'path': item['path'],
                        'type': item['type'],  # 'tree' or 'blob'
                        'size': item.get('size', 0)
                    }
                    for item in items
                    # 目录始终显示，文件根据扩展名过滤
                    if item['type'] == 'tree' or
                    any(item['name'].endswith(ext) for ext in supported_extensions)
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
        encoded_path = urllib.parse.quote(file_path, safe='')  # safe='' 确保所有特殊字符包括 / 都被编码
        url = urljoin(api_base,
                     f"/api/v4/projects/{project_id}/repository/files/{encoded_path}/raw")

        headers = {'Private-Token': self.get_token()}
        params = {'ref': branch}

        logger.info(f"正在获取文件: project_id={project_id}, branch={branch}, file_path='{file_path}'")
        logger.info(f"编码后路径: {encoded_path}")
        logger.info(f"请求URL: {url}?ref={branch}")

        try:
            response = requests.get(url, headers=headers, params=params,
                                  verify=self.ssl_verify, timeout=self.timeout)
            if response.status_code == 200:
                logger.info(f"✅ 成功获取文件: {file_path}, 大小={len(response.text)} 字符")
                return response.text
            elif response.status_code == 404:
                # 404 错误通常意味着文件路径不正确或文件不存在
                logger.error(f"❌ 文件不存在(404):\n"
                           f"  项目ID: {project_id}\n"
                           f"  分支: {branch}\n"
                           f"  文件路径: {file_path}\n"
                           f"  编码后路径: {encoded_path}\n"
                           f"  请求URL: {url}?ref={branch}\n"
                           f"  提示: 请确认该分支中是否存在此文件")
                return ''
            else:
                logger.error(f"❌ 获取文件失败({response.status_code}):\n"
                           f"  project_id={project_id}\n"
                           f"  branch={branch}\n"
                           f"  file_path='{file_path}'\n"
                           f"  response={response.text[:200]}")
                return ''
        except Exception as e:
            logger.error(f"❌ 获取文件异常: {e}\n"
                       f"  project_id={project_id}\n"
                       f"  branch={branch}\n"
                       f"  file_path='{file_path}'")
            return ''

    def get_commits(self, ref_name: str = None, since: str = None,
                    until: str = None, author: str = None,
                    per_page: int = 20) -> list[dict]:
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

        headers = {'Private-Token': self.get_token()}
        params = {'per_page': min(per_page, 100)}

        if ref_name:
            params['ref_name'] = ref_name
        if since:
            params['since'] = since
        if until:
            params['until'] = until
        if author:
            params['author'] = author

        logger.info(f"正在获取提交历史: project_id={project_id}, ref_name={ref_name}, "
                   f"author={author}, per_page={per_page}")

        try:
            response = requests.get(url, headers=headers, params=params,
                                  verify=self.ssl_verify, timeout=self.timeout)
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
