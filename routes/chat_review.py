"""
对话审查相关路由
"""
import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.service.chat_review_service import ChatReviewService
from src.utils.api_response import AppResponseModel
from src.utils.async_utils import get_global_executor
from src.utils.commit_tool_executor import CommitToolExecutor
from src.utils.error_handler import handle_exception
from src.utils.exceptions import (
    AuthenticationError,
    ConfigurationError,
    DatabaseError,
    GitPlatformError,
    ReviewError,
    ValidationError,
)
from src.utils.file_tool_executor import FileToolExecutor
from src.utils.log import logger
from src.utils.tool_definitions import FILE_CONTENT_TOOL, GET_COMMITS_TOOL

router = APIRouter()


# ==================== 请求/响应模型 ====================

class CreateSessionRequest(BaseModel):
    """创建对话会话请求模型"""
    branch: str | None = Field(default=None, description="分支名称")
    title: str | None = Field(default=None, description="会话标题")


class CreateSessionResponse(BaseModel):
    """创建对话会话响应模型"""
    session_id: str = Field(..., description="会话 ID")


class ChatSessionsResponse(BaseModel):
    """对话会话列表响应模型"""
    sessions: list[dict] = Field(default=[], description="会话列表")


class ChatHistoryResponse(BaseModel):
    """对话历史响应模型"""
    messages: list[dict] = Field(default=[], description="消息列表")


class ChatReviewRequest(BaseModel):
    """对话审查请求模型"""
    message: str = Field(..., min_length=1, description="用户消息")
    session_id: str = Field(..., description="会话 ID")


class UpdateMessageRequest(BaseModel):
    """更新消息请求模型"""
    content: str = Field(..., min_length=1, description="新消息内容")


class UpdateTagsRequest(BaseModel):
    """更新标签请求模型"""
    tags: list[str] = Field(default=[], description="标签列表")


class SearchMessagesRequest(BaseModel):
    """搜索消息请求模型"""
    keyword: str = Field(..., min_length=1, description="搜索关键词")
    limit: int = Field(default=20, ge=1, le=100, description="最大数量")


# ==================== API 路由 ====================

