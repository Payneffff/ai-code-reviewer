import asyncio
import os
import time
import traceback
from datetime import datetime, timezone

from src.entity.review_entity import MergeRequestReviewEntity, PushReviewEntity
from src.event.event_manager import event_manager
from src.gitea.webhook_handler import PullRequestHandler as GiteaPullRequestHandler
from src.gitea.webhook_handler import PushHandler as GiteaPushHandler
from src.gitea.webhook_handler import filter_changes as filter_gitea_changes
from src.github.webhook_handler import PullRequestHandler as GithubPullRequestHandler
from src.github.webhook_handler import PushHandler as GithubPushHandler
from src.github.webhook_handler import filter_changes as filter_github_changes
from src.gitlab.webhook_handler import MergeRequestHandler, PushHandler, filter_changes
from src.service.project_service import ProjectService
from src.utils.code_reviewer import CodeReviewer
from src.utils.log import logger
from src.utils.messaging import notifier
from src.utils.time_formatter import format_timestamp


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

    # 维护项目信息
    try:
        project_service = ProjectService()
        project_id = asyncio.run(project_service.create_or_update_project(webhook_data, platform="gitlab"))
        logger.info(f"Project {webhook_data.get('project', {}).get('name')} updated (ID: {project_id})")
    except Exception as e:
        logger.error(f"Failed to update project info: {e}")
        # 不中断主流程，项目信息更新失败不影响审查流程
        project_id = 0

    # 自动注册用户并关联项目
    try:
        from src.service.user_service import get_user_service

        user_service = get_user_service()

        # 从提交记录中注册用户
        commits = webhook_data.get("commits", [])
        for commit in commits:
            user_id = asyncio.run(user_service.auto_register_from_commit(
                commit_data=commit, project_id=project_id, gitlab_url=gitlab_url
            ))
            if user_id:
                logger.debug(f"Auto-registered user from commit: {user_id}")

    except Exception as e:
        logger.error(f"Failed to auto-register users: {e}")
        # 不中断主流程，用户注册失败不影响审查流程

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
            # 获取PUSH的changes
            changes = handler.get_push_changes()
            logger.info("changes: %s", changes)
            changes = filter_changes(changes)
            if not changes:
                logger.info("未检测到PUSH代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            review_result = "关注的文件没有修改"

            if len(changes) > 0:
                commits_text = ";".join(commit.get("message", "").strip() for commit in commits)

                # 获取项目配置
                project_name = webhook_data.get("project", {}).get("name", "") or webhook_data.get(
                    "repository", {}
                ).get("name", "")
                project_config = get_project_config(project_name)

                review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)
                score = CodeReviewer.parse_review_score(review_text=review_result)
                for item in changes:
                    additions += item["additions"]
                    deletions += item["deletions"]
            # 将review结果提交到Gitlab的 notes
            handler.add_push_notes(f"Auto Review Result: \n{review_result}")

        # 生成 Push 事件 URL（使用最新提交的 URL）
        push_url = commits[0].get("url", "") if commits else ""

        event_manager["push_reviewed"].send(
            PushReviewEntity(
                project_name=webhook_data["project"]["name"],
                author=webhook_data["user_username"],
                branch=handler.branch_name,
                updated_at=int(datetime.now(timezone.utc).timestamp()),  # 当前 UTC 时间
                commits=commits,
                score=score,
                review_result=review_result,
                url_slug=gitlab_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
                url=push_url,  # 新增: Push 事件 URL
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
    # 维护项目信息
    try:
        project_service = ProjectService()
        project_id = asyncio.run(project_service.create_or_update_project(webhook_data, platform="gitlab"))
        logger.info(f"Project {webhook_data.get('project', {}).get('name')} updated (ID: {project_id})")
    except Exception as e:
        logger.error(f"Failed to update project info: {e}")
        # 不中断主流程，项目信息更新失败不影响审查流程
        project_id = 0

    # 自动注册用户并关联项目
    try:
        from src.service.user_service import get_user_service

        user_service = get_user_service()

        # 从提交记录中注册用户
        commits = webhook_data.get("commits", [])
        for commit in commits:
            user_id = asyncio.run(user_service.auto_register_from_commit(
                commit_data=commit, project_id=project_id, gitlab_url=gitlab_url
            ))
            if user_id:
                logger.debug(f"Auto-registered user from commit: {user_id}")

    except Exception as e:
        logger.error(f"Failed to auto-register users: {e}")
        # 不中断主流程，用户注册失败不影响审查流程

    merge_review_only_protected_branches = os.environ.get("MERGE_REVIEW_ONLY_PROTECTED_BRANCHES_ENABLED", "0") == "1"
    try:
        # 解析Webhook数据
        handler = MergeRequestHandler(webhook_data, gitlab_token, gitlab_url)
        logger.info("Merge Request Hook event received")
        # 如果开启了仅review projected branches的，判断当前目标分支是否为projected branches
        if merge_review_only_protected_branches and not handler.target_branch_protected():
            logger.info("Merge Request target branch not match protected branches, ignored.")
            return

        if handler.action not in ["open", "update"]:
            logger.info(f"Merge Request Hook event, action={handler.action}, ignored.")
            return

        # 仅仅在MR创建或更新时进行Code Review
        # 获取Merge Request的changes
        changes = handler.get_merge_request_changes()
        logger.info("changes: %s", changes)
        changes = filter_changes(changes)
        if not changes:
            logger.info("未检测到有关代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            return
        # 统计本次新增、删除的代码总数
        additions = 0
        deletions = 0
        for item in changes:
            additions += item.get("additions", 0)
            deletions += item.get("deletions", 0)

        # 获取Merge Request的commits
        commits = handler.get_merge_request_commits()
        if not commits:
            logger.error("Failed to get commits")
            return

        # review 代码 - 使用 .get() 方法避免 KeyError
        commits_text = ";".join(commit.get("title", commit.get("message", "")) for commit in commits)

        # 获取项目配置
        project_name = webhook_data.get("project", {}).get("name", "")
        project_config = get_project_config(project_name)

        review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)

        # 将review结果提交到Gitlab的 notes
        handler.add_merge_request_notes(f"Auto Review Result: \n{review_result}")

        # dispatch merge_request_reviewed event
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


def handle_github_push_event(webhook_data: dict, github_token: str, github_url: str, github_url_slug: str):
    push_review_enabled = os.environ.get("PUSH_REVIEW_ENABLED", "0") == "1"
    try:
        handler = GithubPushHandler(webhook_data, github_token, github_url)
        logger.info("GitHub Push event received")
        commits = handler.get_push_commits()
        if not commits:
            logger.error("Failed to get commits")
            return

        review_result = None
        score = 0
        additions = 0
        deletions = 0
        if push_review_enabled:
            # 获取PUSH的changes
            changes = handler.get_push_changes()
            logger.info("changes: %s", changes)
            changes = filter_github_changes(changes)
            if not changes:
                logger.info("未检测到PUSH代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            review_result = "关注的文件没有修改"

            if len(changes) > 0:
                commits_text = ";".join(commit.get("message", "").strip() for commit in commits)

                # 获取项目配置
                project_name = webhook_data.get("project", {}).get("name", "") or webhook_data.get(
                    "repository", {}
                ).get("name", "")
                project_config = get_project_config(project_name)

                review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)
                score = CodeReviewer.parse_review_score(review_text=review_result)
                for item in changes:
                    additions += item.get("additions", 0)
                    deletions += item.get("deletions", 0)
            # 将review结果提交到GitHub的 notes
            handler.add_push_notes(f"Auto Review Result: \n{review_result}")

        # 生成 Push 事件 URL（使用最新提交的 URL）
        push_url = commits[0].get("url", "") if commits else ""

        event_manager["push_reviewed"].send(
            PushReviewEntity(
                project_name=webhook_data["repository"]["name"],
                author=webhook_data["sender"]["login"],
                branch=webhook_data["ref"].replace("refs/heads/", ""),
                updated_at=int(datetime.now(timezone.utc).timestamp()),  # 当前 UTC 时间
                commits=commits,
                score=score,
                review_result=review_result,
                url_slug=github_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
                url=push_url,  # 新增: Push 事件 URL
            )
        )

    except Exception as e:
        error_message = f"服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        notifier.send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)


def handle_github_pull_request_event(webhook_data: dict, github_token: str, github_url: str, github_url_slug: str):
    """
    处理GitHub Pull Request 事件
    :param webhook_data:
    :param github_token:
    :param github_url:
    :param github_url_slug:
    :return:
    """
    merge_review_only_protected_branches = os.environ.get("MERGE_REVIEW_ONLY_PROTECTED_BRANCHES_ENABLED", "0") == "1"
    try:
        # 解析Webhook数据
        handler = GithubPullRequestHandler(webhook_data, github_token, github_url)
        logger.info("GitHub Pull Request event received")
        # 如果开启了仅review projected branches的，判断当前目标分支是否为projected branches
        if merge_review_only_protected_branches and not handler.target_branch_protected():
            logger.info("Merge Request target branch not match protected branches, ignored.")
            return

        if handler.action not in ["opened", "synchronize"]:
            logger.info(f"Pull Request Hook event, action={handler.action}, ignored.")
            return

        # 仅仅在PR创建或更新时进行Code Review
        # 获取Pull Request的changes
        changes = handler.get_pull_request_changes()
        logger.info("changes: %s", changes)
        changes = filter_github_changes(changes)
        if not changes:
            logger.info("未检测到有关代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            return
        # 统计本次新增、删除的代码总数
        additions = 0
        deletions = 0
        for item in changes:
            additions += item.get("additions", 0)
            deletions += item.get("deletions", 0)

        # 获取Pull Request的commits
        commits = handler.get_pull_request_commits()
        if not commits:
            logger.error("Failed to get commits")
            return

        # review 代码
        commits_text = ";".join(commit["title"] for commit in commits)

        # 获取项目配置
        project_name = webhook_data.get("repository", {}).get("name", "")
        project_config = get_project_config(project_name)

        review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)

        # 将review结果提交到GitHub的 notes
        handler.add_pull_request_notes(f"Auto Review Result: \n{review_result}")

        # dispatch pull_request_reviewed event
        event_manager["merge_request_reviewed"].send(
            MergeRequestReviewEntity(
                project_name=webhook_data["repository"]["name"],
                author=webhook_data["pull_request"]["user"]["login"],
                source_branch=webhook_data["pull_request"]["head"]["ref"],
                target_branch=webhook_data["pull_request"]["base"]["ref"],
                updated_at=int(datetime.now(timezone.utc).timestamp()),
                commits=commits,
                score=CodeReviewer.parse_review_score(review_text=review_result),
                url=webhook_data["pull_request"]["html_url"],
                review_result=review_result,
                url_slug=github_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
            )
        )

    except Exception as e:
        error_message = f"服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        notifier.send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)


def handle_gitea_push_event(webhook_data: dict, gitea_token: str, gitea_url: str, gitea_url_slug: str):
    push_review_enabled = os.environ.get("PUSH_REVIEW_ENABLED", "0") == "1"
    try:
        handler = GiteaPushHandler(webhook_data, gitea_token, gitea_url)
        logger.info("Gitea Push event received")
        commits = handler.get_push_commits()
        if not commits:
            logger.error("Failed to get commits")
            return

        # 提取项目名称和作者信息（提前提取，供后续使用）
        repository = webhook_data.get("repository", {})
        project_name = repository.get("name", "")
        pusher = webhook_data.get("pusher", {})
        author = pusher.get("username", "") if isinstance(pusher, dict) else ""
        if not author:
            # 尝试从 commits 中获取作者
            if commits:
                author = commits[0].get("author", "")

        branch = webhook_data.get("ref", "").replace("refs/heads/", "")

        review_result = None
        score = 0
        additions = 0
        deletions = 0
        if push_review_enabled:
            # 获取PUSH的changes
            changes = handler.get_push_changes()
            logger.info("changes: %s", changes)
            changes = filter_gitea_changes(changes)
            if not changes:
                logger.info("未检测到PUSH代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            review_result = "关注的文件没有修改"

            if len(changes) > 0:
                commits_text = ";".join(commit.get("message", "").strip() for commit in commits)

                # 获取项目配置
                project_name = webhook_data.get("project", {}).get("name", "") or webhook_data.get(
                    "repository", {}
                ).get("name", "")
                project_config = get_project_config(project_name)

                review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)
                score = CodeReviewer.parse_review_score(review_text=review_result)
                for item in changes:
                    additions += item.get("additions", 0)
                    deletions += item.get("deletions", 0)

            # 检查是否启用 Issue 模式（默认开启）
            use_issue_mode = os.environ.get("GITEA_USE_ISSUE_MODE", "1") == "1"

            if use_issue_mode and len(changes) > 0:
                # Issue 模式：创建/获取 Issue 并添加评论
                try:
                    # 准备审核元数据 - 添加安全的空列表检查
                    commit_sha = ""
                    if commits and len(commits) > 0:
                        last_commit = commits[-1]
                        if last_commit and isinstance(last_commit, dict):
                            url = last_commit.get("url", "")
                            commit_sha = url.split("/")[-1] if url else ""

                    # 如果从 commits 中获取失败，尝试从 handler.commit_list 获取
                    if not commit_sha and handler.commit_list and len(handler.commit_list) > 0:
                        commit_sha = handler.commit_list[-1].get("id", "")

                    review_metadata = {
                        "author": author or "unknown",
                        "commit_sha": commit_sha,
                        "review_time": format_timestamp(int(time.time()), "datetime"),
                        "file_count": len(changes),
                        "additions": additions,
                        "deletions": deletions,
                        "files": [change.get("new_path", "") for change in changes],
                    }

                    issue_number = handler.create_or_get_review_issue(review_metadata)
                    handler.add_issue_comment(issue_number, review_result)
                    logger.info(f"Review result added to issue #{issue_number}")
                except Exception as e:
                    logger.error(f"Failed to add review to issue: {str(e)}")
                    import traceback

                    logger.debug(traceback.format_exc())
                    # 降级到传统模式
                    handler.add_push_notes(f"Auto Review Result: \n{review_result}")
            else:
                # 传统模式：直接在 commit 上添加评论
                handler.add_push_notes(f"Auto Review Result: \n{review_result}")

        # 生成 Push 事件 URL（使用最新提交的 URL）
        push_url = commits[0].get("url", "") if commits else ""

        event_manager["push_reviewed"].send(
            PushReviewEntity(
                project_name=project_name,
                author=author,
                branch=branch,
                updated_at=int(datetime.now(timezone.utc).timestamp()),  # 当前 UTC 时间
                commits=commits,
                score=score,
                review_result=review_result,
                url_slug=gitea_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
                url=push_url,  # 新增: Push 事件 URL
            )
        )

    except Exception as e:
        error_message = f"服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        notifier.send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)


def handle_gitea_pull_request_event(webhook_data: dict, gitea_token: str, gitea_url: str, gitea_url_slug: str):
    """
    处理Gitea Pull Request 事件
    :param webhook_data:
    :param gitea_token:
    :param gitea_url:
    :param gitea_url_slug:
    :return:
    """
    merge_review_only_protected_branches = os.environ.get("MERGE_REVIEW_ONLY_PROTECTED_BRANCHES_ENABLED", "0") == "1"
    try:
        # 解析Webhook数据
        handler = GiteaPullRequestHandler(webhook_data, gitea_token, gitea_url)
        logger.info("Gitea Pull Request event received")

        # 提取项目名称和作者信息（提前提取，供后续使用）
        pull_request = webhook_data.get("pull_request", {})
        repository = webhook_data.get("repository", {})
        project_name = repository.get("name", "")
        sender = webhook_data.get("sender", {})
        author = sender.get("login", "") if isinstance(sender, dict) else ""
        if not author:
            # 尝试从 pull_request.user 获取
            pr_user = pull_request.get("user", {})
            author = pr_user.get("login", "") if isinstance(pr_user, dict) else ""

        # 如果开启了仅review protected branches的，判断当前目标分支是否为protected branches
        if merge_review_only_protected_branches and not handler.target_branch_protected():
            logger.info("Pull Request target branch not match protected branches, ignored.")
            return

        if handler.action not in ["opened", "synchronize"]:
            logger.info(f"Pull Request Hook event, action={handler.action}, ignored.")
            return

        # 仅仅在PR创建或更新时进行Code Review
        # 获取Pull Request的changes
        changes = handler.get_pull_request_changes()
        logger.info("changes: %s", changes)
        changes = filter_gitea_changes(changes)
        if not changes:
            logger.info("未检测到有关代码的修改,修改文件可能不满足SUPPORTED_EXTENSIONS。")
            return
        # 统计本次新增、删除的代码总数
        additions = 0
        deletions = 0
        for item in changes:
            additions += item.get("additions", 0)
            deletions += item.get("deletions", 0)

        # 获取Pull Request的commits
        commits = handler.get_pull_request_commits()
        if not commits:
            logger.error("Failed to get commits")
            return

        # review 代码 - 使用 .get() 方法并添加空值检查
        commits_text = ";".join(
            (commit.get("title") or commit.get("message", "")).split("\n")[0]
            for commit in commits
            if commit  # 确保commit不为None
        )

        # 获取项目配置
        project_name = webhook_data.get("project", {}).get("name", "") or webhook_data.get("repository", {}).get(
            "name", ""
        )
        project_config = get_project_config(project_name)

        review_result = CodeReviewer().review_and_strip_code(changes, commits_text, changes, project_config)

        # 检查是否启用 Issue 模式（默认开启）
        use_issue_mode = os.environ.get("GITEA_USE_ISSUE_MODE", "1") == "1"

        if use_issue_mode:
            # Issue 模式：创建/获取 Issue 并添加评论
            try:
                # 准备审核元数据
                review_metadata = {
                    "author": author,
                    "review_time": format_timestamp(int(time.time()), "datetime"),
                    "file_count": len(changes),
                    "additions": additions,
                    "deletions": deletions,
                    "files": [change.get("new_path", "") for change in changes],
                }

                issue_number = handler.create_or_get_review_issue(review_metadata)
                handler.add_issue_comment(issue_number, review_result)
                logger.info(f"Review result added to issue #{issue_number}")
            except Exception as e:
                logger.error(f"Failed to add review to issue: {str(e)}")
                import traceback

                logger.debug(traceback.format_exc())
                # 降级到 PR 评论模式
                handler.add_pull_request_notes(f"Auto Review Result: \n{review_result}")
        else:
            # 传统模式：直接在 PR 上添加评论
            handler.add_pull_request_notes(f"Auto Review Result: \n{review_result}")

        # 提取分支信息（pull_request 已在函数开头提取）
        base = pull_request.get("base", {})
        head = pull_request.get("head", {})
        source_branch = head.get("ref", "")
        target_branch = base.get("ref", "")

        # 获取 PR URL
        html_url = pull_request.get("html_url", "")
        if not html_url:
            # 构建 URL
            repo_full_name = handler.repo_full_name
            pr_number = handler.pull_request_number
            html_url = f"{gitea_url}/{repo_full_name}/pulls/{pr_number}"

        # dispatch pull_request_reviewed event
        event_manager["merge_request_reviewed"].send(
            MergeRequestReviewEntity(
                project_name=project_name,
                author=author,
                source_branch=source_branch,
                target_branch=target_branch,
                updated_at=int(datetime.now(timezone.utc).timestamp()),
                commits=commits,
                score=CodeReviewer.parse_review_score(review_text=review_result),
                url=html_url,
                review_result=review_result,
                url_slug=gitea_url_slug,
                webhook_data=webhook_data,
                additions=additions,
                deletions=deletions,
            )
        )

    except Exception as e:
        error_message = f"服务出现未知错误: {str(e)}\n{traceback.format_exc()}"
        notifier.send_notification(content=error_message)
        logger.error("出现未知错误: %s", error_message)
