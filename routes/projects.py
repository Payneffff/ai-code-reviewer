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

bp = Blueprint('projects', __name__)


# ==================== 项目相关 API ====================

@bp.route('/api/projects', methods=['GET'])
@jwt_required()
def get_projects():
    """获取项目列表"""
    try:
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        search = request.args.get('search', None)

        # 参数验证
        if page < 1:
            return jsonify({'error': '页码必须大于0'}), 400
        if page_size < 1 or page_size > 100:
            return jsonify({'error': '每页数量必须在1-100之间'}), 400

        service = ProjectService()
        result = service.list_projects(
            page=page,
            page_size=page_size,
            search=search
        )

        # 为每个项目添加实时统计信息
        for project in result['data']:
            try:
                stats = service.get_project_statistics(project['id'])
                project['review_count'] = stats.get('review_count', 0)
                project['average_score'] = stats.get('average_score', 0)
                project['developer_count'] = stats.get('author_count', 0)
            except:
                project['review_count'] = 0
                project['average_score'] = 0
                project['developer_count'] = 0

        return jsonify(result), 200

    except ValueError as e:
        logger.error(f"Invalid parameters: {e}")
        return jsonify({'error': '参数格式错误'}), 400
    except Exception as e:
        logger.error(f"Failed to get projects: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>', methods=['GET'])
@jwt_required()
def get_project_detail(project_id):
    """获取项目详情"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            return jsonify({'error': '项目不存在'}), 404

        # 添加统计信息
        stats = service.get_project_statistics(project_id)
        project['stats'] = stats

        return jsonify(project), 200

    except Exception as e:
        logger.error(f"Failed to get project detail: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/stats', methods=['GET'])
@jwt_required()
def get_project_statistics(project_id):
    """获取项目统计信息"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        service = ProjectService()
        stats = service.get_project_statistics(project_id)

        if not stats:
            return jsonify({'error': '项目不存在或无统计数据'}), 404

        return jsonify(stats), 200

    except Exception as e:
        logger.error(f"Failed to get project statistics: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/reviews', methods=['GET'])
@jwt_required()
def get_project_reviews(project_id):
    """获取特定项目的审查日志"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        # 获取项目信息以获取项目名称
        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            return jsonify({'error': '项目不存在'}), 404

        # 获取审查类型
        review_type = request.args.get('type', 'push')
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))

        # 计算偏移量
        offset = (page - 1) * page_size

        # 使用现有的 ReviewService 获取审查日志（使用数据库分页）
        review_service = ReviewService()

        if review_type == 'mr':
            df, total = review_service.get_mr_review_logs(
                project_names=[project['name']],
                limit=page_size,
                offset=offset
            )
        else:
            df, total = review_service.get_push_review_logs(
                project_names=[project['name']],
                limit=page_size,
                offset=offset
            )

        return jsonify({
            'data': df.to_dict('records') if not df.empty else [],
            'total': total,
            'page': page,
            'page_size': page_size
        }), 200

    except Exception as e:
        logger.error(f"Failed to get project reviews: {e}")
        return jsonify({'error': str(e)}), 500


