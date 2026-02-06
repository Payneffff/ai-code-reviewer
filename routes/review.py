from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timezone
import pandas as pd
import json
import os

from src.service.review_service import ReviewService
from src.service.project_service import ProjectService
from src.service.chat_review_service import ChatReviewService
from src.utils.log import logger
from src.utils.security import validate_input, validate_review_params

bp = Blueprint('review', __name__)


# API 路由
@bp.route('/api/review/logs', methods=['GET'])
@jwt_required()
def get_review_logs():
    """获取审查日志数据（支持分页）"""
    try:
        # 获取查询参数并进行验证
        review_type = request.args.get('type', 'push')  # 'mr' 或 'push' 或 'file'

        # 输入验证
        if review_type not in ['push', 'mr', 'file']:
            return jsonify({'error': 'Invalid review type'}), 400

        authors = request.args.getlist('authors') if request.args.get('authors') else None
        project_names = request.args.getlist('project_names') if request.args.get('project_names') else None
        user_ids = request.args.getlist('user_ids') if request.args.get('user_ids') else None
        status = request.args.get('status')

        if status and status not in ['pending', 'processed']:
            return jsonify({'error': 'Invalid status parameter'}), 400

        # 分页参数
        try:
            page = int(request.args.get('page', 1))
            page_size = int(request.args.get('page_size', 20))

            # 验证分页参数
            if page < 1:
                page = 1
            if page_size < 1 or page_size > 100:
                page_size = 20

            offset = (page - 1) * page_size
        except ValueError:
            return jsonify({'error': 'Invalid pagination parameters'}), 400

        # 验证 author 和 project_name 参数
        if authors:
            for author in authors:
                if not validate_input(author, max_length=100):
                    logger.warning(f'Invalid author parameter: {author}')
                    return jsonify({'error': 'Invalid author parameter'}), 400

        if project_names:
            for project_name in project_names:
                if not validate_input(project_name, max_length=200):
                    logger.warning(f'Invalid project_name parameter: {project_name}')
                    return jsonify({'error': 'Invalid project_name parameter'}), 400

        # 时间范围
        updated_at_gte = request.args.get('updated_at_gte')
        updated_at_lte = request.args.get('updated_at_lte')

        if updated_at_gte:
            try:
                updated_at_gte = int(updated_at_gte)
            except ValueError:
                return jsonify({'error': 'Invalid updated_at_gte parameter'}), 400
        else:
            updated_at_gte = None

        if updated_at_lte:
            try:
                updated_at_lte = int(updated_at_lte)
            except ValueError:
                return jsonify({'error': 'Invalid updated_at_lte parameter'}), 400
        else:
            updated_at_lte = None

        # 根据类型获取数据（支持分页）
        if review_type == 'push':
            df, total = ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset
            )
        elif review_type == 'mr':
            df, total = ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                status=status,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset
            )
        else:  # file
            df, total = ReviewService().get_file_review_logs(
                user_id=user_ids[0] if user_ids else None,
                status=status,
                limit=page_size,
                offset=offset
            )

        # 转换数据格式
        if df.empty:
            return jsonify({
                'data': [],
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size if total > 0 else 0,
                'average_score': 0
            })

        # 格式化时间戳（使用 UTC 时间）
        timestamp_column = 'created_at' if review_type == 'file' else 'updated_at'
        if timestamp_column in df.columns:
            df[timestamp_column] = df[timestamp_column].apply(
                lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(ts, (int, float)) and ts > 0 else ts
            )

        # 格式化代码变更
        if 'additions' in df.columns and 'deletions' in df.columns:
            df['delta'] = df.apply(
                lambda row: f"+{int(row['additions'])}  -{int(row['deletions'])}"
                if not pd.isna(row['additions']) and not pd.isna(row['deletions'])
                else "",
                axis=1
            )

        # 使用统一的辅助函数清洗数据（处理 NaN）
        from src.utils.pandas_helper import clean_dataframe_for_json
        records = clean_dataframe_for_json(df)

        # 计算统计信息
        average_score = df['score'].mean() if 'score' in df.columns and not df.empty else 0

        # 计算总页数
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        return jsonify({
            'data': records,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': total_pages,
            'average_score': float(average_score) if not pd.isna(average_score) else 0
        })
    except Exception as e:
        logger.error(f"Failed to get review logs: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/review/logs/<int:log_id>', methods=['GET'])
@jwt_required()
def get_review_log_detail(log_id):
    """获取审查记录详情

    Query Params:
        type: 审查类型 ('mr', 'push', 'file')
    """
    try:
        review_type = request.args.get('type', 'mr')

        if review_type not in ['mr', 'push', 'file']:
            return jsonify({'error': 'Invalid review type'}), 400

        from src.service.review_service import ReviewService
        service = ReviewService()

        detail = service.get_review_log_detail(review_type, log_id)

        if not detail:
            return jsonify({'error': 'Review log not found'}), 404

        # 格式化时间戳（使用 UTC 时间）
        if 'updated_at' in detail and detail['updated_at']:
            detail['updated_at'] = datetime.fromtimestamp(
                detail['updated_at'], tz=timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")

        if 'created_at' in detail and detail['created_at']:
            detail['created_at'] = datetime.fromtimestamp(
                detail['created_at'], tz=timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")

        # 解析 file_paths JSON（如果是文件审查）
        if review_type == 'file' and 'file_paths' in detail:
            try:
                import json
                detail['file_paths'] = json.loads(detail['file_paths'])
            except:
                detail['file_paths'] = []

        return jsonify(detail), 200

    except Exception as e:
        logger.error(f"Failed to get review log detail: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/review/logs/<int:log_id>/status', methods=['PUT'])
@jwt_required()
def update_review_log_status(log_id):
    """更新审查日志的处理状态

    Request Body:
        type: 审查类型 ('mr', 'push', 'file')
        status: 状态 ('pending', 'processed')
        process_note: 处理备注（可选）

    Headers:
        Authorization: JWT token (处理人信息从 token 中获取)
    """
    try:
        data = request.get_json()
        review_type = data.get('type', 'mr')
        status = data.get('status', 'processed')
        process_note = data.get('process_note', '')

        # 验证审查类型
        if review_type not in ['mr', 'push', 'file']:
            return jsonify({'error': 'Invalid review type'}), 400

        # 验证状态
        if status not in ['pending', 'processed']:
            return jsonify({'error': 'Invalid status. Must be "pending" or "processed"'}), 400

        # 获取当前用户作为处理人
        processed_by = get_jwt_identity()

        if not processed_by:
            return jsonify({'error': 'Unable to identify user'}), 401

        # 更新状态
        success = ReviewService().update_review_log_status(
            review_type=review_type,
            log_id=log_id,
            status=status,
            processed_by=processed_by,
            process_note=process_note
        )

        if success:
            return jsonify({
                'message': 'Status updated successfully',
                'log_id': log_id,
                'status': status,
                'processed_by': processed_by
            }), 200
        else:
            return jsonify({'error': 'Failed to update status or log not found'}), 404

    except Exception as e:
        logger.error(f"Failed to update review log status: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/review/stats', methods=['GET'])
@jwt_required()
def get_review_stats():
    """获取统计数据用于图表"""
    try:
        review_type = request.args.get('type', 'push')
        authors = request.args.getlist('authors') if request.args.get('authors') else None
        project_names = request.args.getlist('project_names') if request.args.get('project_names') else None
        updated_at_gte = request.args.get('updated_at_gte')
        updated_at_lte = request.args.get('updated_at_lte')
        
        if updated_at_gte:
            updated_at_gte = int(updated_at_gte)
        else:
            updated_at_gte = None
            
        if updated_at_lte:
            updated_at_lte = int(updated_at_lte)
        else:
            updated_at_lte = None
        
        if review_type == 'push':
            df, _ = ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte
            )
        else:
            df, _ = ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte
            )

        if df.empty:
            return jsonify({
                'project_counts': [],
                'project_scores': [],
                'author_counts': [],
                'author_scores': [],
                'author_code_lines': []
            })
        
        # 项目提交次数
        project_counts = df['project_name'].value_counts().reset_index()
        project_counts.columns = ['name', 'count']
        
        # 项目平均分数
        project_scores = df.groupby('project_name')['score'].mean().reset_index()
        project_scores.columns = ['name', 'average_score']
        
        # 人员提交次数
        author_counts = df['author'].value_counts().reset_index()
        author_counts.columns = ['name', 'count']
        
        # 人员平均分数
        author_scores = df.groupby('author')['score'].mean().reset_index()
        author_scores.columns = ['name', 'average_score']
        
        # 人员代码行数
        author_code_lines = []
        if 'additions' in df.columns and 'deletions' in df.columns:
            df['total_lines'] = df['additions'] + df['deletions']
            author_code_lines_df = df.groupby('author')['total_lines'].sum().reset_index()
            author_code_lines_df.columns = ['name', 'code_lines']

        # 使用统一的辅助函数清洗数据（处理 NaN）
        from src.utils.pandas_helper import clean_dataframe_for_json

        return jsonify({
            'project_counts': clean_dataframe_for_json(project_counts),
            'project_scores': clean_dataframe_for_json(project_scores),
            'author_counts': clean_dataframe_for_json(author_counts),
            'author_scores': clean_dataframe_for_json(author_scores),
            'author_code_lines': clean_dataframe_for_json(author_code_lines_df) if 'additions' in df.columns and 'deletions' in df.columns else []
        })
    except Exception as e:
        logger.error(f"Failed to get review stats: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/review/trends', methods=['GET'])
@jwt_required()
def get_review_trends():
    """获取审查趋势分析数据"""
    try:
        from src.service.trend_service import TrendService

        # 获取查询参数
        project_names = request.args.getlist('project_names') if request.args.get('project_names') else None
        days = int(request.args.get('days', 30))
        interval = request.args.get('interval', 'daily')

        # 参数验证
        if interval not in ['daily', 'weekly']:
            return jsonify({'error': 'Invalid interval. Must be daily or weekly'}), 400

        if days > 365:
            return jsonify({'error': 'Days cannot exceed 365'}), 400

        trend_service = TrendService()
        data = trend_service.get_review_trends(
            project_names=project_names,
            days=days,
            interval=interval
        )

        return jsonify(data), 200

    except Exception as e:
        logger.error(f"Failed to get review trends: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<project_name>/quality-summary', methods=['GET'])
@jwt_required()
def get_project_quality_summary(project_name):
    """获取项目质量摘要"""
    try:
        from src.service.trend_service import TrendService

        days = int(request.args.get('days', 30))

        trend_service = TrendService()
        data = trend_service.get_project_quality_summary(
            project_name=project_name,
            days=days
        )

        return jsonify(data), 200

    except Exception as e:
        logger.error(f"Failed to get project quality summary: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/authors/<author>/performance', methods=['GET'])
@jwt_required()
def get_author_performance(author):
    """获取作者绩效统计"""
    try:
        from src.service.trend_service import TrendService

        days = int(request.args.get('days', 30))

        trend_service = TrendService()
        data = trend_service.get_author_performance(
            author=author,
            days=days
        )

        return jsonify(data), 200

    except Exception as e:
        logger.error(f"Failed to get author performance: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/review/filter-options', methods=['GET'])
@jwt_required()
def get_filter_options():
    """获取所有可用的筛选选项（用户名和项目名）"""
    try:
        review_type = request.args.get('type', 'push')

        # 获取所有数据（不应用任何筛选条件）
        if review_type == 'push':
            df, _ = ReviewService().get_push_review_logs()
        elif review_type == 'mr':
            df, _ = ReviewService().get_mr_review_logs()
        else:  # file
            df, _ = ReviewService().get_file_review_logs()

        # 提取唯一的用户名和项目名
        authors = []
        project_names = []

        if not df.empty:
            # 文件审查使用 user_id，其他使用 author
            if review_type == 'file':
                authors = sorted(df['user_id'].dropna().unique().tolist())
            else:
                authors = sorted(df['author'].dropna().unique().tolist())
            project_names = sorted(df['project_name'].dropna().unique().tolist())

        return jsonify({
            'authors': authors,
            'project_names': project_names
        })
    except Exception as e:
        logger.error(f"Failed to get filter options: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/review/statistics', methods=['GET'])
@jwt_required()
def get_statistics():
    """获取多维度统计分析数据"""
    try:
        from src.service.trend_service import TrendService

        dimension = request.args.get('dimension', 'overview')
        days = int(request.args.get('days', 30))
        limit = int(request.args.get('limit', 10))
        interval = request.args.get('interval', 'daily')

        if days > 365:
            return jsonify({'error': 'Days cannot exceed 365'}), 400
        if limit > 100:
            return jsonify({'error': 'Limit cannot exceed 100'}), 400
        if interval not in ['daily', 'weekly']:
            return jsonify({'error': 'Invalid interval. Must be daily or weekly'}), 400

        trend_service = TrendService()

        if dimension == 'overview':
            data = trend_service.get_statistics_overview(days=days)
        elif dimension == 'score_distribution':
            data = trend_service.get_score_distribution(days=days)
        elif dimension == 'review_types':
            data = trend_service.get_review_types_stats(days=days)
        elif dimension == 'projects':
            data = trend_service.get_project_rankings(days=days, limit=limit)
        elif dimension == 'developers':
            data = trend_service.get_developer_rankings(days=days, limit=limit)
        elif dimension == 'branches':
            data = trend_service.get_branch_stats(days=days, limit=limit)
        elif dimension == 'time':
            data = trend_service.get_time_analysis(days=days)
        elif dimension == 'code_trends':
            data = trend_service.get_code_trends(days=days, interval=interval)
        else:
            return jsonify({'error': f'Invalid dimension: {dimension}'}), 400

        return jsonify({
            'dimension': dimension,
            'days': days,
            'data': data
        }), 200

    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        return jsonify({'error': str(e)}), 500


