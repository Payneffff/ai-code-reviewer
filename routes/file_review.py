"""
文件审查相关路由
"""
import os
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from dependencies import get_current_user_async
from src.service.project_service import ProjectService
from src.service.review_service import ReviewService
from src.utils.code_reviewer import CodeReviewer
from src.utils.log import logger
from src.utils.pandas_helper import clean_dataframe_for_json, safe_json_loads
from src.utils.security import validate_input

router = APIRouter()


# ==================== 请求/响应模型 ====================

class ReviewFileRequest(BaseModel):
    """文件审查请求模型"""
    branch: str = Field(..., description="分支名称")
    file_paths: List[str] = Field(..., min_items=1, max_items=5, description="文件路径列表（最多5个）")


class ReviewFileResponse(BaseModel):
    """文件审查响应模型"""
    results: List[dict] = Field(..., description="审查结果列表")


class FileReviewLogsResponse(BaseModel):
    """文件审查记录响应模型"""
    data: List[dict] = Field(default=[], description="审查记录列表")
    total: int = Field(..., description="总数")


# ==================== API 路由 ====================

@router.get("/api/projects/{project_id}/branches", summary="获取项目分支列表")
async def get_project_branches(
    project_id: int,
    current_user: str = Depends(get_current_user_async)
):
    """获取项目分支列表

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户

    Returns:
        分支列表
    """
    try:
        if project_id < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )

        # 创建 GitLab 平台客户端
        from src.service.git_service import GitLabPlatform
        platform = GitLabPlatform(project)
        branches = platform.get_branches()

        return {'branches': branches}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get project branches: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/api/projects/{project_id}/filetree", summary="获取项目文件树")
async def get_project_filetree(
    project_id: int,
    branch: str = Query(..., description="分支名称"),
    path: str = Query(default="", description="文件路径"),
    current_user: str = Depends(get_current_user_async)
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
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )

        # 创建 GitLab 平台客户端
        from src.service.git_service import GitLabPlatform
        platform = GitLabPlatform(project)
        file_tree = platform.get_file_tree(branch, path)

        return {'file_tree': file_tree}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get project filetree: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/api/projects/{project_id}/review/file", response_model=ReviewFileResponse, summary="审查文件")
async def review_project_file(
    project_id: int,
    request_data: ReviewFileRequest,
    current_user: str = Depends(get_current_user_async)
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
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的项目ID"
            )

        branch = request_data.branch
        file_paths = request_data.file_paths

        service = ProjectService()
        project = service.get_project_detail(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="项目不存在"
            )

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
        reviewer = CodeReviewer()

        results = []
        for file_path in file_paths:
            # 路径遍历防护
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

        # 保存文件审查记录到数据库
        try:
            review_service = ReviewService()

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
                additions=0,
                deletions=0
            )

            logger.info(f"File review saved to database: log_id={log_id}, project={project['name']}, files={len(all_file_paths)}")

        except Exception as e:
            logger.error(f"Failed to save file review log: {e}")
            # 不影响返回结果，只记录错误

        return {'results': results}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to review project file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/api/projects/{project_id}/file-review/logs", response_model=FileReviewLogsResponse, summary="获取文件审查记录")
async def get_file_review_logs(
    project_id: int,
    branch: Optional[str] = Query(default=None, description="分支名称"),
    limit: int = Query(default=50, ge=1, le=100, description="限制数量"),
    current_user: str = Depends(get_current_user_async)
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

        df, total = service.get_file_review_logs(
            project_id=project_id,
            branch=branch,
            limit=limit
        )

        # 转换数据格式
        if df.empty:
            return {
                'data': [],
                'total': total
            }

        # 格式化时间戳
        if 'created_at' in df.columns:
            df['created_at'] = df['created_at'].apply(
                lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(ts, (int, float)) else ts
            )

        # 解析 file_paths JSON
        if 'file_paths' in df.columns:
            df['file_paths'] = df['file_paths'].apply(
                lambda x: safe_json_loads(x, [])
            )

        # 清洗数据
        data = clean_dataframe_for_json(df)

        return {
            'data': data,
            'total': total
        }

    except Exception as e:
        logger.error(f"Failed to get file review logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
