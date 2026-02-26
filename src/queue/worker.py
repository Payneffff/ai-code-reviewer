import asyncio
import os
import traceback
from datetime import datetime, timezone

from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.event.event_manager import event_manager
from src.gitlab.webhook_handler import MergeRequestHandler, PushHandler, filter_changes
from src.service.project_service import ProjectService
from src.utils.code_reviewer import CodeReviewer
from src.utils.log import logger
from src.utils.messaging import notifier


def get_project_config(project_name: str) -> dict:
    """
    获取项目配置信息

    Args:
        project_name: 项目名称

    Returns:
        dict: 包含 language 和 architecture 的配置字典，如果未配置则返回 None
    """
    try:
        project_service = ProjectService()
        project = asyncio.run(project_service.get_project_detail(project_name))

        if project and (project.get("language") or project.get("architecture")):
            config = {"language": project.get("language"), "architecture": project.get("architecture")}
            logger.info(f"获取到项目配置: {config}")
            return config

        logger.info(f"项目 {project_name} 未配置语言和架构信息，将使用自动检测")
        return None
    except Exception as e:
        logger.error(f"获取项目配置失败: {e}")
        return None


def handle_push_event(webhook_data: dict, gitlab_token: str, gitlab_url: str, gitlab_url_slug: str):
    push_review_enabled = os.environ.get("PUSH_REVIEW_ENABLED", "0") == "1"

    try:
        project_service = ProjectService()
        project_id = asyncio.run(project_service.create_or_update_project(webhook_data, platform="gitlab"))
        logger.info(f"Project {webhook_data.get('project', {}).get('name')} updated (ID: {project_id})")
    except Exception as e:
        logger.error(f"Failed to update project info: {e}")
        project_id = 0

    try:
        from src.service.user_service import get_user_service

        user_service = get_user_service()

        commits = webhook_data.get("commits", [])
        for commit in commits:
            user_id = asyncio.run(user_service.auto_register_from_commit(
                commit_data=commit, project_id=project_id, gitlab_url=gitlab_url
            ))
            if user_id:
                logger.debug(f"Auto-registered user from commit: {user_id}")

    except Exception as e:
        logger.error(f"Failed to auto-register users: {e}")

    try:
        handler = PushHandler(webhook_data, gitlab_token, gitlab_url)
        logger.info("Push Hook event received")
        commits = handler.get_push_commits()
        if not commits:
            logger.error("Failed to get commits")
            return

        review_result = None
        score = 0
        additions = 0
        deletions = 0
        if push_review_enabled:
            changes = handler.get_push_changes()
            logger.info("changes: %s", changes)
            changes = filter_changes(changes)
            if not changes:
                logger.info("未检测到PUSH代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            review_result = "关注的文件没有修改"

            if len(changes) > 0:
                commits_text = ";".join(commit.get("message", "").strip() for commit in commits)

                project_name = webhook_data.get("project", {}).get("name", "") or webhook_data.get(
                    "repository", {}
                ).get("name", "")
                project_config = get_project_config(project_name)

                review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)
                score = CodeReviewer.parse_review_score(review_text=review_result)
                for item in changes:
                    additions += item["additions"]
                    deletions += item["deletions"]
            handler.add_push_notes(f"Auto Review Result: \n{review_result}")

        push_url = commits[0].get("url", "") if commits else ""

        event_manager["push_reviewed"].send(
            PushReviewEntity(
                project_name=webhook_data["project"]["name"],
                author=webhook_data["user_username"],
                branch=handler.branch_name,
                updated_at=int(datetime.now(timezone.utc).timestamp()),
                commits=commits,
                score=score,
                review_result=review_result,
                url_slug=gitlab_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
                url=push_url,
            )
        )

    except Exception as e:
        error_message = f"服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        notifier.send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)


def handle_merge_request_event(webhook_data: dict, gitlab_token: str, gitlab_url: str, gitlab_url_slug: str):
    """
    处理Merge Request Hook事件
    :param webhook_data:
    :param gitlab_token:
    :param gitlab_url:
    :param gitlab_url_slug:
    :return:
    """
    try:
        project_service = ProjectService()
        project_id = asyncio.run(project_service.create_or_update_project(webhook_data, platform="gitlab"))
        logger.info(f"Project {webhook_data.get('project', {}).get('name')} updated (ID: {project_id})")
    except Exception as e:
        logger.error(f"Failed to update project info: {e}")
        project_id = 0

    try:
        from src.service.user_service import get_user_service

        user_service = get_user_service()

        commits = webhook_data.get("commits", [])
        for commit in commits:
            user_id = asyncio.run(user_service.auto_register_from_commit(
                commit_data=commit, project_id=project_id, gitlab_url=gitlab_url
            ))
            if user_id:
                logger.debug(f"Auto-registered user from commit: {user_id}")

    except Exception as e:
        logger.error(f"Failed to auto-register users: {e}")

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
            logger.error("Failed to get commits")
            return

        commits_text = ";".join(commit.get("title", commit.get("message", "")) for commit in commits)

        project_name = webhook_data.get("project", {}).get("name", "")
        project_config = get_project_config(project_name)

        review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)

        handler.add_merge_request_notes(f"Auto Review Result: \n{review_result}")

        event_manager["merge_request_reviewed"].send(
            MergeRequestReviewEntity(
                project_name=webhook_data["project"]["name"],
                author=webhook_data["user"]["username"],
                source_branch=webhook_data["object_attributes"]["source_branch"],
                target_branch=webhook_data["object_attributes"]["target_branch"],
                updated_at=int(datetime.now(timezone.utc).timestamp()),
                commits=commits,
                score=CodeReviewer.parse_review_score(review_text=review_result),
                url=webhook_data["object_attributes"]["url"],
                review_result=review_result,
                url_slug=gitlab_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
            )
        )

    except Exception as e:
        error_message = f"AI Code Review 服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        notifier.send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)
