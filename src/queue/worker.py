import os
import traceback
from datetime import datetime, timezone

from src.database import MergeRequestReviewData, PushReviewData
from src.database.factory import mark_as_subprocess
from src.gitlab.webhook_handler import MergeRequestHandler, PushHandler, filter_changes
from src.service.project_service import ProjectService
from src.service.review_service import ReviewService
from src.utils.code_reviewer import CodeReviewer
from src.utils.log import logger
from src.utils.messaging import send_notification


def _init_subprocess_db():
    """初始化子进程数据库连接"""
    mark_as_subprocess()


async def _send_push_notification(data: PushReviewData, review_log_id: int = None):
    """发送 Push 审查完成通知

    Args:
        data: Push 审查数据
        review_log_id: 审查日志 ID，如果提供则不再插入新记录
    """
    im_msg = f"### 【代码审查】{data.project_name}: Push\n\n"
    im_msg += "#### 提交记录:\n"

    commits = getattr(data, "commits", []) or []
    for commit in commits:
        message = commit.get("message", "").strip()
        author = commit.get("author", "Unknown Author")
        timestamp = commit.get("timestamp", "")
        url = commit.get("url", "#")
        im_msg += (
            f"- **提交信息**: {message}\n- **提交者**: {author}\n- **时间**: {timestamp}\n- [查看提交详情]({url})\n\n"
        )

    if data.review_result:
        im_msg += f"#### 审查结果: \n {data.review_result}\n\n"

    webhook_data = getattr(data, "webhook_data", None) or {}
    url_slug = getattr(data, "url_slug", "") or ""
    send_notification(
        content=im_msg,
        msg_type="markdown",
        title=f"{data.project_name} Push Event",
        project_name=data.project_name,
        url_slug=url_slug,
        webhook_data=webhook_data,
    )

    # 只有在没有 review_log_id 时才插入新记录（兼容旧流程）
    if not review_log_id:
        await ReviewService().insert_push_review_log(data)


async def _send_merge_request_notification(data: MergeRequestReviewData):
    """发送 MR 审查完成通知"""
    im_msg = f"""
### 【代码审查】{data.project_name}: Merge Request

#### 合并请求信息:
- **提交者:** {data.author}

- **源分支**: {data.source_branch}
- **目标分支**: {data.target_branch}
- **更新时间**: {data.updated_at}
- **提交信息:** {data.commit_messages}

- [查看合并详情]({data.url})

- **审查结果:**

{data.review_result}
    """
    webhook_data = getattr(data, "webhook_data", None) or {}
    url_slug = getattr(data, "url_slug", "") or ""
    send_notification(
        content=im_msg,
        msg_type="markdown",
        title="Merge Request Review",
        project_name=data.project_name,
        url_slug=url_slug,
        webhook_data=webhook_data,
    )

    await ReviewService().insert_mr_review_log(data)


async def get_project_config(project_name: str) -> dict:
    """获取项目配置信息"""
    try:
        project_service = ProjectService()
        project = await project_service.get_project_detail(project_name)

        if project and (project.get("language") or project.get("architecture")):
            config = {"language": project.get("language"), "architecture": project.get("architecture")}
            logger.info(f"获取到项目配置: {config}")
            return config

        logger.info(f"项目 {project_name} 未配置语言和架构信息，将使用自动检测")
        return None
    except Exception as e:
        logger.error(
            "获取项目配置失败",
            exc_info=True,
            extra={
                "extra_data": {
                    "project_name": project_name,
                    "error_type": type(e).__name__,
                }
            },
        )
        return None


