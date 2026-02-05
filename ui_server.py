"""
前端服务 - 在 5002 端口提供前端页面和 API
"""
from flask import Flask, send_from_directory, request, jsonify, Response, stream_with_context
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from urllib.parse import unquote
import os
import sys
import pandas as pd
import json

# 导入 API 相关模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.service.review_service import ReviewService
from src.service.project_service import ProjectService
from src.service.chat_review_service import ChatReviewService
from src.utils.log import logger
from src.utils.security import validate_input, validate_review_params, check_ip_whitelist

# 创建 Flask 应用
# 获取项目根目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, 'web', 'dist')

# 前端模式（保留环境变量兼容性，但默认使用 Vue）
frontend_mode = os.environ.get('FRONTEND_MODE', 'vue').lower()

# 使用 Vue 前端
if not os.path.exists(WEB_DIR):
    logger.warning(f"Vue 前端构建目录不存在: {WEB_DIR}")
    logger.info("请先运行 'cd web && npm install && npm run build' 构建前端")

ui_app = Flask(__name__, static_folder=WEB_DIR, static_url_path='')
logger.info(f"使用 Vue 前端: {WEB_DIR}")


# JWT 配置 - 从环境变量读取密钥
jwt_secret_key = os.environ.get('JWT_SECRET_KEY')

# 安全检查：如果未配置 JWT 密钥，生成警告并使用临时密钥
if not jwt_secret_key:
    logger.warning('⚠️  JWT_SECRET_KEY 未配置！使用临时密钥，生产环境请立即配置！')
    logger.warning('⚠️  配置方法: python -c "import secrets; print(secrets.token_urlsafe(32))"')
    logger.warning('⚠️  然后在 config/.env 中设置: JWT_SECRET_KEY=<生成的密钥>')
    # 生成一个临时密钥（每次重启都会变化）
    import secrets
    jwt_secret_key = secrets.token_urlsafe(32)
    logger.warning(f'⚠️  当前临时密钥: {jwt_secret_key}')

ui_app.config['JWT_SECRET_KEY'] = jwt_secret_key
ui_app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

jwt = JWTManager(ui_app)

# 配置请求大小限制
max_request_size = int(os.environ.get('MAX_REQUEST_SIZE', '10'))  # MB
ui_app.config['MAX_CONTENT_LENGTH'] = max_request_size * 1024 * 1024


# IP 白名单中间件
@ui_app.before_request
def check_whitelist():
    """在所有请求之前检查 IP 白名单（仅对 API 端点）"""
    # 仅对需要认证的 API 端点进行 IP 白名单检查
    if request.path.startswith('/api/') and request.path != '/api/auth/login':
        client_ip = request.remote_addr
        if not check_ip_whitelist(client_ip):
            logger.warning(f'IP {client_ip} 不在白名单中，拒绝访问')
            return jsonify({'error': 'Access denied'}), 403


# 认证相关接口
@ui_app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({'error': '用户名和密码不能为空'}), 400

        # 从环境变量获取配置的用户名和密码
        config_username = os.environ.get('DASHBOARD_USER', 'admin')
        config_password = os.environ.get('DASHBOARD_PASSWORD', 'admin')

        # 验证用户名和密码
        if username == config_username and password == config_password:
            # 创建访问令牌
            access_token = create_access_token(identity=username)
            return jsonify({
                'access_token': access_token,
                'username': username
            }), 200
        else:
            return jsonify({'error': '用户名或密码错误'}), 401

    except Exception as e:
        logger.error(f"Login failed: {e}")
        return jsonify({'error': '登录失败'}), 500


@ui_app.route('/api/auth/verify', methods=['GET'])
@jwt_required()
def verify_token():
    """验证 Token 有效性"""
    try:
        current_user = get_jwt_identity()
        return jsonify({
            'valid': True,
            'username': current_user
        }), 200
    except Exception as e:
        return jsonify({'valid': False}), 401


