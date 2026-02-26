"""
Webhook 处理路由

接收来自 GitLab 的 Webhook 事件
"""

import json
import os
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from src.gitlab.webhook_handler import slugify_url
from src.queue.worker import (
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
from src.utils.security import verify_webhook_token

router = APIRouter()


class TestWebhookResponse(BaseModel):
    """Webhook 测试响应模型"""

    status: str = "success"
    message: str
    remote_addr: str
    timestamp: str


@router.get("/webhook/test", include_in_schema=False)
@router.post("/webhook/test", include_in_schema=False, summary="测试 Webhook 端点")
async def test_webhook(request: Request) -> dict:
    """测试 webhook 端点是否可达"""
    from src.utils.api_response import AppResponseModel

    logger.info("Webhook 测试端点被访问")
    logger.info(f"请求方法: {request.method}")
    logger.info(f"请求来源: {request.client.host}")
    logger.info(f"请求头: {dict(request.headers)}")
    return AppResponseModel.success(
        {
            "message": "Webhook 端点正常工作",
            "remote_addr": request.client.host,
            "timestamp": datetime.now().isoformat(),
        },
        "测试成功",
    )


@router.post("/review/webhook", include_in_schema=False, summary="处理 Webhook 事件")
async def handle_webhook(request: Request) -> dict[str, str]:
    """处理来自 GitLab 的 Webhook 事件"""
    logger.info("=" * 80)
    logger.info("收到 Webhook 请求")
    logger.info(f"请求来源: {request.client.host}")
    logger.info(f"Content-Type: {request.headers.get('content-type')}")
    logger.debug(f"请求头 keys: {list(request.headers.keys())}")

    try:
        content_type = request.headers.get("content-type", "")

        if "application/json" in content_type:
            data = await request.json()
            logger.info("通过 request.json() 解析数据成功")
        else:
            body = await request.body()
            if body:
                data = json.loads(body)
                logger.info("从 request.body() 解析 JSON 成功")
            else:
                logger.error("请求数据为空")
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON or empty data")
    except json.JSONDecodeError as e:
        logger.error(f"JSON 解析失败: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid JSON format: {str(e)}") from e
    except (AuthenticationError, GitPlatformError) as e:
        raise handle_exception(e, "处理 Webhook") from e
    except Exception as e:
        logger.error(f"解析请求数据失败: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request data") from e

    if not data:
        logger.error("请求数据为空")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON or empty data")

    return await handle_gitlab_webhook(data, request)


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
    object_kind = data.get("object_kind")

    gitlab_url = os.getenv("GITLAB_URL") or request.headers.get("X-Gitlab-Instance")
    if not gitlab_url:
        repository = data.get("repository")
        if not repository:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing GitLab URL")
        homepage = repository.get("homepage")
        if not homepage:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing GitLab URL")
        try:
            from urllib.parse import urlparse

            parsed_url = urlparse(homepage)
            gitlab_url = f"{parsed_url.scheme}://{parsed_url.netloc}/"
        except (ValueError, Exception) as e:
            logger.error(f"解析 GitLab URL 失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to parse homepage URL: {str(e)}"
            ) from e

    token = request.headers.get("X-Gitlab-Token")
    expected_token = os.getenv("GITLAB_WEBHOOK_SECRET")

    if expected_token:
        if not token:
            logger.warning("GitLab webhook token 缺失，但配置了密钥")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")

        if not verify_webhook_token(token, expected_token):
            logger.warning("GitLab webhook token 验证失败")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        logger.info("GitLab webhook token 验证成功")
    else:
        logger.warning("未配置 GITLAB_WEBHOOK_SECRET，跳过 token 验证（不安全）")

    gitlab_token = os.getenv("GITLAB_ACCESS_TOKEN")
    if not gitlab_token:
        logger.error("GitLab access token 未配置（环境变量 GITLAB_ACCESS_TOKEN）")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing GitLab access token")

    gitlab_url_slug = slugify_url(gitlab_url)

    logger.info(f"Received event: {object_kind}")
    logger.info(f"Payload: {json.dumps(data)}")

    if object_kind == "merge_request":
        handle_queue(handle_merge_request_event, data, gitlab_token, gitlab_url, gitlab_url_slug)
        from src.utils.api_response import AppResponseModel

        return AppResponseModel.success(
            None, f"Request received(object_kind={object_kind}), will process asynchronously."
        )
    elif object_kind == "push":
        handle_queue(handle_push_event, data, gitlab_token, gitlab_url, gitlab_url_slug)
        from src.utils.api_response import AppResponseModel

        return AppResponseModel.success(
            None, f"Request received(object_kind={object_kind}), will process asynchronously."
        )
    else:
        error_message = f"Only merge_request and push events are supported, but received: {object_kind}."
        logger.error(error_message)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_message)