@router.post("/api/projects/{project_id}/chat/session", summary="创建对话会话")
async def create_chat_session(
    project_id: int,
    request_data: CreateSessionRequest,
    current_user: dict = Depends(get_current_user_async)
):
    """创建新的对话会话

    Args:
        project_id: 项目 ID
        request_data: 请求数据
        current_user: 当前登录用户

    Returns:
        会话 ID
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ChatReviewService()
        session_id = await service.create_session(
            project_id=project_id,
            user_id=current_user.get("username"),
            branch=request_data.branch,
            title=request_data.title
        )

        logger.info(f"用户 {current_user.get('username')} 创建了对话会话 {session_id}")

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({"session_id": session_id}, '创建成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "创建对话会话")
    except Exception as e:
        logger.error(f"Failed to create chat session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建对话会话失败"
        )


@router.get("/api/projects/{project_id}/chat/sessions", summary="获取对话会话列表")
async def get_chat_sessions(
    project_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """获取项目的对话会话列表

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户

    Returns:
        会话列表
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ChatReviewService()
        sessions = await service.get_user_sessions(
            project_id=project_id,
            user_id=current_user.get("username"),
            limit=50
        )

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({"sessions": sessions}, '查询成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取对话会话列表")
    except Exception as e:
        logger.error(f"Failed to get chat sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取对话会话列表失败"
        )


@router.get("/api/projects/{project_id}/chat/history/{session_id}", summary="获取对话历史")
async def get_chat_history(
    project_id: int,
    session_id: str,
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(get_current_user_async)
):
    """获取会话的历史消息（支持分页）

    Args:
        project_id: 项目 ID
        session_id: 会话 ID
        limit: 每次获取消息数量（默认50）
        offset: 偏移量（默认0）
        current_user: 当前登录用户

    Returns:
        消息历史
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="limit 必须在 1-100 之间"
            )

        if offset < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="offset 不能为负数"
            )

        service = ChatReviewService()

        # 验证会话是否存在
        session = await service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )

        # 获取消息历史（支持分页）
        messages = await service.get_session_messages(session_id, limit=limit, offset=offset)

        # 获取总消息数
        total_messages = session.get('message_count', 0)
        has_more = (offset + len(messages)) < total_messages

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({
            "messages": messages,
            "pagination": {
                "limit": limit,
                "offset": offset,
                "total": total_messages,
                "has_more": has_more
            }
        }, '查询成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取对话历史")
    except Exception as e:
        logger.error(f"Failed to get chat history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取对话历史失败"
        )


@router.post("/api/projects/{project_id}/chat/review", summary="对话审查（SSE 流式响应）")
async def chat_review_stream(
    project_id: int,
    request_data: ChatReviewRequest,
    current_user: dict = Depends(get_current_user_async)
):
    """SSE 流式对话审查

    Args:
        project_id: 项目 ID
        request_data: 请求数据（包含消息和会话 ID）
        current_user: 当前登录用户

    Returns:
        SSE 流式响应
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        message = request_data.message
        session_id = request_data.session_id

        service = ChatReviewService()

        # 验证会话是否存在
        session = await service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )

        # 获取分支信息
        branch = session.get('branch') or 'main'

        # 保存用户消息
        await service.save_message(session_id, "user", message)

        # 定义在线程池中执行的流式生成函数
        def stream_completions_sync(context, tools=None):
            """在线程池中执行的同步流式生成函数"""
            from src.llm.factory import Factory
            llm_client = Factory().getClient()
            chunks = []
            for chunk in llm_client.stream_completions(context, tools=tools):
                chunks.append(chunk)
            return chunks, llm_client

        async def generate():
            """生成 SSE 流式响应"""
            try:
                # 构建上下文（包含历史消息）
                context = service.build_context(session_id, project_id, max_messages=10)

                # 添加当前用户消息
                context.append({"role": "user", "content": message})

                # 工具定义
                tools = [FILE_CONTENT_TOOL, GET_COMMITS_TOOL]

                # 创建工具执行器
                file_executor = FileToolExecutor(project_id, branch)
                commit_executor = CommitToolExecutor(project_id, branch)

                # 【并发优化】工具调用循环（最多 5 次迭代，防止无限循环）
                max_iterations = 5
                ai_response = ""

                for iteration in range(max_iterations):
                    logger.info(f"LLM 调用迭代 {iteration + 1}/{max_iterations}")

                    # 【并发执行】使用 asyncio.gather() 并发执行所有工具调用
                    loop = asyncio.get_event_loop()

                    # 检查是否有工具调用
                    if hasattr(llm_client, 'last_tool_calls') and llm_client.last_tool_calls:
                        tool_calls = llm_client.last_tool_calls
                        logger.info(f"检测到 {len(tool_calls)} 个工具调用，准备并发执行")

                        # 创建并发任务列表
                        tasks = []

                        # 按工具类型分发到不同执行器
                        for tool_call in tool_calls:
                            function_name = tool_call.get('function', {}).get('name')

                            if function_name == 'get_file_content':
                                # 文件工具调用 - 在线程池中执行
                                task = asyncio.create_task(
                                    file_executor.execute_tool_calls,
                                    [tool_call]
                                )
                                tasks.append(task)
                                logger.info(f"创建文件工具任务: {tool_call.get('id')}")

                            elif function_name == 'get_commits':
                                # 提交历史工具调用 - 在线程池中执行
                                task = asyncio.create_task(
                                    commit_executor.execute_tool_calls,
                                    [tool_call]
                                )
                                tasks.append(task)
                                logger.info(f"创建提交历史任务: {tool_call.get('id')}")

                            else:
                                # 未知工具 - 记录错误
                                logger.warning(f"未知工具: {function_name}")
                                tool_results.append({
                                    'id': tool_call.get('id'),
                                    'success': False,
                                    'error': f"未知的工具: {function_name}"
                                })

                        # 并发等待所有工具任务完成
                        if tasks:
                            results = await asyncio.gather(*tasks, return_exceptions=True)

                            # 处理工具结果
                            for result in results:
                                if not isinstance(result, Exception):
                                    tool_results.extend(result)
                                logger.info(f"工具任务完成: {result.get('id', 'N/A')}")

                            # 将工具结果注入上下文
                            for result in tool_results:
                                if isinstance(result, dict) and result.get('success'):
                                    # 成功：添加工具响应消息
                                    context.append({
                                        "role": "tool",
                                        "content": result.get('content', ''),
                                        "tool_call_id": result['id']
                                    })
                                    logger.info(f"工具调用成功: {result['id']}")
                                elif isinstance(result, dict):
                                    error_msg = result.get('error', '工具调用失败')
                                    context.append({
                                        "role": "system",
                                        "content": f"[系统提示] {error_msg}"
                                    })
                                    logger.warning(f"工具调用失败: {error_msg}")

                    # 【LLM 调用】在线程池中执行流式生成（使用上一次工具调用结果）
                    chunks, llm_client = await loop.run_in_executor(
                        get_global_executor(),
                        stream_completions_sync,
                        context,
                        tools=None  # 不传递 tools，让 LLM 自己决定是否调用工具
                    )

                    # 流式输出结果
                    for chunk in chunks:
                        iteration_response = ""
                        for chunk in chunks:
                            iteration_response += chunk
                        ai_response += chunk
                        yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

                    logger.info(f"LLM 调用迭代 {iteration + 1} 完成，生成 {len(chunks)} 个数据块")
                    break

                # 保存 AI 响应
                if ai_response:
                    await service.save_message(session_id, "assistant", ai_response)

                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            except (DatabaseError, ValidationError, AuthenticationError,
                    GitPlatformError, ReviewError, ConfigurationError) as e:
                logger.error(f"对话审查失败: {e.message}")
                yield f"data: {json.dumps({'type': 'error', 'message': e.message}, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"Chat error: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # 禁用 Nginx 缓冲
            }
        )

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "对话审查")
    except Exception as e:
        logger.error(f"Failed to start chat stream: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="对话审查失败"
        )


