"""
文件审查相关路由
"""

import asyncio
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from routes.constants import MAX_PAGE_SIZE, MIN_PAGE_SIZE
from src.service.project_service import ProjectService
from src.service.review_queue import review_queue
from src.service.review_service import ReviewService
from src.utils.api_response import AppResponseModel
from src.utils.async_utils import get_global_executor
from src.utils.code_reviewer import CodeReviewer
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    AuthenticationError,
    ConfigurationError,
    DatabaseError,
    GitPlatformError,
    ReviewError,
    ValidationError,
)
from src.utils.log import logger
from src.utils.pandas_helper import clean_dataframe_for_json, safe_json_loads
from src.utils.security import validate_input

router = APIRouter()


# ==================== 请求/响应模型 ====================


class ReviewFileRequest(BaseModel):
    """文件审查请求模型"""

    branch: str = Field(..., description="分支名称")
    file_paths: list[str] = Field(..., min_items=1, max_items=5, description="文件路径列表（最多5个）")


class ReviewFileResponse(BaseModel):
    """文件审查响应模型"""

    results: list[dict] = Field(..., description="审查结果列表")


class FileReviewLogsResponse(BaseModel):
    """文件审查记录响应模型"""

    data: list[dict] = Field(default=[], description="审查记录列表")
    total: int = Field(..., description="总数")


# ==================== API 路由 ====================


@router.get("/api/projects/{project_id}/branches", summary="获取项目分支列表")
async def get_project_branches(project_id: int, current_user: dict[str, Any] = Depends(get_current_user_async)):
    """获取项目分支列表

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户

    Returns:
        分支列表
    """
    try:
        if project_id < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的项目ID")

        service = ProjectService()
        project = await service.get_project_detail(project_id)

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

        from src.service.git_service import GitLabPlatform

        platform = GitLabPlatform(project)

        loop = asyncio.get_running_loop()
        branches = await loop.run_in_executor(get_global_executor(), platform.get_branches)

        return AppResponseModel.success(branches, "获取成功")

    except HTTPException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取项目分支列表")
    except Exception as e:
        logger.error(f"Failed to get project branches: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目分支列表失败",
        )


