"""
前端路由模块

注意：FastAPI 的静态文件服务已在 app_fastapi.py 中通过 StaticFiles 挂载
这个文件主要用于处理 SPA 路由的 fallback
"""

import os

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from src.utils.api_response import AppResponseModel
from src.utils.log import logger

router = APIRouter()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(BASE_DIR, "web", "dist")


@router.get("/frontend", include_in_schema=False)
async def serve_index():
    """提供前端首页（SPA fallback）

    注意：实际静态文件已在 app_fastapi.py 中挂载
    这个路由仅作为文档说明
    """
    index_path = os.path.join(WEB_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    else:
        logger.warning(f"前端构建目录不存在: {WEB_DIR}")
        return JSONResponse(
            status_code=404,
            content=AppResponseModel.success(
                None, "前端构建不存在，请先运行 'cd web && npm install && npm run build'"
            ),
        )
