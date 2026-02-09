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
from src.utils.tool_definitions import FILE_CONTENT_TOOL, GET_COMMITS_TOOL
from src.utils.file_tool_executor import FileToolExecutor
from src.utils.commit_tool_executor import CommitToolExecutor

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
        session_id = service.create_session(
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
        sessions = service.get_user_sessions(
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
    current_user: dict = Depends(get_current_user_async)
):
    """获取会话的历史消息

    Args:
        project_id: 项目 ID
        session_id: 会话 ID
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

        service = ChatReviewService()

        # 验证会话是否存在
        session = service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )

        # 获取消息历史
        messages = service.get_session_messages(session_id, limit=50)

        # 统一格式：使用 AppResponseModel
        return AppResponseModel.success({"messages": messages}, '查询成功')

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
        session = service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )

        # 获取分支信息
        branch = session.get('branch') or 'main'

        # 保存用户消息
        service.save_message(session_id, "user", message)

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

                # 工具调用循环（最多 5 次迭代，防止无限循环）
                max_iterations = 5
                ai_response = ""

                for iteration in range(max_iterations):
                    logger.info(f"LLM 调用迭代 {iteration + 1}/{max_iterations}")

                    # 在线程池中执行同步的 LLM 流式调用，避免阻塞事件循环
                    loop = asyncio.get_event_loop()
                    chunks, llm_client = await loop.run_in_executor(
                        get_global_executor(),
                        stream_completions_sync,
                        context,
                        tools
                    )

                    # 流式输出结果
                    iteration_response = ""
                    for chunk in chunks:
                        iteration_response += chunk
                        ai_response += chunk
                        yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

                    # 检查是否有工具调用
                    if not hasattr(llm_client, 'last_tool_calls') or not llm_client.last_tool_calls:
                        # 没有工具调用，退出循环
                        break

                    logger.info(f"检测到 {len(llm_client.last_tool_calls)} 个工具调用")

                    # 执行工具调用（根据工具类型路由到不同执行器）
                    tool_results = []
                    for tool_call in llm_client.last_tool_calls:
                        function_name = tool_call.get('function', {}).get('name')

                        if function_name == 'get_file_content':
                            # 路由到文件工具执行器
                            results = file_executor.execute_tool_calls([tool_call])
                            tool_results.extend(results)
                        elif function_name == 'get_commits':
                            # 路由到提交历史工具执行器
                            results = commit_executor.execute_tool_calls([tool_call])
                            tool_results.extend(results)
                        else:
                            # 未知工具
                            tool_results.append({
                                'id': tool_call.get('id'),
                                'success': False,
                                'error': f"未知的工具: {function_name}"
                            })

                    # 将工具结果注入上下文
                    for result in tool_results:
                        if result['success']:
                            # 成功：添加工具响应消息
                            context.append({
                                "role": "tool",
                                "content": result['content'],
                                "tool_call_id": result['id']
                            })
                            logger.info(f"工具调用成功: {result['id']}")
                        else:
                            # 失败：添加系统错误消息
                            error_msg = result.get('error', '工具调用失败')
                            context.append({
                                "role": "system",
                                "content": f"[系统提示] {error_msg}"
                            })
                            logger.warning(f"工具调用失败: {error_msg}")

                    # 清除工具调用标记，准备下一次迭代
                    llm_client.last_tool_calls = None

                # 保存 AI 响应
                if ai_response:
                    service.save_message(session_id, "assistant", ai_response)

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
