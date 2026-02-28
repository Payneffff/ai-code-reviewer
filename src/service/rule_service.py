"""
自定义审查规则管理服务
Custom Review Rule Management Service
"""

import fnmatch
import json

from jinja2 import Template

from src.database.factory import DatabaseFactory
from src.utils.log import logger


class RuleService:
    """自定义审查规则管理服务"""

    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    async def create_rule(self, rule_data: dict, file_patterns: list[str] = None) -> int:
        """创建规则"""
        rule_id = await self.db.save_review_rule(rule_data)
        logger.debug(f"规则创建成功: {rule_data.get('name')} (ID: {rule_id})")

        # 保存文件模式关联
        if file_patterns:
            for pattern in file_patterns:
                if pattern.strip():
                    await self.db.save_rule_file_pattern(rule_id, pattern.strip())

        return rule_id

    async def get_rules(
        self,
        rule_id: int | None = None,
        project_id: int | None = None,
        enabled: bool | None = None,
        rule_type: str | None = None,
    ) -> list[dict]:
        """获取规则列表"""
        rules = await self.db.get_review_rules(
            project_id=project_id,
            enabled=enabled,
        )

        # 按 rule_id 过滤
        if rule_id:
            rules = [r for r in rules if r["id"] == rule_id]

        # 按类型过滤
        if rule_type:
            rules = [r for r in rules if r["rule_type"] == rule_type]

        return rules

    async def get_rule_with_patterns(self, rule_id: int) -> dict | None:
        """获取规则及其文件模式"""
        rules = await self.db.get_review_rules()
        if not rules:
            return None

        # 过滤出指定 rule_id
        rules = [r for r in rules if r["id"] == rule_id]
        if not rules:
            return None

        rule = rules[0]
        file_patterns = await self.db.get_rule_file_patterns(rule_id)
        return {"rule": rule, "file_patterns": file_patterns}

    async def update_rule(self, rule_id: int, rule_data: dict) -> bool:
        """更新规则"""
        success = await self.db.update_review_rule(rule_id, rule_data)
        if success:
            logger.debug(f"规则更新成功: ID {rule_id}")
        return success

    async def delete_rule(self, rule_id: int) -> bool:
        """删除规则"""
        success = await self.db.delete_review_rule(rule_id)
        if success:
            logger.debug(f"规则删除成功: ID {rule_id}")
        return success

    async def get_active_rules(self, project_id: int | None = None, file_path: str = "") -> list[dict]:
        """
        获取适用于特定项目和文件的活动规则

        Args:
            project_id: 项目ID（None表示获取全局规则）
            file_path: 文件路径（如 src/auth/login.py）

        Returns:
            按优先级排序的规则列表
        """
        try:
            # 1. 获取全局规则
            global_rules = await self.db.get_review_rules(project_id=None, enabled=True)

            # 2. 获取项目特定规则
            project_rules = []
            if project_id is not None:
                project_rules = await self.db.get_review_rules(project_id=project_id, enabled=True)

            # 3. 合并规则
            all_rules = global_rules + project_rules

            # 4. 根据文件路径过滤
            matched_rules = []
            for rule in all_rules:
                file_patterns = await self.db.get_rule_file_patterns(rule["id"])

                # 如果没有指定文件模式，默认匹配所有文件
                if not file_patterns:
                    matched_rules.append(rule)
                    continue

                # 检查文件路径是否匹配任何模式
                for pattern in file_patterns:
                    if fnmatch.fnmatch(file_path, pattern) or fnmatch.fnmatch(file_path, "*" + pattern):
                        matched_rules.append(rule)
                        break

            # 5. 按优先级排序（数字越大优先级越高）
            matched_rules.sort(key=lambda r: r.get("priority", 0), reverse=True)

            return matched_rules

        except Exception as e:
            logger.error(f"获取活动规则失败: {e}")
            return []

    async def render_custom_prompts(self, rules: list[dict], context: dict) -> str:
        """
        渲染自定义规则提示词

        Args:
            rules: 规则列表
            context: 上下文（diffs_text, commits_text, file_path等）

        Returns:
            合并后的提示词文本
        """
        try:
            if not rules:
                return ""

            # 使用 Jinja2 渲染每个规则的提示词
            rendered_prompts = []
            for rule in rules:
                try:
                    template = Template(rule["prompt_template"])
                    rendered = template.render(**context)
                    rendered_prompts.append(f"**{rule['name']}**\n{rendered}")
                except Exception as e:
                    logger.warning(f"渲染规则 {rule['name']} 失败: {e}")
                    continue

            # 合并所有规则
            return "\n\n".join(rendered_prompts)

        except Exception as e:
            logger.error(f"渲染自定义规则失败: {e}")
            return ""

    async def match_keywords_triggers(self, rules: list[dict], context: dict) -> list[dict]:
        """
        根据关键词匹配触发规则

        Args:
            rules: 规则列表
            context: 上下文（包含diffs_text, commits_text等）

        Returns:
            匹配的规则列表（包含关键词匹配的规则）
        """
        try:
            matched_rules = []

            # 合并所有文本内容用于关键词匹配
            all_text = ""
            if "diffs_text" in context:
                all_text += context["diffs_text"] + " "
            if "commits_text" in context:
                all_text += context["commits_text"]
            if "file_path" in context:
                all_text += " " + context["file_path"]

            all_text_lower = all_text.lower()

            for rule in rules:
                # 检查关键词
                keywords_json = rule.get("keywords", "[]")
                keywords = json.loads(keywords_json) if isinstance(keywords_json, str) else keywords_json

                if not keywords:
                    # 没有关键词，默认匹配
                    matched_rules.append(rule)
                    continue

                # 检查是否有任何关键词在文本中
                for keyword in keywords:
                    if keyword.lower() in all_text_lower:
                        matched_rules.append(rule)
                        break

            return matched_rules

        except Exception as e:
            logger.error(f"关键词匹配失败: {e}")
            return []
