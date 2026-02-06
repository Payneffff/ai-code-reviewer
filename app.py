"""
Flask 应用初始化和配置模块
"""
from flask import Flask
from flask_jwt_extended import JWTManager
from datetime import timedelta
import os
import secrets

from src.utils.log import logger


def create_app():
    """创建并配置 Flask 应用"""

    # 获取项目根目录
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    WEB_DIR = os.path.join(BASE_DIR, 'web', 'dist')

    # 检查前端构建目录
    if not os.path.exists(WEB_DIR):
        logger.warning(f"Vue 前端构建目录不存在: {WEB_DIR}")
        logger.info("请先运行 'cd web && npm install && npm run build' 构建前端")

    # 创建 Flask 应用
    app = Flask(__name__, static_folder=WEB_DIR, static_url_path='')
    logger.info(f"使用 Vue 前端: {WEB_DIR}")

    # JWT 配置 - 从环境变量读取密钥
    jwt_secret_key = os.environ.get('JWT_SECRET_KEY')

    # 安全检查：如果未配置 JWT 密钥，生成警告并使用临时密钥
    if not jwt_secret_key:
        logger.warning('⚠️  JWT_SECRET_KEY 未配置！使用临时密钥，生产环境请立即配置！')
        logger.warning('⚠️  配置方法: python -c "import secrets; print(secrets.token_urlsafe(32))"')
        logger.warning('⚠️  然后在 config/.env 中设置: JWT_SECRET_KEY=<生成的密钥>')
        # 生成一个临时密钥（每次重启都会变化）
        jwt_secret_key = secrets.token_urlsafe(32)
        logger.warning(f'⚠️  当前临时密钥: {jwt_secret_key}')

    app.config['JWT_SECRET_KEY'] = jwt_secret_key
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

    # 初始化 JWT
    jwt = JWTManager(app)

    # 配置请求大小限制
    max_request_size = int(os.environ.get('MAX_REQUEST_SIZE', '10'))  # MB
    app.config['MAX_CONTENT_LENGTH'] = max_request_size * 1024 * 1024

    # 注册中间件
    from routes.middleware import check_whitelist
    app.before_request(check_whitelist)

    # 注册蓝图
    from routes import auth, review, projects, file_review, chat_review, settings, frontend, webhook, daily_report

    app.register_blueprint(auth.bp)
    app.register_blueprint(review.bp)
    app.register_blueprint(projects.bp)
    app.register_blueprint(file_review.bp)
    app.register_blueprint(chat_review.bp)
    app.register_blueprint(settings.bp)
    app.register_blueprint(frontend.bp)
    app.register_blueprint(webhook.bp)
    app.register_blueprint(daily_report.bp)

    # 启动定时任务调度器
    scheduler_started = daily_report.setup_scheduler()
    if scheduler_started:
        logger.info("定时任务调度器已启动")
    else:
        logger.info("定时任务调度器未启动（已禁用或配置错误）")

    return app


# 创建应用实例
app = create_app()
