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

bp = Blueprint('file_review', __name__)


# ==================== 文件审查相关 API ====================

@bp.route('/api/projects/<int:project_id>/branches', methods=['GET'])
@jwt_required()
def get_project_branches(project_id):
    """获取项目分支列表"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            return jsonify({'error': '项目不存在'}), 404

        # 创建 GitLab 平台客户端
        from src.service.git_service import GitLabPlatform
        platform = GitLabPlatform(project)
        branches = platform.get_branches()

        return jsonify({'branches': branches}), 200

    except Exception as e:
        logger.error(f"Failed to get project branches: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/filetree', methods=['GET'])
@jwt_required()
def get_project_filetree(project_id):
    """获取项目文件树"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        # 获取参数
        branch = request.args.get('branch', '')
        path = request.args.get('path', '')

        if not branch:
            return jsonify({'error': '分支参数不能为空'}), 400

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            return jsonify({'error': '项目不存在'}), 404

        # 创建 GitLab 平台客户端
        from src.service.git_service import GitLabPlatform
        platform = GitLabPlatform(project)
        file_tree = platform.get_file_tree(branch, path)

        return jsonify({'file_tree': file_tree}), 200

    except Exception as e:
        logger.error(f"Failed to get project filetree: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/review/file', methods=['POST'])
@jwt_required()
def review_project_file(project_id):
    """审查单个或多个文件"""
    try:
        if project_id < 1:
            return jsonify({'error': '无效的项目ID'}), 400

        # 获取参数
        data = request.get_json()
        branch = data.get('branch', '')
        file_paths = data.get('file_paths', [])

        if not branch:
            return jsonify({'error': '分支参数不能为空'}), 400
        if not file_paths or not isinstance(file_paths, list):
            return jsonify({'error': '文件路径参数不能为空'}), 400
        if len(file_paths) > 5:
            return jsonify({'error': '最多只能选择5个文件'}), 400

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            return jsonify({'error': '项目不存在'}), 404

        # 创建 GitLab 平台客户端
        from src.service.git_service import GitLabPlatform
        platform = GitLabPlatform(project)

        # 准备项目配置
        project_config = None
        if project.get('language') or project.get('architecture'):
            project_config = {
                'language': project.get('language'),
                'architecture': project.get('architecture')
            }
            logger.info(f"使用项目配置: {project_config}")

        # 调用代码审查器
        from src.utils.code_reviewer import CodeReviewer
        reviewer = CodeReviewer()

        results = []
        for file_path in file_paths:
            # 路径遍历防护
            from src.utils.security import validate_input
            if not validate_input(file_path, max_length=500):
                results.append({
                    'file_path': file_path,
                    'error': '文件路径参数非法'
                })
                continue

            # 获取文件内容
            content = platform.get_file_content(branch, file_path)
            if not content:
                results.append({
                    'file_path': file_path,
                    'error': '无法获取文件内容'
                })
                continue

            # 构造 diff 格式的数据（用于语言检测）
            import os
            ext = os.path.splitext(file_path)[1]
            diff_text = f"diff --git a/{file_path} b/{file_path}\nnew file mode 100644\n--- /dev/null\n+++ b/{file_path}\n@@ -0,0 +1,{len(content.splitlines())}@\n{''.join(f'+{line}\n' for line in content.splitlines())}"

            # 使用 review_and_strip_code 方法进行审查
            review_result = reviewer.review_and_strip_code(
                changes_text=diff_text,
                commits_text=f"文件路径: {file_path}\n分支: {branch}",
                project_config=project_config
            )

            # 解析分数
            score = CodeReviewer.parse_review_score(review_result)

            results.append({
                'file_path': file_path,
                'content': review_result,
                'score': score
            })

        # ===== 新增: 保存文件审查记录到数据库 =====
        try:
            from src.service.review_service import ReviewService
            review_service = ReviewService()

            # 获取当前用户
            current_user = get_jwt_identity()

            # 合并所有文件路径
            all_file_paths = [r['file_path'] for r in results if 'file_path' in r]

            # 合并审查结果
            combined_review = "\n\n".join([
                f"## {r.get('file_path', 'Unknown')}\n\n{r.get('content', '')}"
                for r in results if 'content' in r
            ])

            # 计算平均分
            scores = [r.get('score', 0) for r in results if r.get('score', 0) > 0]
            avg_score = sum(scores) / len(scores) if scores else 0

            # 保存到数据库
            log_id = review_service.insert_file_review_log(
                project_id=project_id,
                project_name=project['name'],
                user_id=current_user,
                branch=branch,
                file_paths=all_file_paths,
                review_result=combined_review,
                score=avg_score,
                additions=0,  # 文件审查不计算增删行数
                deletions=0
            )

            logger.info(f"File review saved to database: log_id={log_id}, project={project['name']}, files={len(all_file_paths)}")

        except Exception as e:
            logger.error(f"Failed to save file review log: {e}")
            # 不影响返回结果，只记录错误

        return jsonify({'results': results}), 200

    except Exception as e:
        logger.error(f"Failed to review project file: {e}")
        return jsonify({'error': str(e)}), 500


@bp.route('/api/projects/<int:project_id>/file-review/logs', methods=['GET'])
@jwt_required()
def get_file_review_logs(project_id):
    """获取项目的文件审查记录"""
    try:
        from src.service.review_service import ReviewService
        service = ReviewService()

        # 获取查询参数
        branch = request.args.get('branch')
        limit = int(request.args.get('limit', 50))

        # 验证 limit
        if limit > 100:
            limit = 100

        df, total = service.get_file_review_logs(
            project_id=project_id,
            branch=branch,
            limit=limit
        )

        # 转换数据格式
        if df.empty:
            return jsonify({
                'data': [],
                'total': total
            })

        # 格式化时间戳（使用 UTC 时区）
        if 'created_at' in df.columns:
            df['created_at'] = df['created_at'].apply(
                lambda ts: datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(ts, (int, float)) else ts
            )

        # 解析 file_paths JSON（如果是字符串）
        if 'file_paths' in df.columns:
            from src.utils.pandas_helper import safe_json_loads
            df['file_paths'] = df['file_paths'].apply(
                lambda x: safe_json_loads(x, [])
            )

        # 使用统一的辅助函数清洗数据（处理 NaN）
        from src.utils.pandas_helper import clean_dataframe_for_json
        data = clean_dataframe_for_json(df)

        return jsonify({
            'data': data,
            'total': total
        }), 200

    except Exception as e:
        logger.error(f"Failed to get file review logs: {e}")
        return jsonify({'error': str(e)}), 500


