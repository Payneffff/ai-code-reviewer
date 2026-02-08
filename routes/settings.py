"""
设置相关路由
"""
import os
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.utils.log import logger
from src.utils.exceptions import DatabaseError, ValidationError, ConfigurationError
from src.utils.error_handler import handle_exception

router = APIRouter()


# ==================== 请求/响应模型 ====================

class NotificationPlatformConfig(BaseModel):
    """通知平台配置"""
    enabled: bool = Field(..., description="是否启用")
    webhook_url: str = Field(..., description="Webhook URL")
    webhook_urls: Dict[str, str] = Field(default_factory=dict, description="多个 Webhook URL")


class NotificationSettingsResponse(BaseModel):
    """通知配置响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, NotificationPlatformConfig] = Field(..., description="通知配置")


class TestNotificationRequest(BaseModel):
    """测试通知请求模型"""
    platform: str = Field(..., description="平台 (dingtalk/wecom/feishu)")
    webhook_url: str = Field(..., description="Webhook URL")
    msg_type: str = Field(default="text", description="消息类型")
    title: str = Field(default="测试消息", description="消息标题")


class TestNotificationResponse(BaseModel):
    """测试通知响应模型"""
    success: bool = Field(..., description="请求是否成功")
    message: str = Field(..., description="操作结果消息")


class TimezoneConfigResponse(BaseModel):
    """时区配置响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Dict[str, str] = Field(..., description="时区配置")


# ==================== API 路由 ====================

@router.get("/api/settings/notification", response_model=NotificationSettingsResponse, summary="获取通知配置")
async def get_notification_settings(
    current_user: str = Depends(get_current_user_async)
) -> NotificationSettingsResponse:
    """
    获取通知配置

    Args:
        current_user: 当前登录用户

    Returns:
        包含钉钉、企业微信、飞书通知配置的响应对象

    Raises:
        HTTPException: 当获取通知配置失败时抛出 500 错误
    """
    try:
        settings_dict = {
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

        return {
            "success": True,
            "data": settings_dict
        }

    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "获取通知配置")
    except Exception as e:
        logger.error(f"获取通知配置失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取通知配置失败"
        )


@router.post("/api/settings/notification/test", response_model=TestNotificationResponse, summary="测试通知发送")
async def test_notification(
    request_data: TestNotificationRequest,
    current_user: str = Depends(get_current_user_async)
) -> TestNotificationResponse:
    """
    测试通知发送

    Args:
        request_data: 测试请求数据，包含平台、Webhook URL、消息类型等
        current_user: 当前登录用户

    Returns:
        包含发送结果的响应对象

    Raises:
        HTTPException: 当平台不支持或发送失败时抛出 400/500 错误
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

        return {
            'success': True,
            'message': '测试消息已发送'
        }

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, ConfigurationError) as e:
        raise handle_exception(e, "发送测试通知")
    except Exception as e:
        logger.error(f"发送测试通知失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="发送测试通知失败"
        )


@router.get("/api/settings/timezone", summary="获取系统时区配置")
async def get_timezone_config():
    """
    获取系统时区配置

    无需认证，返回当前配置的时区信息

    Returns:
        包含时区配置的响应对象
    """
    try:
        from src.utils.time_formatter import get_timezone

        return {
            "success": True,
            "data": {
                "timezone": get_timezone()
            }
        }
    except Exception as e:
        logger.error(f"获取时区配置失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取时区配置失败"
        )
