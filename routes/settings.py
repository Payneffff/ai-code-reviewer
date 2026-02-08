"""
设置相关路由
"""
import os
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.utils.log import logger

router = APIRouter()


# ==================== 请求/响应模型 ====================

class NotificationSettingsResponse(BaseModel):
    """通知配置响应模型"""
    dingtalk: dict = Field(..., description="钉钉配置")
    wecom: dict = Field(..., description="企业微信配置")
    feishu: dict = Field(..., description="飞书配置")


class TestNotificationRequest(BaseModel):
    """测试通知请求模型"""
    platform: str = Field(..., description="平台 (dingtalk/wecom/feishu)")
    webhook_url: str = Field(..., description="Webhook URL")
    msg_type: str = Field(default="text", description="消息类型")
    title: str = Field(default="测试消息", description="消息标题")


# ==================== API 路由 ====================

@router.get("/api/settings/notification", response_model=NotificationSettingsResponse, summary="获取通知配置")
async def get_notification_settings(
    current_user: str = Depends(get_current_user_async)
) -> NotificationSettingsResponse:
    """获取通知配置

    Args:
        current_user: 当前登录用户

    Returns:
        通知配置
    """
    try:
        settings = {
            'dingtalk': {
                'enabled': os.environ.get('DINGTALK_ENABLED', '0') == '1',
                'webhook_url': os.environ.get('DINGTALK_WEBHOOK_URL', ''),
                'webhook_urls': {
                    k: v for k, v in os.environ.items()
                    if k.startswith('DINGTALK_WEBHOOK_URL_') and k != 'DINGTALK_WEBHOOK_URL_'
                }
            },
            'wecom': {
                'enabled': os.environ.get('WECOM_ENABLED', '0') == '1',
                'webhook_url': os.environ.get('WECOM_WEBHOOK_URL', ''),
                'webhook_urls': {
                    k: v for k, v in os.environ.items()
                    if k.startswith('WECOM_WEBHOOK_URL_') and k != 'WECOM_WEBHOOK_URL_'
                }
            },
            'feishu': {
                'enabled': os.environ.get('FEISHU_ENABLED', '0') == '1',
                'webhook_url': os.environ.get('FEISHU_WEBHOOK_URL', ''),
                'webhook_urls': {
                    k: v for k, v in os.environ.items()
                    if k.startswith('FEISHU_WEBHOOK_URL_') and k != 'FEISHU_WEBHOOK_URL_'
                }
            }
        }
        return settings

    except Exception as e:
        logger.error(f"Failed to get notification settings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/api/settings/notification/test", summary="测试通知发送")
async def test_notification(
    request_data: TestNotificationRequest,
    current_user: str = Depends(get_current_user_async)
) -> dict:
    """测试通知发送

    Args:
        request_data: 测试请求数据
        current_user: 当前登录用户

    Returns:
        发送结果
    """
    try:
        platform = request_data.platform
        webhook_url = request_data.webhook_url
        msg_type = request_data.msg_type
        title = request_data.title

        # 导入通知模块
        from src.utils.messaging.dingtalk import DingTalkNotifier
        from src.utils.messaging.wecom import WeComNotifier
        from src.utils.messaging.feishu import FeishuNotifier

        # 发送测试消息
        content = "这是一条测试消息，如果您收到此消息，说明通知配置成功！"

        if platform == 'dingtalk':
            notifier = DingTalkNotifier(webhook_url=webhook_url)
            notifier.send_message(content=content, msg_type=msg_type, title=title)
        elif platform == 'wecom':
            notifier = WeComNotifier(webhook_url=webhook_url)
            notifier.send_message(content=content, msg_type=msg_type, title=title)
        elif platform == 'feishu':
            notifier = FeishuNotifier(webhook_url=webhook_url)
            notifier.send_message(content=content, msg_type=msg_type, title=title)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'不支持的平台: {platform}'
            )

        return {'message': '测试消息已发送'}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to send test notification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