# API 路由
@ui_app.route('/api/review/logs', methods=['GET'])
@jwt_required()
def get_review_logs():
    """获取审查日志数据（支持分页）"""
    try:
        # 获取查询参数并进行验证
        review_type = request.args.get('type', 'push')  # 'mr' 或 'push'

        # 输入验证
        if review_type not in ['push', 'mr']:
            return jsonify({'error': 'Invalid review type'}), 400

        authors = request.args.getlist('authors') if request.args.get('authors') else None
        project_names = request.args.getlist('project_names') if request.args.get('project_names') else None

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
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
                limit=page_size,
                offset=offset
            )
        else:
            df, total = ReviewService().get_mr_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte,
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

        # 格式化时间戳
        if 'updated_at' in df.columns:
            df['updated_at'] = df['updated_at'].apply(
                lambda ts: datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(ts, (int, float)) else ts
            )

        # 格式化代码变更
        if 'additions' in df.columns and 'deletions' in df.columns:
            df['delta'] = df.apply(
                lambda row: f"+{int(row['additions'])}  -{int(row['deletions'])}"
                if not pd.isna(row['additions']) and not pd.isna(row['deletions'])
                else "",
                axis=1
            )
        
        # 转换为字典列表
        records = df.to_dict(orient='records')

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


