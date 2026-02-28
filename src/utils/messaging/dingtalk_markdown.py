"""钉钉 Markdown 格式清理工具

钉钉 Markdown 支持有限，需要清理和转换标准 Markdown 内容。
参考：https://open.dingtalk.com/document/robots/custom-robot-access
"""


class DingTalkMarkdownCleaner:
    """钉钉 Markdown 格式清理器"""

    # 钉钉支持的 Markdown 语法
    SUPPORTED_SYNTAX = {
        "title": "# 一级标题",
        "bold": "**加粗**",
        "italic": "*斜体*",
        "link": "[链接](https://open.dingtalk.com)",
        "image": "![图片](https://example.com/image.jpg)",
        "list": "- 列表",
        "quote": "> 引用",
        "code": "`代码`",
        "code_block": "```代码块```",
    }

    # 钉钉 Markdown 的特殊处理
    # 钉钉对某些字符的处理较宽松，主要问题在于：
    # 1. 代码块内容应该保持原样
    # 2. 过多的空行会被折叠
    # 3. 某些复杂 markdown 格式不支持
    # 因此我们主要做清理工作，不过度转义

    @classmethod
    def clean(cls, content: str) -> str:
        """
        清理和转换 Markdown 内容以适配钉钉

        Args:
            content: 原始 Markdown 内容

        Returns:
            清理后的 Markdown 内容
        """
        if not content:
            return ""

        lines = content.split("\n")
        result = []
        in_code_block = False

        for line in lines:
            # 检测代码块
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                result.append(line)
                continue

            if in_code_block:
                # 代码块内不处理
                result.append(line)
                continue

            # 处理普通行
            cleaned_line = cls._clean_line(line)
            result.append(cleaned_line)

        # 清理多余的空行
        cleaned_content = "\n".join(result)
        cleaned_content = cls._clean_extra_blank_lines(cleaned_content)

        return cleaned_content

    @classmethod
    def _clean_line(cls, line: str) -> str:
        """清理单行内容"""
        # 跳过空行
        if not line.strip():
            return line

        # 检测是否是标题行
        if line.strip().startswith("#"):
            return cls._clean_title_line(line)

        # 检测是否是列表项
        if line.strip().startswith(("- ", "* ", "+ ")):
            return cls._clean_list_line(line)

        # 检测是否是引用
        if line.strip().startswith(">"):
            return cls._clean_quote_line(line)

        # 检测是否是链接（独立行）
        if cls._is_standalone_link(line):
            return line

        # 普通行：转义特殊字符，但保护已有的 markdown 语法
        return cls._escape_special_chars(line)

    @classmethod
    def _clean_title_line(cls, line: str) -> str:
        """清理标题行"""
        import re

        # 标题中的特殊字符需要转义
        # 提取标题级别和内容
        match = re.match(r"^(#{1,6})\s+(.*)$", line)
        if match:
            level, title_text = match.groups()
            # 转义标题内容中的特殊字符
            cleaned_title = cls._escape_in_text(title_text)
            return f"{level} {cleaned_title}"
        return line

    @classmethod
    def _clean_list_line(cls, line: str) -> str:
        """清理列表行"""
        import re

        # 列表项内容中的特殊字符需要转义
        # 提取列表标记和内容
        match = re.match(r"^([-*+])\s+(.*)$", line)
        if match:
            marker, item_text = match.groups()
            # 转义列表项内容中的特殊字符
            cleaned_item = cls._escape_in_text(item_text)
            return f"{marker} {cleaned_item}"
        return line

    @classmethod
    def _clean_quote_line(cls, line: str) -> str:
        """清理引用行"""
        import re

        # 引用内容中的特殊字符需要转义
        match = re.match(r"^>\s*(.*)$", line)
        if match:
            quote_text = match.group(1)
            # 转义引用内容中的特殊字符
            cleaned_quote = cls._escape_in_text(quote_text)
            return f"> {cleaned_quote}"
        return line

    @classmethod
    def _is_standalone_link(cls, line: str) -> bool:
        """检测是否是独立的链接行"""
        import re

        # 匹配 [文本](URL) 格式
        pattern = r"^\[.*\]\(https?://.*\)$"
        return bool(re.match(pattern, line.strip()))

    @classmethod
    def _escape_special_chars(cls, text: str) -> str:
        """保护代码块和行内代码不被转义

        钉钉 Markdown 的主要问题是代码块外的内容可能被错误解析。
        我们不需要过度转义，主要确保代码块内容保持原样即可。
        """
        # 对于钉钉，我们主要保护代码块和行内代码
        # 其他内容保持原样，因为钉钉对标准 markdown 支持较好
        return text

    @classmethod
    def _escape_in_text(cls, text: str) -> str:
        """在纯文本中转义特殊字符（简化版）"""
        # 转义下划线
        return text.replace("_", "\\_")

    @classmethod
    def _clean_extra_blank_lines(cls, content: str) -> str:
        """清理多余的空行"""
        import re

        # 将连续的多个换行符替换为最多两个换行符
        # 钉钉对多个连续换行处理不佳
        cleaned = re.sub(r"\n{3,}", "\n\n", content)
        return cleaned

    @classmethod
    def format_review_result(cls, review_result: str) -> str:
        """
        格式化审查结果为钉钉友好的 Markdown

        Args:
            review_result: AI 生成的审查结果

        Returns:
            格式化后的审查结果
        """
        if not review_result:
            return ""

        lines = review_result.split("\n")
        formatted = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测问题类型行（通常以 - 开头或包含 "问题"）
            if line.startswith("-") or "问题" in line or "Issue" in line:
                formatted.append(f"**{line}**")
            # 检测代码行（通常包含代码特征）
            elif cls._may_be_code_line(line):
                formatted.append(f"`{line}`")
            else:
                formatted.append(line)

        return "\n".join(formatted)

    @classmethod
    def extract_markdown_for_dingtalk(cls, review_result: str) -> str:
        """
        从审查结果中提取适合钉钉显示的 Markdown 内容

        新的审查结果格式包含两部分：
        1. Markdown 报告（供人类阅读）
        2. JSON 结构化数据（供系统处理）

        此方法提取并返回 Markdown 部分，移除 JSON 部分

        Args:
            review_result: 完整的审查结果（包含 Markdown + JSON）

        Returns:
            清理后的 Markdown 内容（不含 JSON）
        """
        if not review_result:
            return ""

        # 查找 JSON 代码块的位置
        import re

        # 匹配 ```json ... ``` 代码块
        json_pattern = r"```json\s*\{[\s\S]*?\}\s*```"

        # 移除 JSON 代码块
        cleaned = re.sub(json_pattern, "", review_result)

        # 清理可能的残余空行
        cleaned = cls._clean_extra_blank_lines(cleaned)

        # 清理首尾空白
        cleaned = cleaned.strip()

        return cleaned

    @classmethod
    def _may_be_code_line(cls, line: str) -> bool:
        """判断一行是否可能是代码"""
        code_indicators = [
            "def ",  # Python 函数
            "class ",  # Python 类
            "function ",  # JS 函数
            "=>",  # JS 箭头函数
            "return",  # 返回语句
            "import ",  # 导入语句
            "from ",  # 导入语句
            "//",  # 单行注释
            "/*",  # 多行注释
            "#",  # Python 注释
            "(",  # 函数调用
            ")",  # 函数调用结束
            "{",  # 代码块开始
            "}",  # 代码块结束
            ";",  # 语句结束
        ]

        line_stripped = line.strip()
        for indicator in code_indicators:
            if indicator in line_stripped:
                return True

        # 如果包含太多特殊字符，也可能是代码
        special_chars = sum(1 for c in line_stripped if c in "(){}[];:=<>")
        if special_chars > 3:
            return True

        return False
