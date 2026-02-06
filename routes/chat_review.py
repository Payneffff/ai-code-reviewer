from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import pandas as pd
import json
import os

from src.service.review_service import ReviewService
from src.service.project_service import ProjectService
from src.service.chat_review_service import ChatReviewService
from src.utils.log import logger
from src.utils.security import validate_input, validate_review_params

bp = Blueprint('chat_review', __name__)


# ==================== 对话审查相关接口 ====================

@bp.route('/api/projects/<int:project_id>/chat/session', methods=['POST'])
@jwt_required()
def create_chat_session(project_id):
    """创建新的对话会话"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        data = request.get_json()
        branch = data.get('branch', None)
        title = data.get('title', None)

        # 获取当前用户
        current_user = get_jwt_identity()

        service = ChatReviewService()
        session_id = service.create_session(
            project_id=project_id,
            user_id=current_user,
            branch=branch,
            title=title
        )

        return jsonify({'session_id': session_id}), 201

    except Exception as e:
        logger.error(f"Failed to create chat session: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/chat/sessions', methods=['GET'])
@jwt_required()
def get_chat_sessions(project_id):
    """获取项目的对话会话列表"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        # 获取当前用户
        current_user = get_jwt_identity()

        service = ChatReviewService()
        sessions = service.get_user_sessions(
            project_id=project_id,
            user_id=current_user,
            limit=50
        )

        return jsonify({'sessions': sessions}), 200

    except Exception as e:
        logger.error(f"Failed to get chat sessions: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/chat/history/<session_id>', methods=['GET'])
@jwt_required()
def get_chat_history(project_id, session_id):
    """获取会话的历史消息"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        service = ChatReviewService()

        # 验证会话是否存在
        session = service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            return jsonify({'error': '会话不存在'}), 404

        # 获取消息历史
        messages = service.get_session_messages(session_id, limit=50)

        return jsonify({'messages': messages}), 200

    except Exception as e:
        logger.error(f"Failed to get chat history: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/chat/review', methods=['POST'])
@jwt_required()
def chat_review_stream(project_id):
    """SSE 流式对话审查"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        data = request.get_json()
        message = data.get('message', '')
        session_id = data.get('session_id')

        if not message:
            return jsonify({'error': '消息不能为空'}), 400

        if not session_id:
            return jsonify({'error': '会话ID不能为空'}), 400

        # 获取当前用户
        current_user = get_jwt_identity()

        service = ChatReviewService()

        # 验证会话是否存在
        session = service.get_session(session_id)
        if not session or session['project_id'] != project_id:
            return jsonify({'error': '会话不存在'}), 404

        # 保存用户消息
        service.save_message(session_id, "user", message)

        def generate():
            try:
                # 构建上下文（包含历史消息）
                context = service.build_context(session_id, project_id, max_messages=10)

                # 添加当前用户消息
                context.append({"role": "user", "content": message})

                # 获取 LLM 客户端
                from src.llm.factory import Factory
                llm_client = Factory().getClient()

                # 流式生成
                ai_response = ""
                for chunk in llm_client.stream_completions(context):
                    ai_response += chunk
                    yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

                # 保存 AI 响应
                service.save_message(session_id, "assistant", ai_response)

                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            except Exception as e:
                logger.error(f"Chat error: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

        return Response(
            stream_with_context(generate()),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no'  # 禁用 Nginx 缓冲
            }
        )

    except Exception as e:
        logger.error(f"Failed to start chat stream: {e}")
        return jsonify({'error': str(e)}), 500

