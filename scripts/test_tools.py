"""
测试对话审查工具
Test Chat Review Tools
"""
import asyncio
import os
from src.database.factory import DatabaseFactory
from src.service.git_service import GitLabPlatform
from src.utils.log import logger


async def test_tools():
    """测试所有对话审查工具"""
    # 初始化数据库
    db = DatabaseFactory.create_database()
    await db.connect()

    # 获取项目
    project = await db.get_project(1)  # project_id=1
    if not project:
        print("❌ 项目不存在")
        return

    print(f"✅ 项目: {project.name}")
    print(f"   URL: {project.url}")
    print(f"   默认分支: {project.default_branch}")
    print()

    # 准备 GitLab 平台
    project_data = {
        "url": getattr(project, "url", ""),
        "repository_url": getattr(project, "repository_url", ""),
        "default_branch": getattr(project, "default_branch", "main"),
        "gitlab_project_id": getattr(project, "gitlab_project_id", None),
    }
    gitlab = GitLabPlatform(project_data)
    branch = "dev"

    # 测试 1: get_commits
    print("=" * 60)
    print("测试 1: get_commits")
    print("=" * 60)
    commits = gitlab.get_commits(ref_name=branch, per_page=3)
    if commits:
        print(f"✅ 获取到 {len(commits)} 个提交")
        for i, commit in enumerate(commits[:3], 1):
            short_id = commit.get("short_id", commit["id"][:8])
            title = commit.get("title", "")
            print(f"  {i}. [{short_id}] {title}")
    else:
        print("❌ 未获取到提交")

    print()

    # 测试 2: get_commit_diff
    print("=" * 60)
    print("测试 2: get_commit_diff")
    print("=" * 60)
    if commits:
        # 使用第一个提交
        commit_sha = commits[0].get("id")
        short_id = commits[0].get("short_id", commit_sha[:8])

        print(f"测试 SHA: {short_id}")
        print(f"完整 SHA: {commit_sha}")

        commit_diff = gitlab.get_commit_diff(commit_sha)
        if commit_diff:
            diffs = commit_diff.get("diffs", [])
            print(f"✅ 获取到提交信息")
            print(f"   标题: {commit_diff.get('title', '')}")
            print(f"   作者: {commit_diff.get('author_name', 'Unknown')}")
            print(f"   Diffs 数量: {len(diffs)}")

            if diffs:
                print(f"   文件变更:")
                for i, diff in enumerate(diffs[:5], 1):
                    new_path = diff.get("new_path", "")
                    old_path = diff.get("old_path", "")
                    is_new = diff.get("new_file", False)
                    is_deleted = diff.get("deleted_file", False)

                    if is_new:
                        status = "新增"
                    elif is_deleted:
                        status = "删除"
                    elif old_path and old_path != new_path:
                        status = "重命名"
                    else:
                        status = "修改"

                    diff_content = diff.get("diff", "")
                    diff_preview = diff_content[:100] + "..." if len(diff_content) > 100 else diff_content

                    print(f"     {i}. [{status}] {new_path}")
                    if diff_preview:
                        print(f"        {diff_preview}")
            else:
                print("   ⚠️ 没有文件变更数据")
                print(f"   响应 keys: {list(commit_diff.keys())}")
                print(f"   是否为 merge commit: {commit_diff.get('parent_ids')} 个父提交")
        else:
            print("❌ 未获取到提交 diff")

    print()

    # 测试 3: get_file_tree
    print("=" * 60)
    print("测试 3: get_file_tree")
    print("=" * 60)
    file_tree = gitlab.get_file_tree(branch, path="")
    if file_tree:
        print(f"✅ 获取到 {len(file_tree)} 个项目项")
        for i, item in enumerate(file_tree[:10], 1):
            icon = "📁" if item["type"] == "tree" else "📄"
            print(f"  {i}. {icon} {item['name']} ({item['type']})")
    else:
        print("❌ 未获取到文件树")

    print()

    # 测试 4: get_branches
    print("=" * 60)
    print("测试 4: get_branches")
    print("=" * 60)
    branches = gitlab.get_branches()
    if branches:
        print(f"✅ 获取到 {len(branches)} 个分支")
        for i, branch_data in enumerate(branches[:5], 1):
            print(f"  {i}. {branch_data['name']} ({branch_data['commit'][:12]}...)")
    else:
        print("❌ 未获取到分支")

    print()

    # 测试 5: compare (如果至少有2个分支)
    if branches and len(branches) >= 2:
        print("=" * 60)
        print("测试 5: compare_branches")
        print("=" * 60)
        from_ref = branches[0]["name"]
        to_ref = branches[1]["name"] if len(branches) > 1 else branches[0]["name"]

        print(f"比较: {from_ref} → {to_ref}")
        compare_result = gitlab.compare(from_ref, to_ref)
        if compare_result:
            diffs = compare_result.get("diff", [])
            commits_in_compare = compare_result.get("commits", [])
            print(f"✅ 获取到比较结果")
            print(f"   包含提交: {len(commits_in_compare)} 个")
            print(f"   文件变更: {len(diffs)} 个")
        else:
            print("❌ 未获取到比较结果")

    print()
    print("=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_tools())
