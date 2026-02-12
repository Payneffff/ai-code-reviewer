"""
Webhook 处理路由

接收来自 GitLab/GitHub/Gitea 的 Webhook 事件
"""
import json
import os
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from src.gitlab.webhook_handler import slugify_url
from src.queue.worker import (
    handle_gitea_pull_request_event,
    handle_gitea_push_event,
    handle_github_pull_request_event,
    handle_github_push_event,
    handle_merge_request_event,
    handle_push_event,
)
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    AuthenticationError,
    GitPlatformError,
)
from src.utils.log import logger
from src.utils.queue import handle_queue
from src.utils.security import verify_webhook_signature, verify_webhook_token

router = APIRouter()


# ==================== 请求/响应模型 ====================

class TestWebhookResponse(BaseModel):
    """Webhook 测试响应模型"""
    status: str = "success"
    message: str
    remote_addr: str
    timestamp: str


# ==================== API 路由 ====================

@router.get("/webhook/test", include_in_schema=False)
@router.post("/webhook/test", include_in_schema=False, summary="测试 Webhook 端点")
async def test_webhook(request: Request) -> dict:
    """测试 webhook 端点是否可达"""
    from src.utils.api_response import AppResponseModel

    logger.info('Webhook 测试端点被访问')
    logger.info(f'请求方法: {request.method}')
    logger.info(f'请求来源: {request.client.host}')
    logger.info(f'请求头: {dict(request.headers)}')
    return AppResponseModel.success({
        "message": "Webhook 端点正常工作",
        "remote_addr": request.client.host,
        "timestamp": datetime.now().isoformat()
    }, "测试成功")


@router.post("/review/webhook", include_in_schema=False, summary="处理 Webhook 事件")
async def handle_webhook(request: Request) -> dict[str, str]:
    """处理来自 GitLab/GitHub/Gitea 的 Webhook 事件"""
    # 记录请求头信息，用于调试
    logger.info('='*80)
    logger.info('收到 Webhook 请求')
    logger.info(f'请求来源: {request.client.host}')
    logger.info(f'Content-Type: {request.headers.get("content-type")}')
    logger.debug(f'请求头 keys: {list(request.headers.keys())}')

    # 获取请求的JSON数据
    try:
        # 尝试多种方式获取 JSON 数据
        content_type = request.headers.get("content-type", "")

        if "application/json" in content_type:
            data = await request.json()
            logger.info('通过 request.json() 解析数据成功')
        else:
            # 如果 Content-Type 不是 application/json，尝试直接解析
            body = await request.body()
            if body:
                data = json.loads(body)
                logger.info('从 request.body() 解析 JSON 成功')
            else:
                logger.error('请求数据为空')
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid JSON or empty data"
                )
    except json.JSONDecodeError as e:
        logger.error(f'JSON 解析失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON format: {str(e)}"
        )
    except (AuthenticationError, GitPlatformError) as e:
        raise handle_exception(e, "处理 Webhook")
    except Exception as e:
        logger.error(f'解析请求数据失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid request data"
        )

    if not data:
        logger.error('请求数据为空')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON or empty data"
        )

    # 判断 webhook 来源并验证签名
    github_event = request.headers.get('X-GitHub-Event')
    gitea_event = request.headers.get('X-Gitea-Event')

    logger.debug(f'GitHub event: {github_event}, Gitea event: {gitea_event}')

    # 优先识别 Gitea
    if gitea_event:
        return await handle_gitea_webhook(gitea_event, data, request)

    elif github_event:
        return await handle_github_webhook(github_event, data, request)

    else:  # GitLab webhook（默认）
        return await handle_gitlab_webhook(data, request)


async def handle_github_webhook(event_type: str, data: dict, request: Request) -> dict[str, str]:
    """处理 GitHub Webhook 事件

    Args:
        event_type: 事件类型
        data: 事件数据
        request: 请求对象

    Returns:
        处理结果消息

    Raises:
        HTTPException: 处理失败时抛出
    """
    """处理 GitHub Webhook"""
    github_token = os.getenv('GITHUB_ACCESS_TOKEN')
    if not github_token:
        logger.error('GitHub access token 未配置（环境变量 GITHUB_ACCESS_TOKEN）')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Missing GitHub access token'
        )

    github_url = os.getenv('GITHUB_URL') or 'https://github.com'
    github_url_slug = slugify_url(github_url)

    # 验证签名
    signature = request.headers.get('X-Hub-Signature-256')
    secret = os.getenv('GITHUB_WEBHOOK_SECRET')

    if secret:
        if not signature:
            logger.warning('GitHub webhook 签名缺失，但配置了密钥')
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing signature"
            )

        body = await request.body()
        if not verify_webhook_signature(body, signature, secret):
            logger.warning('GitHub webhook 签名验证失败')
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature"
            )
        logger.info('GitHub webhook 签名验证成功')
    else:
        logger.warning('未配置 GITHUB_WEBHOOK_SECRET，跳过签名验证（不安全）')

    logger.info(f'Received GitHub event: {event_type}')
    logger.info(f'Payload: {json.dumps(data)}')

    if event_type == "pull_request":
        handle_queue(handle_github_pull_request_event, data, github_token, github_url, github_url_slug)
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, f'GitHub request received(event_type={event_type}), will process asynchronously.')
    elif event_type == "push":
        handle_queue(handle_github_push_event, data, github_token, github_url, github_url_slug)
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, f'GitHub request received(event_type={event_type}), will process asynchronously.')
    else:
        error_message = f'Only pull_request and push events are supported for GitHub webhook, but received: {event_type}.'
        logger.error(error_message)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )


async def handle_gitlab_webhook(data: dict, request: Request) -> dict[str, str]:
    """处理 GitLab Webhook 事件

    Args:
        data: 事件数据
        request: 请求对象

    Returns:
        处理结果消息

    Raises:
        HTTPException: 处理失败时抛出
    """
    """处理 GitLab Webhook"""
    object_kind = data.get("object_kind")

    # 获取 GitLab URL
    gitlab_url = os.getenv('GITLAB_URL') or request.headers.get('X-Gitlab-Instance')
    if not gitlab_url:
        repository = data.get('repository')
        if not repository:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Missing GitLab URL'
            )
        homepage = repository.get("homepage")
        if not homepage:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Missing GitLab URL'
            )
        try:
            from urllib.parse import urlparse
            parsed_url = urlparse(homepage)
            gitlab_url = f"{parsed_url.scheme}://{parsed_url.netloc}/"
        except (ValueError, Exception) as e:
            logger.error(f"解析 GitLab URL 失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to parse homepage URL: {str(e)}"
            )

    # 验证 Token
    token = request.headers.get('X-Gitlab-Token')
    expected_token = os.getenv('GITLAB_WEBHOOK_SECRET')

    if expected_token:
        if not token:
            logger.warning('GitLab webhook token 缺失，但配置了密钥')
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing token"
            )

        if not verify_webhook_token(token, expected_token):
            logger.warning('GitLab webhook token 验证失败')
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        logger.info('GitLab webhook token 验证成功')
    else:
        logger.warning('未配置 GITLAB_WEBHOOK_SECRET，跳过 token 验证（不安全）')

    gitlab_token = os.getenv('GITLAB_ACCESS_TOKEN')
    if not gitlab_token:
        logger.error('GitLab access token 未配置（环境变量 GITLAB_ACCESS_TOKEN）')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Missing GitLab access token'
        )

    gitlab_url_slug = slugify_url(gitlab_url)

    logger.info(f'Received event: {object_kind}')
    logger.info(f'Payload: {json.dumps(data)}')

    if object_kind == "merge_request":
        handle_queue(handle_merge_request_event, data, gitlab_token, gitlab_url, gitlab_url_slug)
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, f'Request received(object_kind={object_kind}), will process asynchronously.')
    elif object_kind == "push":
        handle_queue(handle_push_event, data, gitlab_token, gitlab_url, gitlab_url_slug)
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, f'Request received(object_kind={object_kind}), will process asynchronously.')
    else:
        error_message = f'Only merge_request and push events are supported, but received: {object_kind}.'
        logger.error(error_message)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )


async def handle_gitea_webhook(event_type: str, data: dict, request: Request) -> dict[str, str]:
    """处理 Gitea Webhook 事件

    Args:
        event_type: 事件类型
        data: 事件数据
        request: 请求对象

    Returns:
        处理结果消息

    Raises:
        HTTPException: 处理失败时抛出
    """
    logger.info(f'Processing Gitea webhook, event_type: {event_type}')

    gitea_token = os.getenv('GITEA_ACCESS_TOKEN')
    if not gitea_token:
        error_msg = 'Missing Gitea access token. Please set GITEA_ACCESS_TOKEN environment variable.'
        logger.error(error_msg)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )

    # 获取 Gitea URL
    gitea_url = os.getenv('GITEA_URL') or request.headers.get('X-Gitea-Instance')
    if not gitea_url:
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
                except (ValueError, Exception) as e:
                    error_msg = f"Failed to parse repository URL: {str(e)}"
                    logger.error(error_msg)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=error_msg
                    )
        if not gitea_url:
            error_msg = 'Missing Gitea URL. Please set GITEA_URL environment variable.'
            logger.error(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )

    # 验证签名
    signature = request.headers.get('X-Gitea-Signature')
    secret = os.getenv('GITEA_WEBHOOK_SECRET')

    if secret:
        if not signature:
            logger.warning('Gitea webhook 签名缺失，但配置了密钥')
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing signature"
            )

        body = await request.body()
        if not verify_webhook_signature(body, signature, secret):
            logger.warning('Gitea webhook 签名验证失败')
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature"
            )
        logger.info('Gitea webhook 签名验证成功')
    else:
        logger.warning('未配置 GITEA_WEBHOOK_SECRET，跳过签名验证（不安全）')

    gitea_url_slug = slugify_url(gitea_url)

    logger.info(f'Received Gitea event: {event_type}')
    logger.info(f'Gitea URL: {gitea_url}')
    logger.debug(f'Payload: {json.dumps(data, ensure_ascii=False)}')

    if event_type == "push":
        handle_queue(handle_gitea_push_event, data, gitea_token, gitea_url, gitea_url_slug)
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, f'Gitea request received(event_type={event_type}), will process asynchronously.')
    elif event_type == "pull_request":
        action = data.get('action', '')
        logger.debug(f'Pull Request action: {action}')
        if action not in ['opened', 'synchronize']:
            logger.info(f"Gitea Pull Request event, action={action}, ignored.")
            from src.utils.api_response import AppResponseModel
            return AppResponseModel.success(None, f'Gitea Pull Request event with action={action} is ignored.')
        handle_queue(handle_gitea_pull_request_event, data, gitea_token, gitea_url, gitea_url_slug)
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, f'Gitea request received(event_type={event_type}), will process asynchronously.')
    elif event_type == "issue_comment":
        logger.debug('Gitea issue_comment event received, ignored (auto-generated by our system).')
        from src.utils.api_response import AppResponseModel
        return AppResponseModel.success(None, 'Gitea issue_comment event received and ignored.')
    else:
        error_message = f'Only pull_request, push, and issue_comment events are supported for Gitea webhook, but received: {event_type}.'
        logger.error(error_message)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )
