"""
Webhook 处理蓝图

接收来自 GitLab/GitHub/Gitea 的 Webhook 事件
"""
from flask import Blueprint, request, jsonify
import json
import os

from src.gitlab.webhook_handler import slugify_url
from src.queue.worker import (
    handle_merge_request_event, handle_push_event,
    handle_github_pull_request_event, handle_github_push_event,
    handle_gitea_push_event, handle_gitea_pull_request_event
)
from src.utils.log import logger
from src.utils.queue import handle_queue
from src.utils.security import verify_webhook_signature, verify_webhook_token

bp = Blueprint('webhook', __name__)


@bp.route('/webhook/test', methods=['GET', 'POST'])
def test_webhook():
    """测试 webhook 端点是否可达"""
    logger.info('Webhook 测试端点被访问')
    logger.info(f'请求方法: {request.method}')
    logger.info(f'请求来源: {request.remote_addr}')
    logger.info(f'请求头: {dict(request.headers)}')
    return jsonify({
        "status": "success",
        "message": "Webhook 端点正常工作",
        "remote_addr": request.remote_addr,
        "timestamp": __import__('datetime').datetime.now().isoformat()
    })


@bp.route('/review/webhook', methods=['POST'])
def handle_webhook():
    # 记录请求头信息，用于调试
    logger.info('='*80)
    logger.info('收到 Webhook 请求')
    logger.info(f'请求来源: {request.remote_addr}')
    logger.info(f'Content-Type: {request.content_type}')
    # 不记录完整的请求头，避免泄露敏感信息
    logger.debug(f'请求头 keys: {list(request.headers.keys())}')

    # 获取请求的JSON数据
    # 尝试多种方式获取 JSON 数据
    data = None
    if request.is_json:
        data = request.get_json()
        logger.info(f'通过 is_json 解析数据成功')
    else:
        # 如果 Content-Type 不是 application/json，尝试直接解析
        try:
            if request.data:
                data = json.loads(request.data)
                logger.info('从 request.data 解析 JSON 成功')
        except Exception as e:
            logger.error(f'JSON 解析失败: {str(e)}')
            logger.error(f'Request data (前500字符): {request.data[:500] if request.data else "None"}')
            return jsonify({"error": f"Invalid JSON format: {str(e)}"}), 400

    if not data:
        logger.error('请求数据为空')
        return jsonify({"error": "Invalid JSON or empty data"}), 400

    # 判断 webhook 来源并验证签名
    # 注意：Gitea 为了兼容性会同时发送 X-GitHub-Event 和 X-Gitea-Event
    # 所以需要优先检查 X-Gitea-Event（如果存在，一定是 Gitea）
    github_event = request.headers.get('X-GitHub-Event')
    gitea_event = request.headers.get('X-Gitea-Event')

    logger.debug(f'GitHub event: {github_event}, Gitea event: {gitea_event}')

    # 优先识别 Gitea（因为 Gitea 会同时发送两种 header，但 GitHub 不会发送 Gitea header）
    if gitea_event:  # Gitea webhook（优先）
        # 验证 Gitea 签名
        signature = request.headers.get('X-Gitea-Signature')
        secret = os.getenv('GITEA_WEBHOOK_SECRET')

        if secret:
            if not signature:
                logger.warning('Gitea webhook 签名缺失，但配置了密钥')
                return jsonify({"error": "Missing signature"}), 401

            if not verify_webhook_signature(request.data, signature, secret):
                logger.warning('Gitea webhook 签名验证失败')
                return jsonify({"error": "Invalid signature"}), 401
            logger.info('Gitea webhook 签名验证成功')
        else:
            logger.warning('未配置 GITEA_WEBHOOK_SECRET，跳过签名验证（不安全）')

        return handle_gitea_webhook(gitea_event, data)

    elif github_event:  # GitHub webhook
        # 验证 GitHub 签名
        signature = request.headers.get('X-Hub-Signature-256')
        secret = os.getenv('GITHUB_WEBHOOK_SECRET')

        if secret:
            if not signature:
                logger.warning('GitHub webhook 签名缺失，但配置了密钥')
                return jsonify({"error": "Missing signature"}), 401

            if not verify_webhook_signature(request.data, signature, secret):
                logger.warning('GitHub webhook 签名验证失败')
                return jsonify({"error": "Invalid signature"}), 401
            logger.info('GitHub webhook 签名验证成功')
        else:
            logger.warning('未配置 GITHUB_WEBHOOK_SECRET，跳过签名验证（不安全）')

        return handle_github_webhook(github_event, data)

    else:  # GitLab webhook（默认）
        # 验证 GitLab Token
        token = request.headers.get('X-Gitlab-Token')
        expected_token = os.getenv('GITLAB_WEBHOOK_SECRET')

        if expected_token:
            if not token:
                logger.warning('GitLab webhook token 缺失，但配置了密钥')
                return jsonify({"error": "Missing token"}), 401

            if not verify_webhook_token(token, expected_token):
                logger.warning('GitLab webhook token 验证失败')
                return jsonify({"error": "Invalid token"}), 401
            logger.info('GitLab webhook token 验证成功')
        else:
            logger.warning('未配置 GITLAB_WEBHOOK_SECRET，跳过 token 验证（不安全）')

        return handle_gitlab_webhook(data)