async def handle_push_event(webhook_data: dict, gitlab_token: str, gitlab_url: str, gitlab_url_slug: str):
    _init_subprocess_db()
    push_review_enabled = os.environ.get("PUSH_REVIEW_ENABLED", "0") == "1"

    try:
        project_service = ProjectService()
        project_id = await project_service.create_or_update_project(webhook_data, platform="gitlab")
        logger.info(f"Project {webhook_data.get('project', {}).get('name')} updated (ID: {project_id})")
    except Exception as e:
        logger.error(
            "更新项目信息失败",
            exc_info=True,
            extra={
                "extra_data": {
                    "project_name": webhook_data.get("project", {}).get("name"),
                    "error_type": type(e).__name__,
                }
            },
        )
        project_id = 0

    try:
        from src.service.user_service import get_user_service

        user_service = get_user_service()

        commits = webhook_data.get("commits", [])
        for commit in commits:
            user_id = await user_service.auto_register_from_commit(
                commit_data=commit, project_id=project_id, gitlab_url=gitlab_url
            )
            if user_id:
                logger.debug(f"Auto-registered user from commit: {user_id}")

    except Exception as e:
        logger.error(
            "自动注册用户失败",
            exc_info=True,
            extra={
                "extra_data": {
                    "project_id": project_id,
                    "error_type": type(e).__name__,
                }
            },
        )

    try:
        handler = PushHandler(webhook_data, gitlab_token, gitlab_url)
        logger.info("Push Hook event received")
        commits = handler.get_push_commits()
        if not commits:
            logger.error(
                "获取提交信息失败",
                exc_info=True,
                extra={
                    "extra_data": {
                        "project_name": webhook_data.get("project", {}).get("name"),
                        "branch": handler.branch_name if hasattr(handler, "branch_name") else None,
                    }
                },
            )
            return

        review_result = None
        score = 0
        additions = 0
        deletions = 0
        review_log_id = 0

        if push_review_enabled:
            changes = handler.get_push_changes()
            logger.info("changes: %s", changes)
            changes = filter_changes(changes)
            if not changes:
                logger.info("未检测到PUSH代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS，跳过审查和推送。")
                return

            commits_text = ";".join(commit.get("message", "").strip() for commit in commits)

            project_name = webhook_data.get("project", {}).get("name", "") or webhook_data.get("repository", {}).get(
                "name", ""
            )
            project_config = await get_project_config(project_name)

            # 计算变更统计
            for item in changes:
                additions += item["additions"]
                deletions += item["deletions"]

            push_url = commits[0].get("url", "") if commits else ""

            # 第一步：先创建审查日志记录，获取 review_log_id
            push_data = PushReviewData(
                project_name=webhook_data["project"]["name"],
                author=webhook_data["user_username"],
                branch=handler.branch_name,
                updated_at=int(datetime.now(timezone.utc).timestamp()),
                commit_messages=";".join(commit.get("message", "").strip() for commit in commits),
                commits=commits,
                score=0,  # 初始为 0，审查后更新
                review_result="",  # 初始为空，审查后更新
                url_slug=gitlab_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
                url=push_url,
            )

            # 保存审查日志，获取 ID
            review_log_id = await ReviewService().insert_push_review_log(push_data)
            logger.info(f"✅ 创建 Push 审查日志，ID: {review_log_id}")

            # 第二步：进行审查（传入 review_log_id 和 project_id）
            if review_log_id and review_log_id > 0:
                review_result = await CodeReviewer().review_code_with_log(
                    changes_text=changes,
                    commits_text=commits_text,
                    changes_data=changes,
                    project_config=project_config,
                    review_log_id=review_log_id,
                    project_id=project_id,
                    file_path=changes[0].get("new_path", "") if changes else "",
                    review_type="push",
                    branch=handler.branch_name,
                )
            else:
                # 如果无法获取 review_log_id，使用原有流程
                logger.warning("⚠️ 无法获取 review_log_id，使用原有审查流程")
                review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)

            # 解析评分
            score = CodeReviewer.parse_review_score(review_text=review_result)

            # 第三步：更新审查日志的结果和评分
            if review_log_id and review_log_id > 0:
                await ReviewService().update_push_review_log(
                    review_log_id, {"review_result": review_result, "score": score}
                )
                logger.info(f"✅ 更新 Push 审查日志，ID: {review_log_id}")

            handler.add_push_notes(f"Auto Review Result: \n{review_result}")

            # 更新 push_data 的结果和评分
            push_data.review_result = review_result
            push_data.score = score
        else:
            # Push 审查未启用，创建基本日志记录
            push_url = commits[0].get("url", "") if commits else ""
            push_data = PushReviewData(
                project_name=webhook_data["project"]["name"],
                author=webhook_data["user_username"],
                branch=handler.branch_name,
                updated_at=int(datetime.now(timezone.utc).timestamp()),
                commit_messages=";".join(commit.get("message", "").strip() for commit in commits),
                commits=commits,
                score=score,
                review_result=review_result or "",
                url_slug=gitlab_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
                url=push_url,
            )

        await _send_push_notification(push_data, review_log_id)

    except Exception as e:
        error_message = f"【代码审查】服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        send_notification(content=error_message)
        logger.error(
            "队列任务处理失败",
            exc_info=True,
            extra={
                "extra_data": {
                    "event_type": webhook_data.get("object_kind") or webhook_data.get("event_name"),
                    "project_name": webhook_data.get("project", {}).get("name"),
                    "error_type": type(e).__name__,
                }
            },
        )


