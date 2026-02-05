from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import pandas as pd
import json
import os

from src.service.review_service import ReviewService
from src.service.project_service import ProjectService
from src.service.chat_review_service import ChatReviewService
from src.utils.log import logger
from src.utils.security import validate_input, validate_review_params

bp = Blueprint('settings', __name__)



# ==================== 通知配置相关接口 ====================

@bp.route('/api/settings/notification', methods=['GET'])
@jwt_required()
def get_notification_settings():
    """获取通知配置"""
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
        return jsonify(settings), 200
    except Exception as e:
        logger.error(f"Failed to get notification settings: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/settings/notification/test', methods=['POST'])
@jwt_required()
def test_notification():
    """测试通知发送"""
    try:
        data = request.get_json()
        platform = data.get('platform', 'dingtalk')  # dingtalk, wecom, feishu
        webhook_url = data.get('webhook_url')
        msg_type = data.get('msg_type', 'text')
        title = data.get('title', '测试消息')

        if not webhook_url:
            return jsonify({'error': 'webhook_url 不能为空'}), 400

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
            return jsonify({'error': f'不支持的平台: {platform}'}), 400

        return jsonify({'message': '测试消息已发送'}), 200
    except Exception as e:
        logger.error(f"Failed to send test notification: {e}")
        return jsonify({'error': str(e)}), 500