@router.get("/api/projects/{project_id}/filetree", summary="获取项目文件树")
async def get_project_filetree(
    project_id: int,
    branch: str = Query(..., description="分支名称"),
    path: str = Query(default="", description="文件路径"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取项目文件树

    Args:
        project_id: 项目 ID
        branch: 分支名称
        path: 文件路径（可选）
        current_user: 当前登录用户

    Returns:
        文件树
    """
    try:
        if project_id < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的项目ID")

        service = ProjectService()
        project = await service.get_project_detail(project_id)

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

        from src.service.git_service import GitLabPlatform

        platform = GitLabPlatform(project)

        loop = asyncio.get_running_loop()
        file_tree = await loop.run_in_executor(get_global_executor(), platform.get_file_tree, branch, path)

        return AppResponseModel.success(file_tree, "获取成功")

    except HTTPException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取项目文件树")
    except Exception as e:
        logger.error(f"Failed to get project filetree: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取项目文件树失败",
        )


@router.get("/api/projects/{project_id}/file-content", summary="获取文件内容")
async def get_file_content(
    project_id: int,
    branch: str = Query(..., description="分支名称"),
    file_path: str = Query(..., description="文件路径"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取文件内容

    Args:
        project_id: 项目 ID
        branch: 分支名称
        file_path: 文件路径
        current_user: 当前登录用户

    Returns:
        文件内容
    """
    try:
        if project_id < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的项目ID")

        service = ProjectService()
        project = await service.get_project_detail(project_id)

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

        from src.service.git_service import GitLabPlatform

        platform = GitLabPlatform(project)

        loop = asyncio.get_running_loop()
        content = await loop.run_in_executor(get_global_executor(), platform.get_file_content, branch, file_path)

        return AppResponseModel.success({"content": content, "file_path": file_path}, "获取成功")

    except HTTPException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取文件内容")
    except Exception as e:
        logger.error(f"Failed to get file content: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取文件内容失败",
        )


@router.post(
    "/api/projects/{project_id}/review/file",
    response_model=ReviewFileResponse,
    summary="审查文件",
)
async def review_project_file(
    project_id: int,
    request_data: ReviewFileRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """审查单个或多个文件

    Args:
        project_id: 项目 ID
        request_data: 审查请求数据
        current_user: 当前登录用户

    Returns:
        审查结果列表
    """
    try:
        if project_id < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的项目ID")

        branch = request_data.branch
        file_paths = request_data.file_paths

        service = ProjectService()
        project = await service.get_project_detail(project_id)

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

        # 创建 GitLab 平台客户端
        from src.service.git_service import GitLabPlatform

        platform = GitLabPlatform(project)

        # 准备项目配置
        project_config = None
        if project.get("language") or project.get("architecture"):
            project_config = {
                "language": project.get("language"),
                "architecture": project.get("architecture"),
            }
            logger.debug(f"使用项目配置: {project_config}")

        # 调用代码审查器
        reviewer = CodeReviewer()

        # 在异步上下文中获取提示词上下文（避免在子线程中操作数据库）
        prompt_context = {}
        if project_config or project_id:
            try:
                prompt_context = await reviewer._build_prompt_context(project_config, project_id)
            except Exception as e:
                logger.warning(f"获取提示词上下文失败: {e}")

        # 定义在线程池中执行的审查函数（纯同步操作，不涉及数据库）
        def review_file_sync(file_path, content, branch, project_config, prompt_context):
            """在线程池中执行的同步审查函数（纯 LLM 调用，不操作数据库）"""
            # 构造 diff 格式的数据（用于语言检测）
            num_lines = len(content.splitlines())
            header = f"diff --git a/{file_path} b/{file_path}\nnew file mode 100644\n--- /dev/null\n+++ b/{file_path}\n@@ -0,0 +1,{num_lines} +@@\n"
            content_lines = "".join(f"+{line}\n" for line in content.splitlines())
            diff_text = header + content_lines

            # 使用 review_and_strip_code 方法进行审查（传入 prompt_context 避免内部查询数据库）
            review_result = reviewer.review_and_strip_code(
                changes_text=diff_text,
                commits_text=f"文件路径: {file_path}\n分支: {branch}",
                project_config=project_config,
                prompt_context=prompt_context,  # 传入已获取的上下文
            )

            # 解析分数
            score = CodeReviewer.parse_review_score(review_result)

            return {"file_path": file_path, "content": review_result, "score": score}

        results = []
        for file_path in file_paths:
            # 路径遍历防护
            if not validate_input(file_path, max_length=500):
                results.append({"file_path": file_path, "error": "文件路径参数非法"})
                continue

            # 获取文件内容
            content = platform.get_file_content(branch, file_path)
            if not content:
                results.append({"file_path": file_path, "error": "无法获取文件内容"})
                continue

            # 在线程池中执行同步的 LLM 调用，避免阻塞事件循环
            try:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    get_global_executor(),
                    review_file_sync,
                    file_path,
                    content,
                    branch,
                    project_config,
                    prompt_context,
                )
                results.append(result)
            except Exception as e:
                logger.error(f"审查文件失败 {file_path}: {e}")
                results.append({"file_path": file_path, "error": f"审查失败: {str(e)}"})

        # 保存文件审查记录到数据库
        try:
            review_service = ReviewService()

            # 合并所有文件路径
            all_file_paths = [r["file_path"] for r in results if "file_path" in r]

            # 合并审查结果
            combined_review = "\n\n".join(
                [f"## {r.get('file_path', 'Unknown')}\n\n{r.get('content', '')}" for r in results if "content" in r]
            )

            # 计算平均分
            scores = [r.get("score", 0) for r in results if r.get("score", 0) > 0]
            avg_score = sum(scores) / len(scores) if scores else 0

            # 保存到数据库
            log_id = await review_service.insert_file_review_log(
                project_id=project_id,
                project_name=project["name"],
                user_id=current_user.get("username", "unknown"),
                branch=branch,
                file_paths=all_file_paths,
                review_result=combined_review,
                score=avg_score,
                additions=0,
                deletions=0,
            )

            logger.debug(
                f"File review saved to database: log_id={log_id}, project={project['name']}, files={len(all_file_paths)}"
            )

            # 生成并存储问题记录
            if log_id > 0:
                try:
                    for result in results:
                        if "content" in result and result["content"]:
                            await reviewer.classify_and_store(
                                raw_review=result["content"],
                                file_path=result["file_path"],
                                review_log_id=log_id,
                                project_id=project_id,
                                review_type="file",
                                project_name=project.get("name"),
                                branch=branch,
                            )
                    logger.debug(f"已生成并存储问题记录，log_id={log_id}")
                except Exception as e:
                    logger.warning(f"生成问题记录失败: {e}")
                    # 不影响返回结果，只记录错误

        except (DatabaseError, ReviewError, ValidationError) as e:
            logger.error(f"操作失败: {e.message}")
            raise HTTPException(status_code=400, detail=e.message)
        except Exception as e:
            logger.error(f"Failed to save file review log: {e}")
            # 不影响返回结果，只记录错误

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({"results": results}, "审查完成")

    except HTTPException:
        raise
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "审查文件")
    except Exception as e:
        logger.error(f"Failed to review project file: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="审查文件失败")


@router.post("/api/projects/{project_id}/review/file/stream", summary="流式审查文件（SSE）")
async def review_project_file_stream(
    project_id: int,
    request_data: ReviewFileRequest,
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """流式审查单个或多个文件（SSE）

    实时返回审查进度和结果，每个文件完成后立即返回

    Args:
        project_id: 项目 ID
        request_data: 审查请求数据
        current_user: 当前登录用户

    Returns:
        SSE 流式响应，包含进度事件
    """

    async def review_with_progress():
        """进度生成器"""
        try:
            # 验证项目
            if project_id < 1:
                yield f"data: {json.dumps({'type': 'error', 'message': '无效的项目ID'}, ensure_ascii=False)}\n\n"
                return

            service = ProjectService()
            project = await service.get_project_detail(project_id)

            if not project:
                yield f"data: {json.dumps({'type': 'error', 'message': '项目不存在'}, ensure_ascii=False)}\n\n"
                return

            branch = request_data.branch
            file_paths = request_data.file_paths
            total_files = len(file_paths)

            # 发送开始事件
            yield f"data: {json.dumps({'type': 'start', 'total': total_files}, ensure_ascii=False)}\n\n"

            # 创建 GitLab 平台客户端
            from src.service.git_service import GitLabPlatform

            platform = GitLabPlatform(project)

            # 准备项目配置（包含自定义提示词）
            project_config = None
            if project.get("language") or project.get("architecture") or project.get("use_custom_prompt"):
                project_config = {
                    "language": project.get("language"),
                    "architecture": project.get("architecture"),
                    "use_custom_prompt": project.get("use_custom_prompt", False),
                    "custom_system_prompt": project.get("custom_system_prompt"),
                    "custom_user_prompt": project.get("custom_user_prompt"),
                }
                logger.debug(
                    f"使用项目配置: language={project_config.get('language')}, architecture={project_config.get('architecture')}, use_custom_prompt={project_config.get('use_custom_prompt')}"
                )

            # 调用代码审查器
            reviewer = CodeReviewer()

            # 在异步上下文中获取提示词上下文（避免在子线程中操作数据库）
            prompt_context = {}
            if project_config or project_id:
                try:
                    prompt_context = await reviewer._build_prompt_context(project_config, project_id)
                except Exception as e:
                    logger.warning(f"获取提示词上下文失败: {e}")

            # 定义在线程池中执行的审查函数（纯同步操作，不涉及数据库）
            def review_file_sync_stream(file_path, content, branch, project_config, prompt_context):
                """在线程池中执行的同步审查函数（流式版本，纯 LLM 调用，不操作数据库）"""
                # 构造 diff 格式的数据（用于语言检测）
                num_lines = len(content.splitlines())
                header = f"diff --git a/{file_path} b/{file_path}\nnew file mode 100644\n--- /dev/null\n+++ b/{file_path}\n@@ -0,0 +1,{num_lines} +@@\n"
                content_lines = "".join(f"+{line}\n" for line in content.splitlines())
                diff_text = header + content_lines

                # 使用 review_and_strip_code 方法进行审查（传入 prompt_context 避免内部查询数据库）
                review_result = reviewer.review_and_strip_code(
                    changes_text=diff_text,
                    commits_text=f"文件路径: {file_path}\n分支: {branch}",
                    project_config=project_config,
                    prompt_context=prompt_context,  # 传入已获取的上下文
                )

                # 解析分数
                score = CodeReviewer.parse_review_score(review_result)

                return {
                    "file_path": file_path,
                    "content": review_result,
                    "score": score,
                }

            results = []
            errors = []

            for idx, file_path in enumerate(file_paths, 1):
                # 发送进度事件
                yield f"data: {json.dumps({'type': 'progress', 'current': idx, 'total': total_files, 'file_path': file_path}, ensure_ascii=False)}\n\n"

                try:
                    # 路径遍历防护
                    if not validate_input(file_path, max_length=500):
                        error_msg = "文件路径参数非法"
                        errors.append({"file_path": file_path, "error": error_msg})
                        yield f"data: {json.dumps({'type': 'error', 'file_index': idx - 1, 'file_path': file_path, 'message': error_msg}, ensure_ascii=False)}\n\n"
                        continue

                    # 获取文件内容
                    content = platform.get_file_content(branch, file_path)
                    if not content:
                        error_msg = "无法获取文件内容"
                        errors.append({"file_path": file_path, "error": error_msg})
                        yield f"data: {json.dumps({'type': 'error', 'file_index': idx - 1, 'file_path': file_path, 'message': error_msg}, ensure_ascii=False)}\n\n"
                        continue

                    # 在线程池中执行同步的 LLM 调用，避免阻塞事件循环
                    loop = asyncio.get_running_loop()
                    result_item = await loop.run_in_executor(
                        get_global_executor(),
                        review_file_sync_stream,
                        file_path,
                        content,
                        branch,
                        project_config,
                        prompt_context,
                    )
                    results.append(result_item)

                    # 发送结果事件（单个文件完成）
                    yield f"data: {json.dumps({'type': 'result', 'file_index': idx - 1, 'data': result_item}, ensure_ascii=False)}\n\n"

                except (DatabaseError, ReviewError, ValidationError) as e:
                    logger.error(f"操作失败: {e.message}")
                    error_msg = f"审查失败: {e.message}"
                    errors.append({"file_path": file_path, "error": error_msg})
                    yield f"data: {json.dumps({'type': 'error', 'file_index': idx - 1, 'file_path': file_path, 'message': error_msg}, ensure_ascii=False)}\n\n"
                except Exception as e:
                    logger.error(f"Failed to review file {file_path}: {e}")
                    error_msg = f"审查失败: {str(e)}"
                    errors.append({"file_path": file_path, "error": error_msg})
                    yield f"data: {json.dumps({'type': 'error', 'file_index': idx - 1, 'file_path': file_path, 'message': error_msg}, ensure_ascii=False)}\n\n"

            # 保存文件审查记录到数据库
            try:
                review_service = ReviewService()

                # 合并所有文件路径
                all_file_paths = [r["file_path"] for r in results if "file_path" in r]

                # 合并审查结果
                combined_review = "\n\n".join(
                    [f"## {r.get('file_path', 'Unknown')}\n\n{r.get('content', '')}" for r in results if "content" in r]
                )

                # 计算平均分
                scores = [r.get("score", 0) for r in results if r.get("score", 0) > 0]
                avg_score = sum(scores) / len(scores) if scores else 0

                # 保存到数据库
                logger.debug(
                    f"准备保存文件审查日志: project_id={project_id}, project_name={project['name']}, files={len(all_file_paths)}"
                )
                log_id = await review_service.insert_file_review_log(
                    project_id=project_id,
                    project_name=project["name"],
                    user_id=current_user.get("username", "unknown"),
                    branch=branch,
                    file_paths=all_file_paths,
                    review_result=combined_review,
                    score=avg_score,
                    additions=0,
                    deletions=0,
                )

                logger.debug(
                    f"File review saved to database: log_id={log_id}, project={project['name']}, files={len(all_file_paths)}"
                )

                if log_id == 0:
                    logger.error("保存文件审查日志失败，log_id=0，可能数据库插入失败")

                # 生成并存储问题记录
                if log_id > 0:
                    try:
                        for result in results:
                            if "content" in result and result["content"]:
                                await reviewer.classify_and_store(
                                    raw_review=result["content"],
                                    file_path=result["file_path"],
                                    review_log_id=log_id,
                                    project_id=project_id,
                                    review_type="file",
                                    project_name=project.get("name"),
                                    branch=branch,
                                )
                        logger.debug(f"已生成并存储问题记录，log_id={log_id}")
                    except Exception as e:
                        logger.warning(f"生成问题记录失败: {e}")
                        # 不影响返回结果，只记录错误

            except Exception as e:
                logger.error(f"Failed to save file review log: {e}")
                # 不影响返回结果，只记录错误，发送警告事件
                yield f"data: {json.dumps({'type': 'warning', 'message': '审查完成但保存记录失败'}, ensure_ascii=False)}\n\n"

            # 发送完成事件
            yield f"data: {json.dumps({'type': 'done', 'total_results': len(results), 'total_errors': len(errors)}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"Failed to review project file stream: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': f'审查失败: {str(e)}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        review_with_progress(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/api/projects/{project_id}/file-review/logs", summary="获取文件审查记录")
async def get_file_review_logs(
    project_id: int,
    branch: str | None = Query(default=None, description="分支名称"),
    limit: int = Query(default=50, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE, description="限制数量"),
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取项目的文件审查记录

    Args:
        project_id: 项目 ID
        branch: 分支名称（可选）
        limit: 限制数量（最多 100）
        current_user: 当前登录用户

    Returns:
        文件审查记录列表
    """
    try:
        service = ReviewService()

        df, total = await service.get_file_review_logs(project_id=project_id, branch=branch, limit=limit)

        # 转换数据格式
        if df.empty:
            # 统一格式：使用 AppResponseModel
            return AppResponseModel.success_with_extra([], {"total": total}, "查询成功")

        # 时间戳直接返回，不格式化（由前端使用 dayjs 处理）

        # 解析 file_paths JSON
        if "file_paths" in df.columns:
            df["file_paths"] = df["file_paths"].apply(lambda x: safe_json_loads(x, []))

        # 清洗数据
        data = clean_dataframe_for_json(df)

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success_with_extra(data, {"total": total}, "查询成功")

    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取文件审查记录")
    except Exception as e:
        logger.error(f"Failed to get file review logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取文件审查记录失败",
        )


@router.get("/api/review/queue/status", summary="获取审查队列状态")
async def get_queue_status(
    current_user: dict[str, Any] = Depends(get_current_user_async),
):
    """获取当前审查队列状态

    Returns:
        队列状态信息，包括活跃审查数、队列长度、预计等待时间
    """
    try:
        status = review_queue.get_queue_status()
        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success(status, "获取成功")
    except (
        DatabaseError,
        ValidationError,
        AuthenticationError,
        GitPlatformError,
        ReviewError,
        ConfigurationError,
    ) as e:
        raise handle_exception(e, "获取队列状态")
    except Exception as e:
        logger.error(f"Failed to get queue status: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="获取队列状态失败")
