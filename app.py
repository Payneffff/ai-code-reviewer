"""
FastAPI 应用初始化和配置模块
"""

import os
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src.utils.log import logger
from src.utils.security import check_ip_whitelist


# IP 白名单中间件
async def ip_whitelist_middleware(request: Request, call_next: Callable):
    """IP 白名单检查中间件（仅对 webhook 端点）"""
    # 仅对 webhook 端点进行 IP 白名单检查
    if request.url.path in ["/review/webhook", "/webhook/test"]:
        # 获取客户端 IP
        # X-Forwarded-For 是代理服务器（如 Nginx）设置的
        client_ip = request.headers.get("X-Forwarded-For", request.client.host)

        # 如果通过多个代理，取第一个 IP
        if "," in client_ip:
            client_ip = client_ip.split(",")[0].strip()

        if not check_ip_whitelist(client_ip):
            logger.warning(f"IP {client_ip} 不在白名单中，拒绝访问")
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"error": "Access denied"},
            )

    response = await call_next(request)
    return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("FastAPI 应用启动中...")

    # 获取项目根目录
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    WEB_DIR = os.path.join(BASE_DIR, "web", "dist")

    # 检查前端构建目录
    if not os.path.exists(WEB_DIR):
        logger.warning(f"Vue 前端构建目录不存在: {WEB_DIR}")
        logger.info("请先运行 'cd web && npm install && npm run build' 构建前端")

    # 启动定时任务调度器
    try:
        from routes.daily_report import setup_scheduler

        scheduler_started = setup_scheduler()
        if scheduler_started:
            logger.info("定时任务调度器已启动")
        else:
            logger.info("定时任务调度器未启动（已禁用或配置错误）")
    except Exception as e:
        logger.error(f"定时任务调度器启动失败: {e}")

    # 启动审查队列
    try:
        from src.service.review_queue import review_queue
        review_queue.start()
        logger.info("审查队列已启动")
    except Exception as e:
        logger.error(f"审查队列启动失败: {e}")

    # 初始化默认管理员用户
    try:
        from src.service.user_service import get_user_service
        from src.database.factory import DatabaseFactory

        user_service = get_user_service()
        db = DatabaseFactory.create_database()

        # 检查是否有管理员用户
        df, total = db.get_all_users(limit=1, offset=0)

        if total == 0:
            logger.info("未检测到用户，创建默认管理员用户...")
            import time

            # 创建默认管理员（admin/admin123）
            from src.entity.user_entity import UserEntity

            admin_user = UserEntity(
                username="admin",
                password_hash=user_service.hash_password("admin123"),
                full_name="系统管理员",
                role="admin",
                is_active=True,
                created_at=int(time.time()),
                updated_at=int(time.time())
            )

            admin_id = db.create_user(admin_user)
            logger.info(f"默认管理员用户已创建 (ID: {admin_id})")
            logger.info("用户名: admin, 密码: admin123")
            logger.warning("⚠️  请在生产环境中立即修改默认密码！")
        else:
            logger.debug("用户已存在，跳过初始化")

    except Exception as e:
        logger.error(f"初始化管理员用户失败: {e}")

    yield

    # 关闭时执行
    logger.info("FastAPI 应用关闭中...")

    # 停止审查队列
    try:
        from src.service.review_queue import review_queue
        review_queue.stop()
        logger.info("审查队列已停止")
    except Exception as e:
        logger.error(f"审查队列停止失败: {e}")


def create_app():
    """创建并配置 FastAPI 应用"""

    # 获取项目根目录
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    WEB_DIR = os.path.join(BASE_DIR, "web", "dist")

    # 创建 FastAPI 应用
    app = FastAPI(
        title="Easy-AI-CodeReview API",
        description="基于大模型的自动化代码审查工具",
        version="2.0.0",
        lifespan=lifespan,
        docs_url="/docs",  # Swagger UI
        redoc_url="/redoc",  # ReDoc
    )

    logger.info(f"使用 Vue 前端: {WEB_DIR}")

    # 配置请求大小限制（通过中间件实现）
    max_request_size = int(os.environ.get("MAX_REQUEST_SIZE", "10"))  # MB

    @app.middleware("http")
    async def check_content_length(request: Request, call_next):
        """检查请求内容长度"""
        if request.method in ["POST", "PUT", "PATCH"]:
            content_length = request.headers.get("content-length")
            if content_length:
                content_length = int(content_length)
                max_size = max_request_size * 1024 * 1024
                if content_length > max_size:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={
                            "error": f"Request entity too large (max {max_request_size} MB)"
                        },
                    )
        response = await call_next(request)
        return response

    # 注册 IP 白名单中间件
    app.middleware("http")(ip_whitelist_middleware)

    # 注册 CORS 中间件（如果需要）
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 生产环境应该设置具体的域名
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 全局异常处理器
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        """请求验证异常处理"""
        logger.warning(f"请求验证失败: {exc.errors()}")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error": "请求参数验证失败", "details": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """全局异常处理"""
        logger.error(f"未处理的异常: {exc}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": str(exc) if os.environ.get("DEBUG") else "内部服务器错误"
            },
        )

    # 注册路由（必须在静态文件服务之前注册）
    from routes import (
        users,      # 用户管理（包含登录）
        review,
        projects,
        file_review,
        chat_review,
        settings,
        frontend,
        webhook,
        daily_report,
        issues,     # Phase 1: 问题管理
        queue,      # Phase 2: 队列管理和增量审查
        quality,    # Phase 3: 质量分析和趋势预测
    )

    # 用户管理路由（包含认证、用户管理等）
    app.include_router(users.router, tags=["用户管理"])
    app.include_router(review.router, tags=["审查日志"])
    app.include_router(projects.router, tags=["项目管理"])
    app.include_router(file_review.router, tags=["文件审查"])
    app.include_router(chat_review.router, tags=["对话审查"])
    app.include_router(settings.router, tags=["设置"])
    app.include_router(frontend.router, tags=["前端"])
    app.include_router(webhook.router, tags=["Webhook"])
    app.include_router(daily_report.router, tags=["定时任务"])

    # Phase 1: 问题管理路由
    app.include_router(issues.router, prefix="/api/issues", tags=["问题管理"])

    # Phase 2: 队列管理和增量审查路由
    app.include_router(queue.router, prefix="/api/queue", tags=["队列管理"])

    # Phase 3: 质量分析和趋势预测路由
    app.include_router(quality.router, prefix="/api/quality", tags=["质量分析"])

    logger.info("FastAPI 路由已注册完成")

    # 挂载静态文件服务（必须在路由之后挂载，作为 fallback）
    if os.path.exists(WEB_DIR):
        app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="static")
        logger.info(f"静态文件服务已挂载: {WEB_DIR}")

    return app


# 创建应用实例
app = create_app()
