"""
前端路由模块
"""
from flask import Blueprint, send_from_directory
from urllib.parse import unquote
import os

from src.utils.log import logger

bp = Blueprint('frontend', __name__)

# 获取项目根目录和前端目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(BASE_DIR, 'web', 'dist')


# 前端路由 - 必须在 API 路由之后定义，避免冲突
@bp.route('/')
def index():
    """提供前端页面"""
    return send_from_directory(WEB_DIR, 'index.html')


@bp.route('/<path:path>')
def serve_static(path):
    """
    提供静态文件（安全增强版）

    安全措施：
    1. 使用 os.path.abspath 和 realpath 防止路径遍历
    2. URL 解码后再次检查
    3. 限制可访问的文件类型
    4. 检查符号链接
    """
    # 排除 API 路由
    if path.startswith('api/'):
        return None

    try:
        # URL 解码（防止 %2e%2e%2f 等编码绕过）
        decoded_path = unquote(path)

        # 安全的路径拼接，防止路径遍历攻击
        # 移除开头的斜杠并拼接路径
        if decoded_path.startswith('/'):
            decoded_path = decoded_path[1:]

        safe_path = os.path.abspath(os.path.join(WEB_DIR, decoded_path))

        # 检查路径是否在 WEB_DIR 内（防止路径遍历）
        real_dir = os.path.realpath(WEB_DIR)
        real_path = os.path.realpath(safe_path)

        if not real_path.startswith(real_dir):
            logger.warning(f"Path traversal attempt detected: {path}")
            return None, 403

        # 检查文件是否存在
        if not os.path.exists(safe_path):
            return None, 404

        # 检查是否为文件（不允许目录遍历）
        if not os.path.isfile(safe_path):
            return None, 404

        # 限制可访问的文件类型（防止访问敏感文件）
        allowed_extensions = {
            '.html', '.htm', '.css', '.js', '.json', '.png', '.jpg', '.jpeg',
            '.gif', '.svg', '.ico', '.woff', '.woff2', '.ttf', '.eot',
            '.map', '.txt', '.md', '.xml', '.webmanifest'
        }
        file_ext = os.path.splitext(safe_path)[1].lower()
        if file_ext not in allowed_extensions:
            logger.warning(f"Attempted to access forbidden file type: {path} ({file_ext})")
            return None, 403

        # 检查文件大小（防止大文件下载攻击，从环境变量读取）
        file_size = os.path.getsize(safe_path)
        max_file_size = int(os.environ.get('MAX_FILE_SIZE', '50'))  # MB，默认 50MB
        MAX_FILE_SIZE = max_file_size * 1024 * 1024
        if file_size > MAX_FILE_SIZE:
            logger.warning(f"File too large: {path} ({file_size} bytes)")
            return None, 403

        # 所有检查通过，返回文件
        return send_from_directory(WEB_DIR, decoded_path)

    except Exception as e:
        logger.error(f"Error serving static file {path}: {e}")
        return None, 500
