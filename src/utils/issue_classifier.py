import json
import re
from typing import Any

from src.llm.client import get_llm_client
from src.utils.log import logger

CRITICAL = "critical"
HIGH = "high"
MEDIUM = "medium"
LOW = "low"
INFO = "info"


class IssueClassifier:
    """问题分类器 - 将LLM审查结果结构化"""

    # 问题类型关键词映射
    TYPE_KEYWORDS = {
        "security": [
            "sql注入",
            "xss",
            "csrf",
            "注入",
            "漏洞",
            "安全",
            "sql injection",
            "xss",
            "csrf",
            "injection",
            "vulnerability",
            "敏感信息",
            "密钥",
            "密码",
            "password",
            "token",
            "key",
        ],
        "bug": [
            "空指针",
            "null pointer",
            "除零",
            "division by zero",
            "越界",
            "out of bounds",
            "逻辑错误",
            "logic error",
            "类型错误",
            "type error",
            "未定义",
            "undefined",
        ],
        "performance": [
            "循环嵌套",
            "nested loop",
            "n+1",
            "n+1 query",
            "内存泄漏",
            "memory leak",
            "性能",
            "performance",
            "索引",
            "index",
            "缓存",
            "cache",
        ],
        "code_smell": [
            "重复代码",
            "duplicate",
            "过长函数",
            "long function",
            "魔法数字",
            "magic number",
            "命名",
            "naming",
            "复杂度",
            "complexity",
        ],
        "best_practice": ["注释", "comment", "文档", "document", "最佳实践", "best practice", "建议", "suggest"],
    }

    def __init__(self):
        """初始化分类器"""
        try:
            self.client = get_llm_client()
        except Exception as e:
            logger.warning(f"LLM客户端初始化失败,将使用关键词分类: {e}")
            self.client = None

    def classify(self, raw_review: str, file_path: str = "") -> list[dict[str, Any]]:
        """
        分类原始审查结果

        Args:
            raw_review: LLM原始审查文本
            file_path: 被审查文件路径

        Returns:
            结构化问题列表
        """
        try:
            # 方法1: 尝试JSON解析(如果LLM输出是结构化的)
            issues = self._try_parse_json(raw_review)
            if issues:
                return issues

            # 方法2: 使用关键词分类
            issues = self._classify_by_keywords(raw_review, file_path)
            if issues:
                return issues

            # 方法3: 调用LLM进行分类
            if self.client:
                return self._classify_with_llm(raw_review, file_path)

            # 回退到关键词分类
            return self._classify_by_keywords(raw_review, file_path)

        except Exception as e:
            logger.error(f"分类失败: {e}")
            # 返回一个默认的问题对象
            return [
                {
                    "issue_type": "best_practice",
                    "severity": "info",
                    "title": "代码审查建议",
                    "description": raw_review[:200] if len(raw_review) > 200 else raw_review,
                    "file_path": file_path,
                    "confidence": 0.5,
                }
            ]

    def _try_parse_json(self, text: str) -> list[dict] | None:
        """尝试从文本中提取JSON"""
        try:
            # 查找JSON代码块
            json_match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # 尝试直接解析整个文本
                json_str = text.strip()

            data = json.loads(json_str)

            if isinstance(data, dict) and "issues" in data:
                return data["issues"]
            elif isinstance(data, list):
                return data

        except (json.JSONDecodeError, KeyError, AttributeError) as e:
            logger.debug(f"JSON解析失败: {e}")

        return None

    def _classify_by_keywords(self, raw_review: str, file_path: str) -> list[dict[str, Any]]:
        """基于关键词分类"""
        issues = []
        lines = raw_review.split("\n")

        current_issue = {"description": [], "matched_keywords": []}

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            # 检测问题类型
            detected_type = None
            matched_keywords = []
            for issue_type, keywords in self.TYPE_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in line_stripped.lower():
                        detected_type = issue_type
                        matched_keywords.append(keyword)
                        break
                if detected_type:
                    break

            if detected_type:
                if current_issue.get("issue_type"):
                    # 保存上一个问题
                    issues.append(self._finalize_issue(current_issue, file_path))
                    current_issue = {"description": [], "matched_keywords": []}

                current_issue["issue_type"] = detected_type
                current_issue["description"].append(line_stripped)
                current_issue["matched_keywords"].extend(matched_keywords)

        # 保存最后一个问题
        if current_issue.get("issue_type"):
            issues.append(self._finalize_issue(current_issue, file_path))

        return issues

    def _finalize_issue(self, issue_data: dict, file_path: str) -> dict[str, Any]:
        """完成问题对象的构建"""
        description = " ".join(issue_data.get("description", []))

        # 提取行号
        line_match = re.search(r"第(\d+)行|line\s*(\d+)", description)
        line_number = None
        if line_match:
            line_number = int(line_match.group(1) or line_match.group(2))

        issue_type = issue_data.get("issue_type", "best_practice")

        # 动态计算置信度
        confidence = self._calculate_confidence(issue_data, description, issue_type)

        # 计算严重程度
        severity = self.calculate_severity(
            issue_type=issue_type,
            confidence=confidence,
            impact_score=0.6,
        )

        # 提取标题(取描述的前50个字符)
        title = description[:50] + "..." if len(description) > 50 else description

        return {
            "issue_type": issue_type,
            "severity": severity,
            "title": title,
            "description": description,
            "file_path": file_path,
            "line_number": line_number,
            "confidence": confidence,
        }

    def _calculate_confidence(self, issue_data: dict, description: str, issue_type: str) -> float:
        """
        动态计算关键词分类的置信度

        Args:
            issue_data: 当前问题字典（包含 matched_keywords）
            description: 问题描述
            issue_type: 检测到的问题类型

        Returns:
            置信度分数 (0.0-1.0)
        """
        confidence = 0.50  # 基础置信度

        # 1. 根据描述长度调整
        desc_length = len(description)
        if desc_length > 200:
            confidence += 0.15
        elif desc_length > 100:
            confidence += 0.10
        elif desc_length > 50:
            confidence += 0.05

        # 2. 根据匹配的关键词数量调整
        matched_keywords = issue_data.get("matched_keywords", [])
        keyword_count = len(set(matched_keywords))  # 去重后计数
        if keyword_count >= 3:
            confidence += 0.15
        elif keyword_count >= 2:
            confidence += 0.10
        elif keyword_count >= 1:
            confidence += 0.05

        # 3. 根据问题类型的明确程度调整
        if issue_type in ["security", "bug"]:
            confidence += 0.10
        elif issue_type in ["performance", "code_smell"]:
            confidence += 0.05

        # 4. 如果包含具体建议，增加置信度
        suggestion_indicators = ["建议", "推荐", "应该", "suggest", "recommend", "should", "fix"]
        if any(indicator in description.lower() for indicator in suggestion_indicators):
            confidence += 0.10

        # 5. 如果包含代码示例或行号，增加置信度
        if re.search(r"第\d+行|line\s*\d+|```|代码", description, re.IGNORECASE):
            confidence += 0.10

        # 确保置信度在 0.35-0.90 之间（关键词分类的合理范围）
        return round(max(0.35, min(0.90, confidence)), 2)

    def _classify_with_llm(self, raw_review: str, file_path: str) -> list[dict[str, Any]]:
        """使用LLM进行分类"""
        try:
            prompt = f"""你是一个代码审查问题分类专家。请分析以下审查结果,将其结构化为JSON格式。

输出格式要求:
{{
  "issues": [
    {{
      "type": "bug|security|performance|code_smell|best_practice",
      "severity": "critical|high|medium|low|info",
      "title": "问题标题(简短描述)",
      "description": "详细描述",
      "file_path": "文件路径(如果能从上下文推断)",
      "line_number": 行号(如果能从上下文推断),
      "suggestion": "修复建议",
      "confidence": 0.0-1.0之间的置信度分数
    }}
  ]
}}

原始审查结果:
{raw_review}

文件路径: {file_path}

请只输出JSON,不要添加其他说明。"""

            messages = [
                {"role": "system", "content": "你是一个专业的代码审查分析专家。"},
                {"role": "user", "content": prompt},
            ]

            response = self.client.completions(messages=messages)

            # 解析LLM响应
            issues = self._try_parse_json(response)
            if issues:
                return issues

            logger.warning("LLM分类结果无法解析,回退到关键词分类")
            return self._classify_by_keywords(raw_review, file_path)

        except Exception as e:
            logger.error(f"LLM分类失败: {e}")
            return self._classify_by_keywords(raw_review, file_path)

    def calculate_severity(self, issue_type: str, confidence: float, impact_score: float) -> str:
        """
        计算问题严重程度

        Args:
            issue_type: 问题类型
            confidence: 置信度 (0.0-1.0)
            impact_score: 影响分数 (0.0-1.0)

        Returns:
            严重程度字符串
        """
        # Critical: 安全漏洞 + 高置信度
        if issue_type == "security" and confidence > 0.8:
            return CRITICAL

        # High: 安全漏洞(中等置信度) 或 Bug + 高影响
        if issue_type == "security" and confidence > 0.5:
            return HIGH
        if issue_type == "bug" and impact_score > 0.7:
            return HIGH
        if issue_type == "performance" and impact_score > 0.6:
            return HIGH

        # Medium: 代码异味、最佳实践
        if issue_type in ["code_smell", "best_practice"]:
            return MEDIUM

        # Low: 其他情况
        if confidence > 0.6:
            return LOW

        # Info: 低置信度
        return INFO