def handle_github_webhook(event_type, data):
    # 获取GitHub配置 - 只从环境变量读取 Token
    github_token = os.getenv('GITHUB_ACCESS_TOKEN')
    if not github_token:
        logger.error('GitHub access token 未配置（环境变量 GITHUB_ACCESS_TOKEN）')
        return jsonify({'message': 'Missing GitHub access token'}), 400

    github_url = os.getenv('GITHUB_URL') or 'https://github.com'
    github_url_slug = slugify_url(github_url)

    # 打印整个payload数据
    logger.info(f'Received GitHub event: {event_type}')
    logger.info(f'Payload: {json.dumps(data)}')

    if event_type == "pull_request":
        # 使用handle_queue进行异步处理
        handle_queue(handle_github_pull_request_event, data, github_token, github_url, github_url_slug)
        # 立马返回响应
        return jsonify(
            {'message': f'GitHub request received(event_type={event_type}), will process asynchronously.'}), 200
    elif event_type == "push":
        # 使用handle_queue进行异步处理
        handle_queue(handle_github_push_event, data, github_token, github_url, github_url_slug)
        # 立马返回响应
        return jsonify(
            {'message': f'GitHub request received(event_type={event_type}), will process asynchronously.'}), 200
    else:
        error_message = f'Only pull_request and push events are supported for GitHub webhook, but received: {event_type}.'
        logger.error(error_message)
        return jsonify(error_message), 400


def handle_gitlab_webhook(data):
    object_kind = data.get("object_kind")

    # 优先从请求头获取，如果没有，则从环境变量获取，如果没有，则从推送事件中获取
    gitlab_url = os.getenv('GITLAB_URL') or request.headers.get('X-Gitlab-Instance')
    if not gitlab_url:
        repository = data.get('repository')
        if not repository:
            return jsonify({'message': 'Missing GitLab URL'}), 400
        homepage = repository.get("homepage")
        if not homepage:
            return jsonify({'message': 'Missing GitLab URL'}), 400
        try:
            from urllib.parse import urlparse
            parsed_url = urlparse(homepage)
            gitlab_url = f"{parsed_url.scheme}://{parsed_url.netloc}/"
        except Exception as e:
            return jsonify({"error": f"Failed to parse homepage URL: {str(e)}"}), 400

    # 只从环境变量获取 Token（移除从请求头读取）
    gitlab_token = os.getenv('GITLAB_ACCESS_TOKEN')
    # 如果gitlab_token为空，返回错误
    if not gitlab_token:
        logger.error('GitLab access token 未配置（环境变量 GITLAB_ACCESS_TOKEN）')
        return jsonify({'message': 'Missing GitLab access token'}), 400

    gitlab_url_slug = slugify_url(gitlab_url)

    # 打印整个payload数据，或根据需求进行处理
    logger.info(f'Received event: {object_kind}')
    logger.info(f'Payload: {json.dumps(data)}')

    # 处理Merge Request Hook
    if object_kind == "merge_request":
        # 创建一个新进程进行异步处理
        handle_queue(handle_merge_request_event, data, gitlab_token, gitlab_url, gitlab_url_slug)
        # 立马返回响应
        return jsonify(
            {'message': f'Request received(object_kind={object_kind}), will process asynchronously.'}), 200
    elif object_kind == "push":
        # 创建一个新进程进行异步处理
        handle_queue(handle_push_event, data, gitlab_token, gitlab_url, gitlab_url_slug)
        # 立马返回响应
        return jsonify(
            {'message': f'Request received(object_kind={object_kind}), will process asynchronously.'}), 200
    else:
        error_message = f'Only merge_request and push events are supported (both Webhook and System Hook), but received: {object_kind}.'
        logger.error(error_message)
        return jsonify(error_message), 400


