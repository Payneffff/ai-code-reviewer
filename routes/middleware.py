"""
请求中间件
"""
from flask import request, jsonify
from src.utils.log import logger
from src.utils.security import check_ip_whitelist


def check_whitelist():
    """在所有请求之前检查 IP 白名单（仅对 API 端点）"""
    # 仅对需要认证的 API 端点进行 IP 白名单检查
    if request.path.startswith('/api/') and request.path != '/api/auth/login':
        client_ip = request.remote_addr
        if not check_ip_whitelist(client_ip):
            logger.warning(f'IP {client_ip} 不在白名单中，拒绝访问')
            return jsonify({'error': 'Access denied'}), 403
