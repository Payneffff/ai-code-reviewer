"""
智能审查策略引擎
"""

import json
import re

from src.database import DatabaseFactory, ProjectData
from src.utils.log import logger


class StrategyEngine:
    """智能审查策略引擎"""

    def __init__(self):
        self.db = DatabaseFactory.create_database()

    async def _ensure_connected(self):
        """确保数据库已连接"""
        if not self.db.database.is_connected:
            await self.db.connect()

    async def match_strategy(
        self,
        project: ProjectData,
        branch_name: str,
        commit_message: str,
        author: str,
        changed_files_count: int,
        lines_changed: int,
    ) -> dict | None:
        """
        匹配最适合的审查策略

        Args:
            project: 项目信息
            branch_name: 分支名称（如 feature/user-auth, hotfix/login-bug）
            commit_message: 提交信息
            author: 作者
            changed_files_count: 变更文件数
            lines_changed: 变更行数

        Returns:
            匹配的策略配置，如果没有匹配则返回默认策略
        """
        try:
            # 1. 解析分支名称判断 MR 类型
            mr_type = self._detect_mr_type(branch_name, commit_message)

            # 2. 查询匹配的策略（同步调用）
            strategies = self.db.get_review_strategies(project_id=project.id, enabled=True)

            # 3. 匹配触发条件
            for strategy in strategies:
                if self._matches_trigger_conditions(
                    strategy,
                    {
                        "mr_type": mr_type,
                        "branch_name": branch_name,
                        "commit_message": commit_message,
                        "author": author,
                        "changed_files_count": changed_files_count,
                        "lines_changed": lines_changed,
                    },
                ):
                    logger.info(f"匹配到策略: {strategy['name']} (MR类型: {mr_type})")
                    return strategy

            # 4. 返回默认策略
            return self._get_default_strategy()

        except Exception as e:
            logger.error(f"策略匹配失败: {e}")
            return self._get_default_strategy()

    def _detect_mr_type(self, branch_name: str, commit_message: str) -> str:
        """检测 MR 类型"""
        branch_lower = branch_name.lower()
        commit_lower = commit_message.lower()

        # Hotfix 优先级最高
        if "hotfix" in branch_lower or "hotfix" in commit_lower:
            return "hotfix"

        # Feature
        if "feature" in branch_lower or "feat" in commit_lower:
            return "feature"

        # Refactor
        if "refactor" in branch_lower or "refactor" in commit_lower:
            return "refactor"

        # Test
        if "test" in branch_lower or "test" in commit_lower:
            return "test"

        # Docs
        if "doc" in branch_lower or "chore" in commit_lower:
            return "docs"

        return "default"

    def _matches_trigger_conditions(self, strategy: dict, context: dict) -> bool:
        """检查策略是否匹配触发条件"""
        try:
            conditions_json = strategy.get("trigger_conditions", "{}")
            conditions = json.loads(conditions_json) if isinstance(conditions_json, str) else conditions_json

            # MR 类型匹配
            if "mr_types" in conditions:
                if context["mr_type"] not in conditions["mr_types"]:
                    return False

            # 分支模式匹配
            if "branch_patterns" in conditions:
                branch_pattern = conditions["branch_patterns"]
                if not re.match(branch_pattern, context["branch_name"]):
                    return False

            # 代码规模匹配
            if "max_files" in conditions:
                if context["changed_files_count"] > conditions["max_files"]:
                    return False

            if "max_lines" in conditions:
                if context["lines_changed"] > conditions["max_lines"]:
                    return False

            return True

        except Exception as e:
            logger.error(f"触发条件匹配失败: {e}")
            return False

    def _get_default_strategy(self) -> dict:
        """获取默认策略"""
        return {
            "name": "默认策略",
            "review_depth": "standard",
            "focus_areas": [],
            "strictness": 5,
            "trigger_conditions": "{}",
        }
