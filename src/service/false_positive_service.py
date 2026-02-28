"""
误报规则服务
False Positive Rule Service

提供误报规则的管理和过滤功能，避免重复标记相同的问题。
"""

import re
from datetime import datetime, timezone

from src.database import DatabaseFactory, FalsePositiveRuleData
from src.utils.log import logger


class FalsePositiveService:
    """误报规则管理服务"""

    KEYWORD_PATTERNS = [
        "空指针",
        "SQL注入",
        "XSS",
        "CSRF",
        "内存泄漏",
        "死循环",
        "除零",
        "越界",
        "类型错误",
        "逻辑错误",
        "命名",
        "复杂度",
        "魔法数字",
        "重复代码",
        "性能",
        "安全",
        "最佳实践",
        "代码风格",
        "注释",
    ]

    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    def extract_file_pattern(self, file_path: str) -> str:
        """
        从文件路径提取模式

        Args:
            file_path: 文件路径，如 "src/service/user_service.py"

        Returns:
            文件模式，如 "*.py" 或 "*user_service.py"

        Examples:
            >>> extract_file_pattern("src/service/user_service.py")
            "*.py"
            >>> extract_file_pattern("utils/helper.ts")
            "*.ts"
        """
        # 处理 None 和 NaN 值（来自数据库的 NULL）
        if file_path is None or (isinstance(file_path, float) and file_path != file_path):
            return "*"

        # 确保是字符串类型
        file_path = str(file_path) if file_path else ""

        if not file_path:
            return "*"

        # 提取文件名
        if "/" in file_path:
            filename = file_path.split("/")[-1]
        elif "\\" in file_path:
            filename = file_path.split("\\")[-1]
        else:
            filename = file_path

        # 提取扩展名
        if "." in filename:
            ext = filename.split(".")[-1]
            return f"*.{ext}"

        # 如果没有扩展名，返回文件名通配符
        return f"*{filename}"

    def extract_line_pattern(self, suggestion: str) -> str:
        """
        从建议中提取关键模式

        Args:
            suggestion: 建议文本

        Returns:
            关键词或建议的前 20 个字符
        """
        # 处理 None 和 NaN 值（来自数据库的 NULL）
        if suggestion is None or (isinstance(suggestion, float) and suggestion != suggestion):
            return ""

        # 确保是字符串类型
        suggestion = str(suggestion) if suggestion else ""

        if not suggestion:
            return ""

        # 尝试匹配预定义的关键词
        for keyword in self.KEYWORD_PATTERNS:
            if keyword in suggestion:
                return keyword

        # 如果没有匹配关键词，返回前 20 个字符
        return suggestion[:20] if len(suggestion) > 20 else suggestion

    async def create_rule_from_issue(
        self,
        issue_id: int,
        user_id: int,
        project_id: int,
        file_path: str,
        suggestion: str,
    ) -> int:
        """
        从问题创建误报规则

        Args:
            issue_id: 问题 ID
            user_id: 用户 ID
            project_id: 项目 ID
            file_path: 文件路径
            suggestion: 建议内容

        Returns:
            创建的规则 ID
        """
        rule = FalsePositiveRuleData(
            project_id=project_id,
            rule_id=f"fp_issue_{issue_id}",
            file_pattern=self.extract_file_pattern(file_path),
            line_pattern=self.extract_line_pattern(suggestion),
            created_by=user_id,
            created_at=int(datetime.now(timezone.utc).timestamp()),
        )

        rule_id = await self.db.insert_false_positive_rule(rule)
        logger.debug(f"创建误报规则: rule_id={rule_id}, file_pattern={rule.file_pattern}")
        return rule_id

    def matches_rule(self, issue: dict, file_path: str, rule: dict) -> bool:
        """
        检查问题是否匹配误报规则

        Args:
            issue: 问题字典
            file_path: 文件路径
            rule: 规则字典

        Returns:
            是否匹配规则
        """
        # 检查文件模式
        file_pattern = rule.get("file_pattern", "")
        if file_pattern:
            if "*" in file_pattern:
                # 通配符匹配: *.py -> 以 .py 结尾
                pattern = file_pattern.replace("*", ".*")
                pattern = f"^{pattern}$"
                try:
                    if not re.search(pattern, file_path):
                        return False
                except re.error:
                    # 正则表达式错误，回退到简单的字符串匹配
                    if not file_path.endswith(file_pattern.replace("*", "")):
                        return False
            elif file_pattern not in file_path:
                return False

        # 检查行模式（如果有的话）
        line_pattern = rule.get("line_pattern", "")
        if line_pattern:
            # 检查描述
            description = issue.get("description", "")
            title = issue.get("title", "")
            suggestion = issue.get("suggestion", "")

            # 如果标题、描述或建议中包含关键词，则匹配
            if line_pattern not in description and line_pattern not in title and line_pattern not in suggestion:
                return False

        return True

    async def should_filter_issue(self, issue: dict, file_path: str, project_id: int) -> bool:
        """
        检查是否应该过滤此问题

        Args:
            issue: 问题字典
            file_path: 文件路径
            project_id: 项目 ID

        Returns:
            是否应该过滤此问题
        """
        try:
            # 获取项目的误报规则
            df_rules = await self.db.get_false_positive_rules(project_id=project_id)

            if df_rules.empty:
                return False

            # 检查是否匹配任何规则
            for _, rule in df_rules.iterrows():
                if self.matches_rule(issue, file_path, rule.to_dict()):
                    logger.debug(f"匹配误报规则: rule_id={rule.get('rule_id')}, file_pattern={rule.get('file_pattern')}")
                    return True

            return False
        except Exception as e:
            logger.error(f"检查误报规则失败: {e}")
            return False

    async def get_rules(self, project_id: int | None = None) -> list[dict]:
        """
        获取误报规则列表

        Args:
            project_id: 项目 ID（可选）

        Returns:
            误报规则列表
        """
        try:
            df_rules = await self.db.get_false_positive_rules(project_id=project_id)
            return df_rules.to_dict("records") if not df_rules.empty else []
        except Exception as e:
            logger.error(f"获取误报规则失败: {e}")
            return []

    async def get_recent_patterns(self, project_id: int, limit: int = 5) -> list[dict]:
        """
        获取最近的误报模式摘要

        Args:
            project_id: 项目 ID
            limit: 返回数量限制

        Returns:
            误报模式列表
        """
        try:
            df_rules = await self.db.get_false_positive_rules(project_id=project_id)

            if df_rules.empty:
                return []

            # 按时间倒序，取最近的 N 条
            df_rules = df_rules.sort_values("created_at", ascending=False).head(limit)

            return [
                {
                    "line_pattern": row.get("line_pattern", ""),
                    "file_pattern": row.get("file_pattern", ""),
                }
                for _, row in df_rules.iterrows()
            ]
        except Exception as e:
            logger.error(f"获取误报模式失败: {e}")
            return []
