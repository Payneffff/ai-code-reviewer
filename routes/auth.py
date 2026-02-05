"""
认证相关路由
"""
import os
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, create_access_token, get_jwt_identity
from src.utils.log import logger

bp = Blueprint('auth', __name__)


@bp.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({'error': '用户名和密码不能为空'}), 400

        # 从环境变量获取配置的用户名和密码
        config_username = os.environ.get('DASHBOARD_USER', 'admin')
        config_password = os.environ.get('DASHBOARD_PASSWORD', 'admin')

        # 验证用户名和密码
        if username == config_username and password == config_password:
            # 创建访问令牌
            access_token = create_access_token(identity=username)
            return jsonify({
                'access_token': access_token,
                'username': username
            }), 200
        else:
            return jsonify({'error': '用户名或密码错误'}), 401

    except Exception as e:
        logger.error(f"Login failed: {e}")
        return jsonify({'error': '登录失败'}), 500


@bp.route('/api/auth/verify', methods=['GET'])
@jwt_required()
def verify_token():
    """验证 Token 有效性"""
    try:
        current_user = get_jwt_identity()
        return jsonify({
            'valid': True,
            'username': current_user
        }), 200
    except Exception as e:
        return jsonify({'valid': False}), 401