async def handle_merge_request_event(webhook_data: dict, gitlab_token: str, gitlab_url: str, gitlab_url_slug: str):
    """处理Merge Request Hook事件"""
    _init_subprocess_db()
    try:
        project_service = ProjectService()
        project_id = await project_service.create_or_update_project(webhook_data, platform="gitlab")
        logger.info(f"Project {webhook_data.get('project', {}).get('name')} updated (ID: {project_id})")
    except Exception as e:
        logger.error(
            "更新项目信息失败",
            exc_info=True,
            extra={
                "extra_data": {
                    "project_name": webhook_data.get("project", {}).get("name"),
                    "error_type": type(e).__name__,
                }
            },
        )
        project_id = 0

    try:
        from src.service.user_service import get_user_service

        user_service = get_user_service()

        commits = webhook_data.get("commits", [])
        for commit in commits:
            user_id = await user_service.auto_register_from_commit(
                commit_data=commit, project_id=project_id, gitlab_url=gitlab_url
            )
            if user_id:
                logger.debug(f"Auto-registered user from commit: {user_id}")

    except Exception as e:
        logger.error(
            "自动注册用户失败",
            exc_info=True,
            extra={
                "extra_data": {
                    "project_id": project_id,
                    "error_type": type(e).__name__,
                }
            },
        )

    merge_review_only_protected_branches = os.environ.get("MERGE_REVIEW_ONLY_PROTECTED_BRANCHES_ENABLED", "0") == "1"
    try:
        handler = MergeRequestHandler(webhook_data, gitlab_token, gitlab_url)
        logger.info("Merge Request Hook event received")
        if merge_review_only_protected_branches and not handler.target_branch_protected():
            logger.info("Merge Request target branch not match protected branches, ignored.")
            return

        if handler.action not in ["open", "update"]:
            logger.info(f"Merge Request Hook event, action={handler.action}, ignored.")
            return

        changes = handler.get_merge_request_changes()
        logger.info("changes: %s", changes)
        changes = filter_changes(changes)
        if not changes:
            logger.info("未检测到有关代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            return
        additions = 0
        deletions = 0
        for item in changes:
            additions += item.get("additions", 0)
            deletions += item.get("deletions", 0)

        commits = handler.get_merge_request_commits()
        if not commits:
            logger.error(
                "获取提交信息失败",
                exc_info=True,
                extra={
                    "extra_data": {
                        "project_name": webhook_data.get("project", {}).get("name"),
                        "branch": handler.branch_name if hasattr(handler, "branch_name") else None,
                    }
                },
            )
            return

        commits_text = ";".join(commit.get("title", commit.get("message", "")) for commit in commits)

        project_name = webhook_data.get("project", {}).get("name", "")
        project_config = await get_project_config(project_name)

        # 第一步：先创建审查日志记录，获取 review_log_id
        mr_data = MergeRequestReviewData(
            project_name=webhook_data["project"]["name"],
            author=webhook_data["user"]["username"],
            source_branch=webhook_data["object_attributes"]["source_branch"],
            target_branch=webhook_data["object_attributes"]["target_branch"],
            updated_at=int(datetime.now(timezone.utc).timestamp()),
            commit_messages=commits_text,
            score=0,  # 初始为 0，审查后更新
            url=webhook_data["object_attributes"]["url"],
            review_result="",  # 初始为空，审查后更新
            url_slug=gitlab_url_slug,
            webhook_data=webhook_data,
            additions=additions,
            deletions=deletions,
        )

        # 保存审查日志，获取 ID
        review_log_id = await ReviewService().insert_mr_review_log(mr_data)
        logger.info(f"✅ 创建审查日志，ID: {review_log_id}")

        # 第二步：进行审查（传入 review_log_id 和 project_id）
        if review_log_id and review_log_id > 0:
            # 更新 mr_data，添加 ID
            mr_data_dict = mr_data.model_dump()
            mr_data_dict["id"] = review_log_id
            mr_data_dict["project_id"] = project_id

            review_result = await CodeReviewer().review_code_with_log(
                changes_text=changes,
                commits_text=commits_text,
                changes_data=changes,
                project_config=project_config,
                review_log_id=review_log_id,
                project_id=project_id,
                file_path=changes[0].get("new_path", "") if changes else "",
                review_type="mr",
                branch=mr_data.source_branch,
            )
        else:
            # 如果无法获取 review_log_id，使用原有审查流程
            logger.warning("⚠️ 无法获取 review_log_id，使用原有审查流程")
            review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)

        # 解析评分
        score = CodeReviewer.parse_review_score(review_text=review_result)

        # 第三步：更新审查日志的结果和评分
        if review_log_id and review_log_id > 0:
            await ReviewService().update_mr_review_log(review_log_id, {"review_result": review_result, "score": score})
            logger.info(f"✅ 更新审查日志，ID: {review_log_id}")

        handler.add_merge_request_notes(f"Auto Review Result: \n{review_result}")

        # 更新 mr_data 的结果和评分
        mr_data.review_result = review_result
        mr_data.score = score

        await _send_merge_request_notification(mr_data)

    except Exception as e:
        error_message = f"【代码审查】AI Code Review 服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)