def handle_gitea_webhook(event_type, data):
    logger.info(f'Processing Gitea webhook, event_type: {event_type}')

    # 获取 Gitea 配置 - 只从环境变量读取 Token
    gitea_token = os.getenv('GITEA_ACCESS_TOKEN')
    if not gitea_token:
        error_msg = 'Missing Gitea access token. Please set GITEA_ACCESS_TOKEN environment variable.'
        logger.error(error_msg)
        return jsonify({'message': error_msg}), 400

    # 获取 Gitea URL
    gitea_url = os.getenv('GITEA_URL') or request.headers.get('X-Gitea-Instance')
    if not gitea_url:
        # 从 payload 中提取
        repository = data.get('repository', {})
        logger.debug(f'Repository data: {repository}')
        if repository:
            html_url = repository.get('html_url', '')
            logger.debug(f'HTML URL from repository: {html_url}')
            if html_url:
                try:
                    from urllib.parse import urlparse
                    parsed_url = urlparse(html_url)
                    gitea_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                    logger.info(f'Extracted Gitea URL from payload: {gitea_url}')
                except Exception as e:
                    error_msg = f"Failed to parse repository URL: {str(e)}"
                    logger.error(error_msg)
                    return jsonify({"error": error_msg}), 400
        if not gitea_url:
            error_msg = 'Missing Gitea URL. Please set GITEA_URL environment variable, provide X-Gitea-Instance header, or ensure repository.html_url is present in payload.'
            logger.error(error_msg)
            logger.debug(f'Payload keys: {list(data.keys())}')
            return jsonify({'message': error_msg}), 400

    # URL Slug 用于队列隔离和日志标识
    gitea_url_slug = slugify_url(gitea_url)

    logger.info(f'Received Gitea event: {event_type}')
    logger.info(f'Gitea URL: {gitea_url}')
    logger.debug(f'Payload: {json.dumps(data, ensure_ascii=False)}')

    # Push 事件优先级更高，先处理 Push
    if event_type == "push":
        handle_queue(handle_gitea_push_event, data, gitea_token, gitea_url, gitea_url_slug)
        return jsonify(
            {'message': f'Gitea request received(event_type={event_type}), will process asynchronously.'}), 200
    elif event_type == "pull_request":
        # 只处理 opened 和 synchronize action
        action = data.get('action', '')
        logger.debug(f'Pull Request action: {action}')
        if action not in ['opened', 'synchronize']:
            logger.info(f"Gitea Pull Request event, action={action}, ignored.")
            return jsonify(
                {'message': f'Gitea Pull Request event with action={action} is ignored, only opened and synchronize are supported.'}), 200
        handle_queue(handle_gitea_pull_request_event, data, gitea_token, gitea_url, gitea_url_slug)
        return jsonify(
            {'message': f'Gitea request received(event_type={event_type}), will process asynchronously.'}), 200
    elif event_type == "issue_comment":
        # issue_comment 事件：当 Issue 或 PR 上添加评论时触发
        # 由于我们的系统会自动在 Issue 上添加评论，Gitea 会发送这个 webhook
        # 我们不需要处理这个事件，静默忽略即可
        logger.debug(f'Gitea issue_comment event received, ignored (auto-generated by our system).')
        return jsonify(
            {'message': f'Gitea issue_comment event received and ignored (auto-generated by review system).'}), 200
    else:
        error_message = f'Only pull_request, push, and issue_comment events are supported for Gitea webhook, but received: {event_type}.'
        logger.error(error_message)
        return jsonify(error_message), 400