@router.get("/api/projects/{project_id}/chat/latest", summary="获取最新会话")
async def get_latest_chat_session(
    project_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """获取用户的最新对话会话

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户

    Returns:
        最新会话信息
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ChatReviewService()
        session = await service.get_latest_session(
            project_id=project_id,
            user_id=current_user.get("username")
        )

        if not session:
            # 如果没有会话，返回空数据而不是 404
            return AppResponseModel.success({
                "session": None
            }, '查询成功')

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({
            "session": session
        }, '查询成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取最新会话")
    except Exception as e:
        logger.error(f"Failed to get latest session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取最新会话失败"
        )


@router.get("/api/projects/{project_id}/chat/search", summary="搜索消息")
async def search_chat_messages(
    project_id: int,
    session_id: str,
    keyword: str,
    limit: int = 20,
    current_user: dict = Depends(get_current_user_async)
):
    """搜索会话中的消息

    Args:
        project_id: 项目 ID
        session_id: 会话 ID
        keyword: 搜索关键词
        limit: 最大数量
        current_user: 当前登录用户

    Returns:
        匹配的消息列表
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        if not keyword or len(keyword.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="搜索关键词不能为空"
            )

        service = ChatReviewService()

        # 验证会话是否存在
        session = await service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )

        # 搜索消息
        messages = await service.search_messages(
            session_id=session_id,
            keyword=keyword.strip(),
            limit=min(limit, 100)
        )

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({
            "messages": messages,
            "count": len(messages)
        }, '查询成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "搜索消息")
    except Exception as e:
        logger.error(f"Failed to search messages: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="搜索消息失败"
        )


@router.put("/api/chat/messages/{message_id}", summary="编辑消息")
async def update_chat_message(
    message_id: int,
    request_data: UpdateMessageRequest,
    current_user: dict = Depends(get_current_user_async)
):
    """编辑对话消息

    Args:
        message_id: 消息 ID
        request_data: 请求数据（包含新内容）
        current_user: 当前登录用户

    Returns:
        更新结果
    """
    try:
        if message_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的消息ID"
            )

        if not request_data.content or len(request_data.content.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="消息内容不能为空"
            )

        service = ChatReviewService()

        # 验证消息是否属于当前用户
        from src.database.factory import DatabaseFactory
        db = DatabaseFactory.create_database()
        message = db.get_message_by_id(message_id)

        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )

        session = db.get_chat_session(message['session_id'])
        if not session or session['user_id'] != current_user.get("username"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权限编辑此消息"
            )

        # 只允许编辑用户自己的消息
        if message['role'] != 'user':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能编辑用户消息"
            )

        # 更新消息
        success = await service.update_message(
            message_id=message_id,
            content=request_data.content.strip()
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新消息失败"
            )

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({
            "message_id": message_id
        }, '更新成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "编辑消息")
    except Exception as e:
        logger.error(f"Failed to update message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新消息失败"
        )


@router.delete("/api/chat/messages/{message_id}", summary="删除消息")
async def delete_chat_message(
    message_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """删除对话消息

    Args:
        message_id: 消息 ID
        current_user: 当前登录用户

    Returns:
        删除结果
    """
    try:
        if message_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的消息ID"
            )

        service = ChatReviewService()

        # 验证消息是否属于当前用户
        from src.database.factory import DatabaseFactory
        db = DatabaseFactory.create_database()
        message = db.get_message_by_id(message_id)

        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )

        session = db.get_chat_session(message['session_id'])
        if not session or session['user_id'] != current_user.get("username"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权限删除此消息"
            )

        # 只允许删除用户自己的消息
        if message['role'] != 'user':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能删除用户消息"
            )

        # 删除消息
        success = await service.delete_message(message_id=message_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="删除消息失败"
            )

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({
            "message_id": message_id
        }, '删除成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "删除消息")
    except Exception as e:
        logger.error(f"Failed to delete message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除消息失败"
        )


@router.put("/api/chat/sessions/{session_id}/tags", summary="更新会话标签")
async def update_session_tags(
    session_id: str,
    request_data: UpdateTagsRequest,
    current_user: dict = Depends(get_current_user_async)
):
    """更新会话标签

    Args:
        session_id: 会话 ID
        request_data: 请求数据（包含标签列表）
        current_user: 当前登录用户

    Returns:
        更新结果
    """
    try:
        service = ChatReviewService()

        # 验证会话是否存在
        session = await service.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )

        # 验证权限
        if session['user_id'] != current_user.get("username"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权限修改此会话"
            )

        # 更新标签
        success = await service.update_session_tags(
            session_id=session_id,
            tags=request_data.tags
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="更新标签失败"
            )

        return AppResponseModel.success({
            "session_id": session_id,
            "tags": request_data.tags
        }, '更新成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "更新会话标签")
    except Exception as e:
        logger.error(f"Failed to update session tags: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新会话标签失败"
        )


@router.get("/api/projects/{project_id}/chat/tags", summary="获取所有标签")
async def get_all_tags(
    project_id: int,
    current_user: dict = Depends(get_current_user_async)
):
    """获取项目中的所有标签

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户

    Returns:
        标签列表
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ChatReviewService()
        tags = await service.get_all_tags(
            project_id=project_id,
            user_id=current_user.get("username")
        )

        return AppResponseModel.success({
            "tags": tags
        }, '查询成功')

    except HTTPException:
        raise
    except (DatabaseError, ValidationError, AuthenticationError,
            GitPlatformError, ReviewError, ConfigurationError) as e:
        raise handle_exception(e, "获取标签列表")
    except Exception as e:
        logger.error(f"Failed to get all tags: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取标签列表失败"
        )
