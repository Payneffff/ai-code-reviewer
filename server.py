"""
前端服务入口文件
"""
import os

from app import app
from src.utils.log import logger

if __name__ == '__main__':
    port = int(os.environ.get('UI_PORT', 5002))
    logger.info(f"Starting UI server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
