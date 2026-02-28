"""
FastAPI 应用初始化和配置模块
"""

import os
import uuid
from collections.abc import Callable
from contextlib import asynccontextmanager

from api_exception import APIException, ExceptionStatus
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.utils.log import logger, set_request_id, set_user_id
from src.utils.security import check_ip_whitelist


# 日志上下文中间件
async def logging_context_middleware(request: Request, call_next: Callable):
    """为每个请求设置日志上下文（请求ID、用户ID）"""
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    set_request_id(request_id)

    user_id = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            from dependencies import get_current_user_id

            token = auth_header.replace("Bearer ", "")
            user_id = get_current_user_id(token)
            if user_id:
                set_user_id(str(user_id))
        except Exception:
            pass

    logger.info(f"请求开始: {request.method} {request.url.path}")

    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            f"请求完成: {request.method} {request.url.path} - {response.status_code}"
        )
        return response
    finally:
        set_request_id(None)
        set_user_id(None)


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

    # 初始化数据库连接（使用单例）
    try:
        from src.database.factory import DatabaseFactory

        await DatabaseFactory.connect()
        db = DatabaseFactory.get_instance()
        await db.init_db()
        logger.info("数据库初始化完成")
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")

    # 获取项目根目录
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    WEB_DIR = os.path.join(BASE_DIR, "web", "dist")

    # 检查前端构建目录
    if not os.path.exists(WEB_DIR):
        logger.warning(f"Vue 前端构建目录不存在: {WEB_DIR}")
        logger.debug("请先运行 'cd web && npm install && npm run build' 构建前端")

    # 启动定时任务调度器
    try:
        from routes.daily_report import setup_scheduler

        scheduler_started = setup_scheduler()
        if scheduler_started:
            logger.info("定时任务调度器已启动")
        else:
            logger.debug("定时任务调度器未启动（已禁用或配置错误）")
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
    # 注意：当前使用配置文件用户（DASHBOARD_USER/DASHBOARD_PASSWORD）
    # 数据库用户功能已预留但未启用，避免两个 admin 账户混淆
    try:
        default_username = os.environ.get("DASHBOARD_USER", "admin")
        default_password = os.environ.get("DASHBOARD_PASSWORD", "admin")
        logger.info(f"配置文件管理员: {default_username}")
        logger.debug("提示：如需使用数据库用户管理功能，请在 Web 界面中创建")
    except Exception as e:
        logger.error(f"读取管理员配置失败: {e}")

    yield

    # 关闭时执行
    logger.info("FastAPI 应用关闭中...")

    # 关闭数据库连接
    try:
        from src.database.factory import DatabaseFactory

        await DatabaseFactory.disconnect()
        logger.info("数据库连接已关闭")
    except Exception as e:
        logger.warning(f"关闭数据库连接失败: {e}")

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

    # Swagger UI 静态文件路径
    SWAGGER_DIR = os.path.join(BASE_DIR, "static", "swagger-ui")
    bundle_path = os.path.join(SWAGGER_DIR, "swagger-ui-bundle.js")
    css_path = os.path.join(SWAGGER_DIR, "swagger-ui.css")
    redoc_path = os.path.join(SWAGGER_DIR, "redoc.standalone.js")

    # 调试日志（仅在 DEBUG 级别输出）
    logger.debug(f"BASE_DIR: {BASE_DIR}")
    logger.debug(f"SWAGGER_DIR: {SWAGGER_DIR}")
    logger.debug(f"Bundle path: {bundle_path}, exists: {os.path.exists(bundle_path)}")
    logger.debug(f"CSS path: {css_path}, exists: {os.path.exists(css_path)}")
    logger.debug(f"ReDoc path: {redoc_path}, exists: {os.path.exists(redoc_path)}")

    # 优先使用本地静态文件（如果存在），否则使用 CDN
    use_local_swagger = os.path.exists(bundle_path)
    use_local_redoc = os.path.exists(redoc_path)

    # 创建 FastAPI 应用（禁用默认 docs/redoc，使用自定义路由）
    app = FastAPI(
        title="AI Code Reviewer API",
        description="基于大模型的自动化代码审查工具",
        version="2.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    logger.debug(f"使用 {'本地' if use_local_swagger else 'CDN'} Swagger UI 资源")
    logger.debug(f"使用 {'本地' if use_local_redoc else 'CDN'} ReDoc 资源")
    logger.debug(f"使用 Vue 前端: {WEB_DIR}")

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

    # 注册日志上下文中间件
    app.middleware("http")(logging_context_middleware)

    # 注册 IP 白名单中间件
    app.middleware("http")(ip_whitelist_middleware)

    # 注册 CORS 中间件（如果需要）
    from fastapi.middleware.cors import CORSMiddleware

    cors_origins = os.environ.get("CORS_ORIGINS", "*")
    if cors_origins != "*":
        cors_origins = [origin.strip() for origin in cors_origins.split(",")]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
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
            content={
                "data": None,
                "status": ExceptionStatus.FAIL.value,
                "message": "请求参数验证失败",
                "details": exc.errors(),
            },
        )

    @app.exception_handler(APIException)
    async def api_exception_handler(request: Request, exc: APIException):
        """APIException 全局处理器"""
        error_code_obj = exc.error_code
        error_code_value = getattr(error_code_obj, "code", str(error_code_obj))
        error_message = (
            exc.message
            if exc.message
            else getattr(error_code_obj, "message", str(error_code_obj))
        )

        logger.error(f"APIException: {error_message}")
        return JSONResponse(
            status_code=exc.http_status_code,
            content={
                "data": None,
                "status": ExceptionStatus.FAIL.value,
                "message": error_message,
                "error_code": error_code_value,
            },
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """全局异常处理"""
        from src.utils.exceptions import BaseAppException

        # 如果是自定义异常，转换为 APIException
        if isinstance(exc, BaseAppException):
            api_exc = exc.to_api_exception()
            return await api_exception_handler(request, api_exc)

        # 未知异常
        logger.error(f"未处理的异常: {exc}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "data": None,
                "status": ExceptionStatus.FAIL.value,
                "message": str(exc) if os.environ.get("DEBUG") else "内部服务器错误",
            },
        )

    # 注册路由（必须在静态文件服务之前注册）
    from routes import (
        batch,  # 问题分类系统: 批量操作
        chat_review,
        daily_report,
        feedback,  # 智能策略系统: 审查反馈
        file_review,
        frontend,
        issues,  # 问题分类系统: 问题管理
        projects,
        quality,  # 质量分析系统: 质量分析和趋势预测
        queue,  # 智能策略系统: 队列管理和增量审查
        reports,  # 报告管理
        review,
        rules,  # 智能策略系统: 规则管理
        settings,
        strategies,  # 智能策略系统: 策略管理
        users,  # 用户管理（包含登录）
        webhook,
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
    app.include_router(reports.router, tags=["报告管理"])

    # 问题分类系统: 问题管理路由
    app.include_router(issues.router, prefix="/api/issues", tags=["问题管理"])

    # 问题分类系统: 批量操作路由
    app.include_router(batch.router, prefix="/api/batch", tags=["批量操作"])

    # 智能策略系统: 队列管理和增量审查路由
    app.include_router(queue.router, prefix="/api/queue", tags=["队列管理"])

    # 智能策略系统: 审查反馈路由
    app.include_router(feedback.router, tags=["审查反馈"])

    # 智能策略系统: 规则管理路由
    app.include_router(rules.router, prefix="/api/rules", tags=["规则管理"])

    # 智能策略系统: 策略管理路由
    app.include_router(strategies.router, prefix="/api/strategies", tags=["策略管理"])

    # 质量分析系统: 质量分析和趋势预测路由
    app.include_router(quality.router, prefix="/api/quality", tags=["质量分析"])

    logger.debug("FastAPI 路由已注册完成")

    swagger_js_url = (
        "/static/swagger-ui/swagger-ui-bundle.js"
        if use_local_swagger
        else "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"
    )
    swagger_css_url = (
        "/static/swagger-ui/swagger-ui.css"
        if use_local_swagger
        else "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css"
    )
    redoc_js_url = (
        "/static/swagger-ui/redoc.standalone.js"
        if use_local_redoc
        else "https://cdn.jsdelivr.net/npm/redoc@2/bundles/redoc.standalone.js"
    )

    @app.get("/docs", include_in_schema=False)
    async def custom_swagger_ui_html() -> HTMLResponse:
        return get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title=f"{app.title} - Swagger UI",
            swagger_js_url=swagger_js_url,
            swagger_css_url=swagger_css_url,
        )

    @app.get("/redoc", include_in_schema=False)
    async def custom_redoc_html() -> HTMLResponse:
        return get_redoc_html(
            openapi_url=app.openapi_url,
            title=f"{app.title} - ReDoc",
            redoc_js_url=redoc_js_url,
        )

    logger.debug(f"自定义文档路由已注册: /docs, /redoc")

    # 挂载 Swagger UI 静态文件（优先挂载）
    SWAGGER_DIR = os.path.join(BASE_DIR, "static", "swagger-ui")
    if os.path.exists(SWAGGER_DIR):
        app.mount(
            "/static/swagger-ui", StaticFiles(directory=SWAGGER_DIR), name="swagger_ui"
        )
        logger.debug(f"Swagger UI 静态文件已挂载: {SWAGGER_DIR}")

    # 挂载静态文件服务（必须在路由之后挂载，作为 fallback）
    if os.path.exists(WEB_DIR):
        app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="static")
        logger.debug(f"静态文件服务已挂载: {WEB_DIR}")

    return app


# 创建应用实例
app = create_app()