@ui_app.route('/api/review/logs/<int:log_id>', methods=['GET'])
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

        # 格式化时间戳
        if 'updated_at' in detail and detail['updated_at']:
            from datetime import datetime
            detail['updated_at'] = datetime.fromtimestamp(
                detail['updated_at']
            ).strftime("%Y-%m-%d %H:%M:%S")

        if 'created_at' in detail and detail['created_at']:
            from datetime import datetime
            detail['created_at'] = datetime.fromtimestamp(
                detail['created_at']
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


@ui_app.route('/api/review/stats', methods=['GET'])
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
            df = ReviewService().get_push_review_logs(
                authors=authors,
                project_names=project_names,
                updated_at_gte=updated_at_gte,
                updated_at_lte=updated_at_lte
            )
        else:
            df = ReviewService().get_mr_review_logs(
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
            author_code_lines = author_code_lines_df.to_dict(orient='records')
        
        return jsonify({
            'project_counts': project_counts.to_dict(orient='records'),
            'project_scores': project_scores.to_dict(orient='records'),
            'author_counts': author_counts.to_dict(orient='records'),
            'author_scores': author_scores.to_dict(orient='records'),
            'author_code_lines': author_code_lines
        })
    except Exception as e:
        logger.error(f"Failed to get review stats: {e}")
        return jsonify({'error': str(e)}), 500


@ui_app.route('/api/review/trends', methods=['GET'])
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


@ui_app.route('/api/projects/<project_name>/quality-summary', methods=['GET'])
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


@ui_app.route('/api/authors/<author>/performance', methods=['GET'])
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


@ui_app.route('/api/review/filter-options', methods=['GET'])
@jwt_required()
def get_filter_options():
    """获取所有可用的筛选选项（用户名和项目名）"""
    try:
        review_type = request.args.get('type', 'push')
        
        # 获取所有数据（不应用任何筛选条件）
        if review_type == 'push':
            df = ReviewService().get_push_review_logs()
        else:
            df = ReviewService().get_mr_review_logs()
        
        # 提取唯一的用户名和项目名
        authors = []
        project_names = []
        
        if not df.empty:
            authors = sorted(df['author'].dropna().unique().tolist())
            project_names = sorted(df['project_name'].dropna().unique().tolist())
        
        return jsonify({
            'authors': authors,
            'project_names': project_names
        })
    except Exception as e:
        logger.error(f"Failed to get filter options: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== 项目相关 API ====================

@ui_app.route('/api/projects', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>/stats', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>/reviews', methods=['GET'])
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

        # 使用现有的 ReviewService 获取审查日志
        review_service = ReviewService()

        if review_type == 'mr':
            df = review_service.get_mr_review_logs(project_names=[project['name']])
        else:
            df = review_service.get_push_review_logs(project_names=[project['name']])

        # 分页处理
        total = len(df)
        start = (page - 1) * page_size
        end = start + page_size
        page_df = df.iloc[start:end] if start < total else pd.DataFrame()

        return jsonify({
            'data': page_df.to_dict('records') if not page_df.empty else [],
            'total': total,
            'page': page,
            'page_size': page_size
        }), 200

    except Exception as e:
        logger.error(f"Failed to get project reviews: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== 文件审查相关 API ====================

@ui_app.route('/api/projects/<int:project_id>/branches', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>/filetree', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>/review/file', methods=['POST'])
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
                commits_text=f"文件路径: {file_path}\n分支: {branch}"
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
                project_name=project.name,
                user_id=current_user,
                branch=branch,
                file_paths=all_file_paths,
                review_result=combined_review,
                score=avg_score,
                additions=0,  # 文件审查不计算增删行数
                deletions=0
            )

            logger.info(f"File review saved to database: log_id={log_id}, project={project.name}, files={len(all_file_paths)}")

        except Exception as e:
            logger.error(f"Failed to save file review log: {e}")
            # 不影响返回结果，只记录错误

        return jsonify({'results': results}), 200

    except Exception as e:
        logger.error(f"Failed to review project file: {e}")
        return jsonify({'error': str(e)}), 500


@ui_app.route('/api/projects/<int:project_id>/file-review/logs', methods=['GET'])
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

        df = service.get_file_review_logs(
            project_id=project_id,
            branch=branch,
            limit=limit
        )

        # 转换数据格式
        if df.empty:
            return jsonify({
                'data': [],
                'total': 0
            })

        # 格式化时间戳
        if 'created_at' in df.columns:
            df['created_at'] = df['created_at'].apply(
                lambda ts: datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(ts, (int, float)) else ts
            )

        # 解析 file_paths JSON
        if 'file_paths' in df.columns:
            import json
            df['file_paths'] = df['file_paths'].apply(
                lambda x: json.loads(x) if x else []
            )

        return jsonify({
            'data': df.to_dict(orient='records'),
            'total': len(df)
        }), 200

    except Exception as e:
        logger.error(f"Failed to get file review logs: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== 对话审查相关接口 ====================

@ui_app.route('/api/projects/<int:project_id>/chat/session', methods=['POST'])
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


@ui_app.route('/api/projects/<int:project_id>/chat/sessions', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>/chat/history/<session_id>', methods=['GET'])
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


@ui_app.route('/api/projects/<int:project_id>/chat/review', methods=['POST'])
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


# ==================== 通知配置相关接口 ====================

@ui_app.route('/api/settings/notification', methods=['GET'])
@jwt_required()
def get_notification_settings():
    """获取通知配置"""
    try:
        settings = {
            'dingtalk': {
                'enabled': os.environ.get('DINGTALK_ENABLED', '0') == '1',
                'webhook_url': os.environ.get('DINGTALK_WEBHOOK_URL', ''),
                'webhook_urls': {
                    k: v for k, v in os.environ.items()
                    if k.startswith('DINGTALK_WEBHOOK_URL_') and k != 'DINGTALK_WEBHOOK_URL_'
                }
            },
            'wecom': {
                'enabled': os.environ.get('WECOM_ENABLED', '0') == '1',
                'webhook_url': os.environ.get('WECOM_WEBHOOK_URL', ''),
                'webhook_urls': {
                    k: v for k, v in os.environ.items()
                    if k.startswith('WECOM_WEBHOOK_URL_') and k != 'WECOM_WEBHOOK_URL_'
                }
            },
            'feishu': {
                'enabled': os.environ.get('FEISHU_ENABLED', '0') == '1',
                'webhook_url': os.environ.get('FEISHU_WEBHOOK_URL', ''),
                'webhook_urls': {
                    k: v for k, v in os.environ.items()
                    if k.startswith('FEISHU_WEBHOOK_URL_') and k != 'FEISHU_WEBHOOK_URL_'
                }
            }
        }
        return jsonify(settings), 200
    except Exception as e:
        logger.error(f"Failed to get notification settings: {e}")
        return jsonify({'error': str(e)}), 500


@ui_app.route('/api/settings/notification/test', methods=['POST'])
@jwt_required()
def test_notification():
    """测试通知发送"""
    try:
        data = request.get_json()
        platform = data.get('platform', 'dingtalk')  # dingtalk, wecom, feishu
        webhook_url = data.get('webhook_url')
        msg_type = data.get('msg_type', 'text')
        title = data.get('title', '测试消息')

        if not webhook_url:
            return jsonify({'error': 'webhook_url 不能为空'}), 400

        # 导入通知模块
        from src.utils.messaging.dingtalk import DingTalkNotifier
        from src.utils.messaging.wecom import WeComNotifier
        from src.utils.messaging.feishu import FeishuNotifier

        # 发送测试消息
        content = "这是一条测试消息，如果您收到此消息，说明通知配置成功！"

        if platform == 'dingtalk':
            notifier = DingTalkNotifier(webhook_url=webhook_url)
            notifier.send_message(content=content, msg_type=msg_type, title=title)
        elif platform == 'wecom':
            notifier = WeComNotifier(webhook_url=webhook_url)
            notifier.send_message(content=content, msg_type=msg_type, title=title)
        elif platform == 'feishu':
            notifier = FeishuNotifier(webhook_url=webhook_url)
            notifier.send_message(content=content, msg_type=msg_type, title=title)
        else:
            return jsonify({'error': f'不支持的平台: {platform}'}), 400

        return jsonify({'message': '测试消息已发送'}), 200
    except Exception as e:
        logger.error(f"Failed to send test notification: {e}")
        return jsonify({'error': str(e)}), 500


# 前端路由 - 必须在 API 路由之后定义，避免冲突
@ui_app.route('/')
def index():
    """提供前端页面"""
    return send_from_directory(WEB_DIR, 'index.html')

@ui_app.route('/<path:path>')
def serve_static(path):
    """
    提供静态文件（安全增强版）

    安全措施：
    1. 使用 os.path.abspath 和 realpath 防止路径遍历
    2. URL 解码后再次检查
    3. 限制可访问的文件类型
    4. 检查符号链接
    """
    # 排除 API 路由
    if path.startswith('api/'):
        return None

    try:
        # URL 解码（防止 %2e%2e%2f 等编码绕过）
        decoded_path = unquote(path)

        # 安全的路径拼接，防止路径遍历攻击
        # 移除开头的斜杠并拼接路径
        if decoded_path.startswith('/'):
            decoded_path = decoded_path[1:]

        safe_path = os.path.abspath(os.path.join(WEB_DIR, decoded_path))

        # 检查路径是否在 WEB_DIR 内（防止路径遍历）
        real_dir = os.path.realpath(WEB_DIR)
        real_path = os.path.realpath(safe_path)

        if not real_path.startswith(real_dir):
            logger.warning(f"Path traversal attempt detected: {path}")
            return None, 403

        # 检查文件是否存在
        if not os.path.exists(safe_path):
            return None, 404

        # 检查是否为文件（不允许目录遍历）
        if not os.path.isfile(safe_path):
            return None, 404

        # 限制可访问的文件类型（防止访问敏感文件）
        allowed_extensions = {
            '.html', '.htm', '.css', '.js', '.json', '.png', '.jpg', '.jpeg',
            '.gif', '.svg', '.ico', '.woff', '.woff2', '.ttf', '.eot',
            '.map', '.txt', '.md', '.xml', '.webmanifest'
        }
        file_ext = os.path.splitext(safe_path)[1].lower()
        if file_ext not in allowed_extensions:
            logger.warning(f"Attempted to access forbidden file type: {path} ({file_ext})")
            return None, 403

        # 检查文件大小（防止大文件下载攻击，从环境变量读取）
        file_size = os.path.getsize(safe_path)
        max_file_size = int(os.environ.get('MAX_FILE_SIZE', '50'))  # MB，默认 50MB
        MAX_FILE_SIZE = max_file_size * 1024 * 1024
        if file_size > MAX_FILE_SIZE:
            logger.warning(f"File too large: {path} ({file_size} bytes)")
            return None, 403

        # 所有检查通过，返回文件
        return send_from_directory(WEB_DIR, decoded_path)

    except Exception as e:
        logger.error(f"Error serving static file {path}: {e}")
        return None, 500

if __name__ == '__main__':
    port = int(os.environ.get('UI_PORT', 5002))
    ui_app.run(host='0.0.0.0', port=port, debug=False)

