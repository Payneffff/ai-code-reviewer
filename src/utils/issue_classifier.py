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

    # 提示词中的中文分类名称 -> 代码中的英文枚举映射
    TYPE_NAME_MAPPING = {
        # 直接映射
        "bug": "bug",
        "security": "security",
        "performance": "performance",
        "code_smell": "code_smell",
        "best_practice": "best_practice",
        # 中文映射
        "安全": "security",
        "漏洞": "security",
        "错误": "bug",
        "bug": "bug",
        "缺陷": "bug",
        "性能": "performance",
        "效率": "performance",
        "规范": "code_smell",
        "风格": "code_smell",
        "债务": "code_smell",
        "建议": "best_practice",
        "注释": "best_practice",
        "文档": "best_practice",
        "最佳实践": "best_practice",
    }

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
        """尝试从文本中提取JSON格式的问题数据"""
        try:
            # 查找JSON代码块（支持多个JSON块，取包含issues的那个）
            json_matches = re.findall(r"```json\s*(.*?)\s*```", text, re.DOTALL)

            for json_str in json_matches:
                try:
                    data = json.loads(json_str)

                    # 检查是否是新的结构化格式（包含issues数组）
                    if isinstance(data, dict) and "issues" in data:
                        # 转换格式以兼容现有代码
                        issues = data["issues"]
                        # 添加score和summary到每个issue（如果需要）
                        for issue in issues:
                            issue["source"] = "json"  # 标记数据来源
                            # 如果LLM提供了置信度，使用LLM的；否则使用默认值
                            if "confidence" not in issue:
                                issue["confidence"] = 0.90
                            # 统一字段名：type -> issue_type
                            if "type" in issue and "issue_type" not in issue:
                                issue["issue_type"] = issue.pop("type")
                            # 标准化问题类型
                            if "issue_type" in issue:
                                issue["issue_type"] = self._normalize_issue_type(issue["issue_type"])
                        return issues

                except json.JSONDecodeError:
                    continue

            # 如果没有找到带issues的JSON块，尝试查找任何JSON数组
            if not json_matches:
                # 尝试直接解析整个文本
                try:
                    data = json.loads(text.strip())
                    if isinstance(data, list):
                        return data
                    elif isinstance(data, dict) and "issues" in data:
                        return data["issues"]
                except json.JSONDecodeError:
                    pass

        except Exception as e:
            logger.debug(f"JSON解析失败: {e}")

        return None

    def extract_score_from_json(self, text: str) -> int | None:
        """从JSON数据中提取评分"""
        try:
            json_matches = re.findall(r"```json\s*(.*?)\s*```", text, re.DOTALL)

            for json_str in json_matches:
                try:
                    data = json.loads(json_str)
                    if isinstance(data, dict) and "score" in data:
                        score = data["score"]
                        if isinstance(score, (int, float)) and 0 <= score <= 100:
                            return int(score)
                except json.JSONDecodeError:
                    continue

        except Exception as e:
            logger.debug(f"评分提取失败: {e}")

        return None

    def _classify_by_keywords(self, raw_review: str, file_path: str) -> list[dict[str, Any]]:
        """基于关键词分类"""
        issues = []
        lines = raw_review.split("\n")

        current_issue = {"description": [], "matched_keywords": [], "source": "keyword"}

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
                    current_issue = {"description": [], "matched_keywords": [], "source": "keyword"}

                current_issue["issue_type"] = detected_type
                current_issue["description"].append(line_stripped)
                current_issue["matched_keywords"].extend(matched_keywords)

        # 保存最后一个问题
        if current_issue.get("issue_type"):
            issues.append(self._finalize_issue(current_issue, file_path))

        return issues

    def _normalize_issue_type(self, issue_type: str) -> str:
        """标准化问题类型名称

        将提示词中的中文分类名称映射到代码中的英文枚举
        """
        if not issue_type:
            return "best_practice"

        # 转换为小写并去除空白
        normalized = issue_type.lower().strip()

        # 直接查找映射
        if normalized in self.TYPE_NAME_MAPPING:
            return self.TYPE_NAME_MAPPING[normalized]

        # 尝试部分匹配
        for key, value in self.TYPE_NAME_MAPPING.items():
            if key in normalized or normalized in key:
                return value

        # 默认返回 best_practice
        logger.debug(f"未知的问题类型: {issue_type}, 使用默认值 best_practice")
        return "best_practice"

    def _finalize_issue(self, issue_data: dict, file_path: str) -> dict[str, Any]:
        """完成问题对象的构建"""
        description = " ".join(issue_data.get("description", []))

        # 提取行号
        line_match = re.search(r"第(\d+)行|line\s*(\d+)", description)
        line_number = None
        if line_match:
            line_number = int(line_match.group(1) or line_match.group(2))

        # 标准化问题类型
        raw_issue_type = issue_data.get("issue_type", "best_practice")
        issue_type = self._normalize_issue_type(raw_issue_type)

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
        智能计算置信度 - 多维度评估问题可信度

        Args:
            issue_data: 当前问题字典（包含 matched_keywords）
            description: 问题描述
            issue_type: 检测到的问题类型

        Returns:
            置信度分数 (0.0-1.0)
        """
        # 基础置信度根据数据来源不同而不同
        source = issue_data.get("source", "keyword")  # keyword, llm, json

        if source == "json":
            # JSON格式数据来自LLM结构化输出，置信度较高
            base_confidence = 0.85
        elif source == "llm":
            # LLM直接分类的数据
            base_confidence = 0.75
        else:
            # 关键词匹配的数据
            base_confidence = 0.50

        confidence = base_confidence
        factors = []  # 记录影响置信度的因素

        # 1. 描述质量评估
        desc_length = len(description)
        if desc_length > 300:
            confidence += 0.08
            factors.append("详细描述")
        elif desc_length > 150:
            confidence += 0.05
            factors.append("较详细描述")
        elif desc_length < 30:
            confidence -= 0.10
            factors.append("描述过短")

        # 2. 关键词匹配质量
        matched_keywords = issue_data.get("matched_keywords", [])
        unique_keywords = set(matched_keywords)
        keyword_count = len(unique_keywords)

        if keyword_count >= 4:
            confidence += 0.10
            factors.append("多关键词匹配")
        elif keyword_count >= 2:
            confidence += 0.05
            factors.append("关键词匹配")
        elif keyword_count == 0 and source == "keyword":
            confidence -= 0.15
            factors.append("无关键词匹配")

        # 3. 问题类型明确性
        high_confidence_types = ["security", "bug"]
        medium_confidence_types = ["performance", "code_smell"]

        if issue_type in high_confidence_types:
            confidence += 0.08
            factors.append("高确定性类型")
        elif issue_type in medium_confidence_types:
            confidence += 0.04
            factors.append("中等确定性类型")

        # 4. 结构化信息完整性
        has_line_number = bool(re.search(r"第\d+行|line\s*\d+", description, re.IGNORECASE))
        has_code_example = "```" in description or "代码" in description
        has_suggestion = any(indicator in description.lower() for indicator in
                            ["建议", "推荐", "应该", "suggest", "recommend", "should", "fix"])

        if has_line_number:
            confidence += 0.05
            factors.append("包含行号")
        if has_code_example:
            confidence += 0.05
            factors.append("包含代码示例")
        if has_suggestion:
            confidence += 0.05
            factors.append("包含修复建议")

        # 5. 上下文完整性
        if issue_data.get("file_path") and issue_data.get("file_path") != "":
            confidence += 0.03
            factors.append("有文件路径")

        # 6. 描述语义质量（简单启发式）
        # 检查是否包含解释性词语
        explanation_words = ["因为", "由于", "导致", "原因", "because", "due to", "cause"]
        if any(word in description.lower() for word in explanation_words):
            confidence += 0.04
            factors.append("包含原因解释")

        # 根据数据来源设置不同的置信度上限
        if source == "json":
            max_confidence = 0.98  # JSON数据可以更自信
        elif source == "llm":
            max_confidence = 0.92
        else:
            max_confidence = 0.85  # 关键词分类上限较低

        final_confidence = round(max(0.30, min(max_confidence, confidence)), 2)

        logger.debug(f"置信度计算: {final_confidence} (基础: {base_confidence}, 因素: {factors})")
        return final_confidence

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
                # 标记数据来源为llm（如果不是json格式）
                for issue in issues:
                    if "source" not in issue:
                        issue["source"] = "llm"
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
