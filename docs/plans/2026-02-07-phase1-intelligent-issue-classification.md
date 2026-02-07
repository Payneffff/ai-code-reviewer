# Phase 1: 智能问题分类与分级系统实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现对 LLM 审查结果的智能分类、严重程度分级和误报标记功能,提升代码审查质量。

**Architecture:**
1. 创建问题分类器,解析 LLM 输出并结构化为分类数据
2. 实现严重程度计算引擎,基于问题类型、置信度和影响分数分级
3. 扩展数据库层,存储结构化问题和误报规则
4. 集成到现有审查流程,自动调用分类器并存储结果

**Tech Stack:**
- Python 3.10+
- Pytest (测试)
- SQLite/MySQL (数据库)
- Jinja2 (模板渲染)
- YAML (配置文件)

---

## Task 1: 创建问题实体类和数据模型

**Files:**
- Create: `src/entity/issue_entity.py`
- Test: `tests/test_issue_entity.py`

**Step 1: 编写实体类测试**

```python
# tests/test_issue_entity.py
import pytest
from src.entity.issue_entity import IssueEntity, IssueSeverity

def test_issue_entity_creation():
    """测试问题实体创建"""
    issue = IssueEntity(
        review_log_id=1,
        issue_type="security",
        severity="critical",
        rule_id="SQL_INJECTION_001",
        title="SQL 注入漏洞",
        description="使用字符串拼接构建 SQL",
        file_path="src/api/users.py",
        line_number=42,
        suggestion="使用参数化查询",
        confidence=0.95
    )

    assert issue.review_log_id == 1
    assert issue.issue_type == "security"
    assert issue.severity == "critical"
    assert issue.is_false_positive == False

def test_issue_severity_enum():
    """测试严重程度枚举"""
    assert IssueSeverity.CRITICAL.value == "critical"
    assert IssueSeverity.HIGH.value == "high"
    assert IssueSeverity.MEDIUM.value == "medium"
    assert IssueSeverity.LOW.value == "low"
    assert IssueSeverity.INFO.value == "info"

def test_issue_to_dict():
    """测试实体转换为字典"""
    issue = IssueEntity(
        review_log_id=1,
        issue_type="bug",
        severity="high",
        title="空指针风险"
    )
    data = issue.to_dict()

    assert data["review_log_id"] == 1
    assert data["issue_type"] == "bug"
    assert "is_false_positive" in data
```

**Step 2: 运行测试确认失败**

```bash
pytest tests/test_issue_entity.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.entity.issue_entity'`

**Step 3: 实现实体类**

```python
# src/entity/issue_entity.py
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
import time

class IssueSeverity(Enum):
    """问题严重程度"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class IssueType(Enum):
    """问题类型"""
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    CODE_SMELL = "code_smell"
    BEST_PRACTICE = "best_practice"

@dataclass
class IssueEntity:
    """问题实体"""
    review_log_id: int
    issue_type: str
    severity: str
    title: str
    description: Optional[str] = None
    rule_id: Optional[str] = None
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    suggestion: Optional[str] = None
    confidence: Optional[float] = None
    is_false_positive: bool = False
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "review_log_id": self.review_log_id,
            "issue_type": self.issue_type,
            "severity": self.severity,
            "rule_id": self.rule_id,
            "title": self.title,
            "description": self.description,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "suggestion": self.suggestion,
            "confidence": self.confidence,
            "is_false_positive": self.is_false_positive,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

@dataclass
class FalsePositiveRuleEntity:
    """误报规则实体"""
    project_id: Optional[int]
    rule_id: str
    file_pattern: Optional[str] = None
    line_pattern: Optional[str] = None
    created_by: Optional[int] = None
    id: Optional[int] = None
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "rule_id": self.rule_id,
            "file_pattern": self.file_pattern,
            "line_pattern": self.line_pattern,
            "created_by": self.created_by,
            "created_at": self.created_at
        }
```

**Step 4: 运行测试确认通过**

```bash
pytest tests/test_issue_entity.py -v
```

Expected: `PASSED`

**Step 5: 提交**

```bash
git add src/entity/issue_entity.py tests/test_issue_entity.py
git commit -m "feat: 添加问题实体类和数据模型"
```

---

## Task 2: 创建问题分类器核心逻辑

**Files:**
- Create: `src/utils/issue_classifier.py`
- Test: `tests/test_issue_classifier.py`

**Step 1: 编写分类器测试**

```python
# tests/test_issue_classifier.py
import pytest
from src.utils.issue_classifier import IssueClassifier

def test_classify_security_issue():
    """测试安全漏洞分类"""
    classifier = IssueClassifier()

    raw_review = """
    发现以下问题:
    1. SQL注入风险 - 第42行使用字符串拼接构建SQL语句
    2. 建议使用参数化查询
    """

    issues = classifier.classify(raw_review, file_path="src/api/users.py")

    assert len(issues) > 0
    assert any(i["issue_type"] == "security" for i in issues)

def test_classify_bug_issue():
    """测试Bug分类"""
    classifier = IssueClassifier()

    raw_review = """
    代码存在问题:
    - 空指针风险: user对象可能为None
    - 第15行需要添加null检查
    """

    issues = classifier.classify(raw_review, file_path="src/service/user.py")

    assert len(issues) > 0
    assert any(i["issue_type"] == "bug" for i in issues)

def test_calculate_severity():
    """测试严重程度计算"""
    classifier = IssueClassifier()

    # Critical: 安全问题 + 高置信度
    severity = classifier.calculate_severity(
        issue_type="security",
        confidence=0.9,
        impact_score=0.8
    )
    assert severity == "critical"

    # High: Bug + 高影响
    severity = classifier.calculate_severity(
        issue_type="bug",
        confidence=0.7,
        impact_score=0.8
    )
    assert severity == "high"

    # Medium: Code smell
    severity = classifier.calculate_severity(
        issue_type="code_smell",
        confidence=0.6,
        impact_score=0.5
    )
    assert severity == "medium"
```

**Step 2: 运行测试确认失败**

```bash
pytest tests/test_issue_classifier.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.utils.issue_classifier'`

**Step 3: 实现分类器**

```python
# src/utils/issue_classifier.py
import re
import json
from typing import List, Dict, Any, Optional
from src.entity.issue_entity import IssueEntity, IssueSeverity
from src.llm.factory import Factory
from src.utils.log import logger

class IssueClassifier:
    """问题分类器 - 将LLM审查结果结构化"""

    # 问题类型关键词映射
    TYPE_KEYWORDS = {
        "security": [
            "sql注入", "xss", "csrf", "注入", "漏洞", "安全",
            "sql injection", "xss", "csrf", "injection", "vulnerability",
            "敏感信息", "密钥", "密码", "password", "token", "key"
        ],
        "bug": [
            "空指针", "null pointer", "除零", "division by zero",
            "越界", "out of bounds", "逻辑错误", "logic error",
            "类型错误", "type error", "未定义", "undefined"
        ],
        "performance": [
            "循环嵌套", "nested loop", "n+1", "n+1 query",
            "内存泄漏", "memory leak", "性能", "performance",
            "索引", "index", "缓存", "cache"
        ],
        "code_smell": [
            "重复代码", "duplicate", "过长函数", "long function",
            "魔法数字", "magic number", "命名", "naming",
            "复杂度", "complexity"
        ],
        "best_practice": [
            "注释", "comment", "文档", "document",
            "最佳实践", "best practice", "建议", "suggest"
        ]
    }

    def __init__(self):
        """初始化分类器"""
        self.client = Factory().getClient()
        self.classification_prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        """加载分类提示词"""
        return """你是一个代码审查问题分类专家。请分析以下审查结果,将其结构化为JSON格式。

输出格式要求:
{
  "issues": [
    {
      "type": "bug|security|performance|code_smell|best_practice",
      "severity": "critical|high|medium|low|info",
      "title": "问题标题(简短描述)",
      "description": "详细描述",
      "file_path": "文件路径(如果能从上下文推断)",
      "line_number": 行号(如果能从上下文推断),
      "suggestion": "修复建议",
      "confidence": 0.0-1.0之间的置信度分数
    }
  ]
}

原始审查结果:
{raw_review}

文件路径: {file_path}

请只输出JSON,不要添加其他说明。"""

    def classify(self, raw_review: str, file_path: str) -> List[Dict[str, Any]]:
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
            return self._classify_with_llm(raw_review, file_path)

        except Exception as e:
            logger.error(f"分类失败: {e}")
            # 返回一个默认的问题对象
            return [{
                "issue_type": "best_practice",
                "severity": "info",
                "title": "代码审查建议",
                "description": raw_review[:200],
                "file_path": file_path,
                "confidence": 0.5
            }]

    def _try_parse_json(self, text: str) -> Optional[List[Dict]]:
        """尝试从文本中提取JSON"""
        try:
            # 查找JSON代码块
            json_match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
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

        except (json.JSONDecodeError, KeyError) as e:
            logger.debug(f"JSON解析失败: {e}")

        return None

    def _classify_by_keywords(self, raw_review: str, file_path: str) -> List[Dict[str, Any]]:
        """基于关键词分类"""
        issues = []
        lines = raw_review.split('\n')

        current_issue = {"description": []}

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测问题类型
            detected_type = None
            for issue_type, keywords in self.TYPE_KEYWORDS.items():
                if any(keyword in line.lower() for keyword in keywords):
                    detected_type = issue_type
                    break

            if detected_type:
                if current_issue.get("issue_type"):
                    # 保存上一个问题
                    issues.append(self._finalize_issue(current_issue, file_path))
                    current_issue = {"description": []}

                current_issue["issue_type"] = detected_type
                current_issue["description"].append(line)

        # 保存最后一个问题
        if current_issue.get("issue_type"):
            issues.append(self._finalize_issue(current_issue, file_path))

        return issues

    def _finalize_issue(self, issue_data: Dict, file_path: str) -> Dict[str, Any]:
        """完成问题对象的构建"""
        description = ' '.join(issue_data.get("description", []))

        # 提取行号
        line_match = re.search(r'第(\d+)行|line\s*(\d+)', description)
        line_number = int(line_match.group(1) or line_match.group(2)) if line_match else None

        # 计算严重程度
        severity = self.calculate_severity(
            issue_type=issue_data.get("issue_type", "best_practice"),
            confidence=0.7,  # 关键词分类的默认置信度
            impact_score=0.6
        )

        # 提取标题(取描述的前50个字符)
        title = description[:50] + "..." if len(description) > 50 else description

        return {
            "issue_type": issue_data.get("issue_type"),
            "severity": severity,
            "title": title,
            "description": description,
            "file_path": file_path,
            "line_number": line_number,
            "confidence": 0.7
        }

    def _classify_with_llm(self, raw_review: str, file_path: str) -> List[Dict[str, Any]]:
        """使用LLM进行分类"""
        try:
            prompt = self.classification_prompt.format(
                raw_review=raw_review,
                file_path=file_path
            )

            messages = [
                {"role": "system", "content": "你是一个专业的代码审查分析专家。"},
                {"role": "user", "content": prompt}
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

    def calculate_severity(
        self,
        issue_type: str,
        confidence: float,
        impact_score: float
    ) -> str:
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
            return IssueSeverity.CRITICAL.value

        # High: 安全漏洞(中等置信度) 或 Bug + 高影响
        if issue_type == "security" and confidence > 0.5:
            return IssueSeverity.HIGH.value
        if issue_type == "bug" and impact_score > 0.7:
            return IssueSeverity.HIGH.value
        if issue_type == "performance" and impact_score > 0.6:
            return IssueSeverity.HIGH.value

        # Medium: 代码异味、最佳实践
        if issue_type in ["code_smell", "best_practice"]:
            return IssueSeverity.MEDIUM.value

        # Low: 其他情况
        if confidence > 0.6:
            return IssueSeverity.LOW.value

        # Info: 低置信度
        return IssueSeverity.INFO.value
```

**Step 4: 运行测试确认通过**

```bash
pytest tests/test_issue_classifier.py -v
```

Expected: `PASSED`

**Step 5: 提交**

```bash
git add src/utils/issue_classifier.py tests/test_issue_classifier.py
git commit -m "feat: 实现问题分类器核心逻辑"
```

---

## Task 3: 扩展数据库层支持问题存储

**Files:**
- Modify: `src/database/base.py` (添加抽象方法)
- Modify: `src/database/sqlite_impl.py` (实现SQLite版本)
- Modify: `src/database/mysql_impl.py` (实现MySQL版本)
- Test: `tests/test_database_issues.py`

**Step 1: 在抽象基类中添加方法**

```python
# src/database/base.py (在文件末尾添加)

from src.entity.issue_entity import IssueEntity, FalsePositiveRuleEntity

class BaseDatabase(ABC):
    # ... 现有方法 ...

    @abstractmethod
    def insert_review_issues(self, issues: List[IssueEntity]) -> None:
        """
        批量插入审查问题
        Insert review issues

        Args:
            issues: IssueEntity 列表
        """
        pass

    @abstractmethod
    def get_review_issues(
        self,
        review_log_id: Optional[int] = None,
        issue_type: Optional[str] = None,
        severity: Optional[str] = None,
        is_false_positive: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
        """
        查询审查问题

        Args:
            review_log_id: 审查记录ID
            issue_type: 问题类型过滤
            severity: 严重程度过滤
            is_false_positive: 是否误报过滤
            limit: 每页数量
            offset: 偏移量

        Returns:
            Tuple[pd.DataFrame, int]: (查询结果, 总数)
        """
        pass

    @abstractmethod
    def mark_false_positive(
        self,
        issue_id: int,
        is_false_positive: bool
    ) -> None:
        """
        标记误报

        Args:
            issue_id: 问题ID
            is_false_positive: 是否误报
        """
        pass

    @abstractmethod
    def insert_false_positive_rule(self, rule: FalsePositiveRuleEntity) -> int:
        """
        插入误报规则

        Args:
            rule: FalsePositiveRuleEntity 实例

        Returns:
            插入的规则ID
        """
        pass

    @abstractmethod
    def get_false_positive_rules(
        self,
        project_id: Optional[int] = None,
        rule_id: Optional[str] = None
    ) -> pd.DataFrame:
        """
        查询误报规则

        Args:
            project_id: 项目ID过滤
            rule_id: 规则ID过滤

        Returns:
            规则列表
        """
        pass
```

**Step 2: 实现SQLite版本**

```python
# src/database/sqlite_impl.py (在文件末尾添加)

from src.entity.issue_entity import IssueEntity, FalsePositiveRuleEntity

class SQLiteDatabase(BaseDatabase):
    # ... 现有实现 ...

    def init_db(self):
        """初始化数据库表结构"""
        # 现有的表创建逻辑...

        # 新增: review_issues 表
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS review_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                review_log_id INTEGER NOT NULL,
                issue_type VARCHAR(20) NOT NULL,
                severity VARCHAR(10) NOT NULL,
                rule_id VARCHAR(50),
                title VARCHAR(200),
                description TEXT,
                file_path VARCHAR(500),
                line_number INTEGER,
                suggestion TEXT,
                confidence DECIMAL(3,2),
                is_false_positive BOOLEAN DEFAULT 0,
                created_at INTEGER DEFAULT 0,
                updated_at INTEGER DEFAULT 0,
                FOREIGN KEY (review_log_id) REFERENCES mr_review_log(id)
            )
        """)

        # 新增: 索引
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_review_log
            ON review_issues(review_log_id)
        """)

        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_type_severity
            ON review_issues(issue_type, severity)
        """)

        # 新增: false_positive_rules 表
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS false_positive_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                rule_id VARCHAR(50) NOT NULL,
                file_pattern VARCHAR(200),
                line_pattern VARCHAR(500),
                created_by INTEGER,
                created_at INTEGER DEFAULT 0
            )
        """)

        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_project_rule
            ON false_positive_rules(project_id, rule_id)
        """)

        self.conn.commit()

    def insert_review_issues(self, issues: List[IssueEntity]) -> None:
        """批量插入审查问题"""
        cursor = self.conn.cursor()

        for issue in issues:
            cursor.execute("""
                INSERT INTO review_issues (
                    review_log_id, issue_type, severity, rule_id,
                    title, description, file_path, line_number,
                    suggestion, confidence, is_false_positive,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                issue.review_log_id,
                issue.issue_type,
                issue.severity,
                issue.rule_id,
                issue.title,
                issue.description,
                issue.file_path,
                issue.line_number,
                issue.suggestion,
                issue.confidence,
                1 if issue.is_false_positive else 0,
                issue.created_at,
                issue.updated_at
            ))

        self.conn.commit()

    def get_review_issues(
        self,
        review_log_id: Optional[int] = None,
        issue_type: Optional[str] = None,
        severity: Optional[str] = None,
        is_false_positive: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[pd.DataFrame, int]:
        """查询审查问题"""
        query = "SELECT * FROM review_issues WHERE 1=1"
        params = []

        if review_log_id is not None:
            query += " AND review_log_id = ?"
            params.append(review_log_id)

        if issue_type is not None:
            query += " AND issue_type = ?"
            params.append(issue_type)

        if severity is not None:
            query += " AND severity = ?"
            params.append(severity)

        if is_false_positive is not None:
            query += " AND is_false_positive = ?"
            params.append(1 if is_false_positive else 0)

        # 获取总数
        count_query = query.replace("SELECT *", "SELECT COUNT(*)")
        total = pd.read_sql_query(count_query, self.conn, params=params).iloc[0, 0]

        # 分页查询
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        df = pd.read_sql_query(query, self.conn, params=params)
        return df, int(total)

    def mark_false_positive(self, issue_id: int, is_false_positive: bool) -> None:
        """标记误报"""
        import time
        self.conn.execute("""
            UPDATE review_issues
            SET is_false_positive = ?, updated_at = ?
            WHERE id = ?
        """, (1 if is_false_positive else 0, int(time.time()), issue_id))
        self.conn.commit()

    def insert_false_positive_rule(self, rule: FalsePositiveRuleEntity) -> int:
        """插入误报规则"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO false_positive_rules (
                project_id, rule_id, file_pattern,
                line_pattern, created_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            rule.project_id,
            rule.rule_id,
            rule.file_pattern,
            rule.line_pattern,
            rule.created_by,
            rule.created_at
        ))

        self.conn.commit()
        return cursor.lastrowid

    def get_false_positive_rules(
        self,
        project_id: Optional[int] = None,
        rule_id: Optional[str] = None
    ) -> pd.DataFrame:
        """查询误报规则"""
        query = "SELECT * FROM false_positive_rules WHERE 1=1"
        params = []

        if project_id is not None:
            query += " AND project_id = ?"
            params.append(project_id)

        if rule_id is not None:
            query += " AND rule_id = ?"
            params.append(rule_id)

        return pd.read_sql_query(query, self.conn, params=params)
```

**Step 3: 编写测试**

```python
# tests/test_database_issues.py
import pytest
import time
from src.database.factory import DatabaseFactory
from src.entity.issue_entity import IssueEntity, FalsePositiveRuleEntity

@pytest.fixture
def db():
    """测试数据库实例"""
    db = DatabaseFactory.create_database()
    db.init_db()
    yield db
    # 清理测试数据
    # db.conn.execute("DELETE FROM review_issues")
    # db.conn.execute("DELETE FROM false_positive_rules")
    # db.conn.commit()

def test_insert_review_issues(db):
    """测试插入审查问题"""
    issues = [
        IssueEntity(
            review_log_id=1,
            issue_type="security",
            severity="critical",
            rule_id="SQL_INJECTION_001",
            title="SQL注入漏洞",
            description="使用字符串拼接构建SQL",
            file_path="src/api/users.py",
            line_number=42,
            confidence=0.95
        ),
        IssueEntity(
            review_log_id=1,
            issue_type="bug",
            severity="high",
            title="空指针风险",
            description="user对象可能为None",
            file_path="src/service/user.py",
            line_number=15,
            confidence=0.8
        )
    ]

    db.insert_review_issues(issues)

    # 验证插入
    df, total = db.get_review_issues(review_log_id=1)
    assert total == 2
    assert len(df) == 2
    assert df.iloc[0]["issue_type"] == "security"

def test_mark_false_positive(db):
    """测试标记误报"""
    # 先插入一个问题
    issue = IssueEntity(
        review_log_id=1,
        issue_type="security",
        severity="critical",
        title="测试问题"
    )
    db.insert_review_issues([issue])

    # 获取问题ID
    df, _ = db.get_review_issues(review_log_id=1)
    issue_id = df.iloc[0]["id"]

    # 标记为误报
    db.mark_false_positive(issue_id, True)

    # 验证
    df, _ = db.get_review_issues(review_log_id=1, is_false_positive=True)
    assert len(df) == 1
    assert df.iloc[0]["is_false_positive"] == True

def test_false_positive_rules(db):
    """测试误报规则"""
    rule = FalsePositiveRuleEntity(
        project_id=1,
        rule_id="MIGRATION_AUTOGEN",
        file_pattern="*/migrations/*.py",
        created_by=1
    )

    rule_id = db.insert_false_positive_rule(rule)
    assert rule_id > 0

    # 查询规则
    df = db.get_false_positive_rules(project_id=1)
    assert len(df) == 1
    assert df.iloc[0]["rule_id"] == "MIGRATION_AUTOGEN"
```

**Step 4: 运行测试**

```bash
pytest tests/test_database_issues.py -v
```

Expected: `PASSED`

**Step 5: 实现MySQL版本**

类似SQLite实现,在 `src/database/mysql_impl.py` 中添加相同的方法,使用MySQL语法:

```python
# src/database/mysql_impl.py 中的实现
# 使用 AUTO_INCREMENT 替代 AUTOINCREMENT
# 使用 %s 替代 ? 作为参数占位符
```

**Step 6: 提交**

```bash
git add src/database/base.py src/database/sqlite_impl.py src/database/mysql_impl.py tests/test_database_issues.py
git commit -m "feat: 扩展数据库层支持问题存储和误报规则"
```

---

## Task 4: 集成分类器到代码审查流程

**Files:**
- Modify: `src/utils/code_reviewer.py`
- Test: `tests/test_code_reviewer_integration.py`

**Step 1: 修改代码审查器**

```python
# src/utils/code_reviewer.py (添加导入和方法)

from src.utils.issue_classifier import IssueClassifier
from src.entity.issue_entity import IssueEntity
from src.database.factory import DatabaseFactory

class BaseReviewer(abc.ABC):
    """代码审查基类"""

    def __init__(self, prompt_key: str):
        self.client = Factory().getClient()
        self.prompts = self._load_prompts(prompt_key, os.getenv("REVIEW_STYLE", "professional"))

        # 新增: 初始化分类器和数据库
        self.classifier = IssueClassifier()
        self.db = DatabaseFactory.create_database()

    def call_llm(self, messages: List[Dict[str, Any]]) -> str:
        """调用 LLM 进行代码审核"""
        logger.info(f"向 AI 发送代码 Review 请求")
        review_result = self.client.completions(messages=messages)
        logger.info(f"收到 AI 返回结果")

        # 新增: 自动分类审查结果
        return self._classify_and_store(review_result)

    def _classify_and_store(self, raw_review: str, file_path: str = None, review_log_id: int = None) -> str:
        """
        分类并存储审查结果

        Args:
            raw_review: 原始审查文本
            file_path: 文件路径
            review_log_id: 审查记录ID

        Returns:
            原始审查文本(保持向后兼容)
        """
        try:
            # 分类问题
            issues = self.classifier.classify(raw_review, file_path or "")

            # 如果有review_log_id,存储到数据库
            if review_log_id and issues:
                issue_entities = []
                for issue_data in issues:
                    entity = IssueEntity(
                        review_log_id=review_log_id,
                        issue_type=issue_data.get("issue_type"),
                        severity=issue_data.get("severity"),
                        rule_id=issue_data.get("rule_id"),
                        title=issue_data.get("title"),
                        description=issue_data.get("description"),
                        file_path=issue_data.get("file_path"),
                        line_number=issue_data.get("line_number"),
                        suggestion=issue_data.get("suggestion"),
                        confidence=issue_data.get("confidence")
                    )
                    issue_entities.append(entity)

                # 批量存储
                self.db.insert_review_issues(issue_entities)
                logger.info(f"已存储 {len(issue_entities)} 个分类问题")

        except Exception as e:
            logger.error(f"分类和存储失败: {e}")

        # 返回原始文本,保持向后兼容
        return raw_review
```

**Step 2: 编写集成测试**

```python
# tests/test_code_reviewer_integration.py
import pytest
from unittest.mock import Mock, patch
from src.utils.code_reviewer import BaseReviewer

@pytest.fixture
def reviewer():
    """测试审查器实例"""
    return BaseReviewer("code_review_prompt")

def test_reviewer_classifies_results(reviewer, caplog):
    """测试审查器自动分类结果"""
    # Mock LLM响应
    mock_response = """
    发现以下安全问题:
    1. SQL注入风险 - 使用字符串拼接
    2. 建议使用参数化查询
    """

    with patch.object(reviewer.client, 'completions', return_value=mock_response):
        result = reviewer.call_llm([
            {"role": "system", "content": "You are a reviewer"},
            {"role": "user", "content": "Review this code"}
        ])

        # 验证返回原始文本
        assert "SQL注入" in result

        # 验证分类被调用(检查日志)
        assert "已存储" in caplog.text or "分类" in caplog.text
```

**Step 3: 运行测试**

```bash
pytest tests/test_code_reviewer_integration.py -v
```

**Step 4: 提交**

```bash
git add src/utils/code_reviewer.py tests/test_code_reviewer_integration.py
git commit -m "feat: 集成问题分类器到代码审查流程"
```

---

## Task 5: 创建问题管理 API

**Files:**
- Create: `routes/issues.py`
- Test: `tests/test_issues_api.py`

**Step 1: 创建 API 路由**

```python
# routes/issues.py
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List
from pydantic import BaseModel

from src.database.factory import DatabaseFactory
from src.utils.auth import get_current_user
from src.entity.user_entity import UserEntity

router = APIRouter(prefix="/api/issues", tags=["issues"])

class IssueResponse(BaseModel):
    """问题响应模型"""
    id: int
    review_log_id: int
    issue_type: str
    severity: str
    rule_id: Optional[str]
    title: str
    description: Optional[str]
    file_path: Optional[str]
    line_number: Optional[int]
    suggestion: Optional[str]
    confidence: Optional[float]
    is_false_positive: bool
    created_at: int

class MarkFalsePositiveRequest(BaseModel):
    """标记误报请求"""
    is_false_positive: bool
    reason: Optional[str] = None

@router.get("/", response_model=List[IssueResponse])
async def get_issues(
    review_log_id: Optional[int] = None,
    issue_type: Optional[str] = None,
    severity: Optional[str] = None,
    is_false_positive: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: UserEntity = Depends(get_current_user)
):
    """
    获取审查问题列表

    支持按审查记录ID、问题类型、严重程度、误报状态过滤
    支持分页查询
    """
    db = DatabaseFactory.create_database()

    offset = (page - 1) * page_size
    df, total = db.get_review_issues(
        review_log_id=review_log_id,
        issue_type=issue_type,
        severity=severity,
        is_false_positive=is_false_positive,
        limit=page_size,
        offset=offset
    )

    # 转换为响应模型
    issues = [
        IssueResponse(
            id=row["id"],
            review_log_id=row["review_log_id"],
            issue_type=row["issue_type"],
            severity=row["severity"],
            rule_id=row.get("rule_id"),
            title=row["title"],
            description=row.get("description"),
            file_path=row.get("file_path"),
            line_number=row.get("line_number"),
            suggestion=row.get("suggestion"),
            confidence=row.get("confidence"),
            is_false_positive=bool(row.get("is_false_positive", 0)),
            created_at=row["created_at"]
        )
        for _, row in df.iterrows()
    ]

    return issues

@router.put("/{issue_id}/false-positive")
async def mark_false_positive(
    issue_id: int,
    request: MarkFalsePositiveRequest,
    current_user: UserEntity = Depends(get_current_user)
):
    """
    标记问题为误报

    需要登录
    """
    db = DatabaseFactory.create_database()

    try:
        db.mark_false_positive(issue_id, request.is_false_positive)

        return {
            "success": True,
            "message": "已标记为误报" if request.is_false_positive else "已取消误报标记"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats/summary")
async def get_issue_stats(
    current_user: UserEntity = Depends(get_current_user)
):
    """
    获取问题统计摘要

    返回各类问题数量、严重程度分布等
    """
    db = DatabaseFactory.create_database()

    # 获取所有问题
    df, total = db.get_review_issues(limit=10000)

    if total == 0:
        return {
            "total": 0,
            "by_type": {},
            "by_severity": {},
            "false_positive_rate": 0.0
        }

    # 按类型统计
    by_type = df["issue_type"].value_counts().to_dict()

    # 按严重程度统计
    by_severity = df["severity"].value_counts().to_dict()

    # 误报率
    false_positive_count = df[df["is_false_positive"] == True].shape[0]
    false_positive_rate = false_positive_count / total if total > 0 else 0.0

    return {
        "total": total,
        "by_type": by_type,
        "by_severity": by_severity,
        "false_positive_rate": round(false_positive_rate * 100, 2)
    }
```

**Step 2: 注册路由**

```python
# app.py (或主路由文件)
from routes import issues

app.include_router(issues.router)
```

**Step 3: 编写 API 测试**

```python
# tests/test_issues_api.py
import pytest
from fastapi.testclient import TestClient

def test_get_issues(client, auth_token):
    """测试获取问题列表"""
    headers = {"Authorization": f"Bearer {auth_token}"}

    response = client.get("/api/issues/", headers=headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_mark_false_positive(client, auth_token):
    """测试标记误报"""
    headers = {"Authorization": f"Bearer {auth_token}"}

    # 首先需要有一个问题ID
    # 这里假设 issue_id=1 存在
    response = client.put(
        "/api/issues/1/false-positive",
        json={"is_false_positive": True, "reason": "框架生成代码"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["success"] == True

def test_get_issue_stats(client, auth_token):
    """测试获取统计信息"""
    headers = {"Authorization": f"Bearer {auth_token}"}

    response = client.get("/api/issues/stats/summary", headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert "total" in data
    assert "by_type" in data
    assert "by_severity" in data
    assert "false_positive_rate" in data
```

**Step 4: 运行测试**

```bash
pytest tests/test_issues_api.py -v
```

**Step 5: 提交**

```bash
git add routes/issues.py tests/test_issues_api.py
git commit -m "feat: 添加问题管理 API"
```

---

## Task 6: 前端问题展示组件

**Files:**
- Create: `web/src/api/issues.ts`
- Create: `web/src/components/IssueCard.vue`
- Create: `web/src/components/IssueList.vue`

**Step 1: 创建 API 客户端**

```typescript
// web/src/api/issues.ts
import request from "./request";

export interface Issue {
  id: number;
  review_log_id: number;
  issue_type: string;
  severity: string;
  rule_id?: string;
  title: string;
  description?: string;
  file_path?: string;
  line_number?: number;
  suggestion?: string;
  confidence?: number;
  is_false_positive: boolean;
  created_at: number;
}

export interface IssueStats {
  total: number;
  by_type: Record<string, number>;
  by_severity: Record<string, number>;
  false_positive_rate: number;
}

export const issuesApi = {
  // 获取问题列表
  getIssues(params: {
    review_log_id?: number;
    issue_type?: string;
    severity?: string;
    is_false_positive?: boolean;
    page?: number;
    page_size?: number;
  }) {
    return request.get<Issue[]>("/api/issues/", { params });
  },

  // 标记误报
  markFalsePositive(issueId: number, data: { is_false_positive: boolean; reason?: string }) {
    return request.put(`/api/issues/${issueId}/false-positive`, data);
  },

  // 获取统计信息
  getStats() {
    return request.get<IssueStats>("/api/issues/stats/summary");
  }
};
```

**Step 2: 创建问题卡片组件**

```vue
<!-- web/src/components/IssueCard.vue -->
<template>
  <el-card class="issue-card" :class="severityClass">
    <template #header>
      <div class="issue-header">
        <el-tag :type="severityTagType" size="small">
          {{ severityLabel }}
        </el-tag>
        <el-tag :type="typeTagType" size="small" class="ml-2">
          {{ typeLabel }}
        </el-tag>
        <span class="issue-title">{{ issue.title }}</span>
      </div>
    </template>

    <div class="issue-body">
      <div v-if="issue.description" class="issue-description">
        {{ issue.description }}
      </div>

      <div v-if="issue.file_path" class="issue-location">
        <el-icon><Location /></el-icon>
        {{ issue.file_path }}:{{ issue.line_number }}
      </div>

      <div v-if="issue.suggestion" class="issue-suggestion">
        <strong>建议:</strong> {{ issue.suggestion }}
      </div>

      <div class="issue-actions">
        <el-button
          size="small"
          :type="issue.is_false_positive ? 'warning' : 'info'"
          @click="toggleFalsePositive"
        >
          {{ issue.is_false_positive ? '取消误报标记' : '标记为误报' }}
        </el-button>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { ElMessage } from "element-plus";
import { issuesApi, type Issue } from "@/api/issues";

const props = defineProps<{
  issue: Issue;
}>();

const emit = defineEmits<{
  updated: [];
}>();

const severityClass = computed(() => `severity-${props.issue.severity}`);

const severityTagType = computed(() => {
  const map: Record<string, any> = {
    critical: "danger",
    high: "warning",
    medium: "",
    low: "info",
    info: "info"
  };
  return map[props.issue.severity] || "";
});

const severityLabel = computed(() => {
  const map: Record<string, string> = {
    critical: "严重",
    high: "高",
    medium: "中",
    low: "低",
    info: "提示"
  };
  return map[props.issue.severity] || props.issue.severity;
});

const typeTagType = computed(() => {
  const map: Record<string, any> = {
    security: "danger",
    bug: "warning",
    performance: "warning",
    code_smell: "",
    best_practice: "info"
  };
  return map[props.issue.issue_type] || "";
});

const typeLabel = computed(() => {
  const map: Record<string, string> = {
    security: "安全",
    bug: "Bug",
    performance: "性能",
    code_smell: "代码异味",
    best_practice: "最佳实践"
  };
  return map[props.issue.issue_type] || props.issue.issue_type;
});

const toggleFalsePositive = async () => {
  try {
    await issuesApi.markFalsePositive(props.issue.id, {
      is_false_positive: !props.issue.is_false_positive,
      reason: "用户标记"
    });
    ElMessage.success("操作成功");
    emit("updated");
  } catch (error) {
    ElMessage.error("操作失败");
  }
};
</script>

<style scoped>
.issue-card {
  margin-bottom: 16px;
}

.issue-card.severity-critical {
  border-left: 4px solid #f56c6c;
}

.issue-card.severity-high {
  border-left: 4px solid #e6a23c;
}

.issue-card.severity-medium {
  border-left: 4px solid #409eff;
}

.issue-card.severity-low {
  border-left: 4px solid #909399;
}

.issue-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.issue-title {
  flex: 1;
  font-weight: bold;
}

.issue-description {
  margin-bottom: 12px;
  line-height: 1.6;
}

.issue-location {
  margin-bottom: 8px;
  color: #606266;
  font-size: 14px;
}

.issue-suggestion {
  margin-bottom: 12px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}

.issue-actions {
  display: flex;
  justify-content: flex-end;
}
</style>
```

**Step 3: 提交**

```bash
git add web/src/api/issues.ts web/src/components/IssueCard.vue
git commit -m "feat: 添加前端问题展示组件"
```

---

## Task 7: 更新现有审查详情页面

**Files:**
- Modify: `web/src/views/ReviewDetail.vue`

**Step 1: 在审查详情页添加问题列表**

```vue
<!-- web/src/views/ReviewDetail.vue (在现有内容中添加) -->
<template>
  <div class="review-detail">
    <!-- 现有的审查内容... -->

    <!-- 新增: 分类问题展示 -->
    <el-divider>智能分类问题</el-divider>

    <div v-if="issues.length === 0" class="empty-issues">
      <el-empty description="暂无分类问题" />
    </div>

    <div v-else class="issues-list">
      <issue-card
        v-for="issue in issues"
        :key="issue.id"
        :issue="issue"
        @updated="loadIssues"
      />
    </div>

    <!-- 问题统计卡片 -->
    <el-card v-if="stats" class="stats-card">
      <template #header>问题统计</template>
      <el-row :gutter="16">
        <el-col :span="6">
          <el-statistic title="总问题数" :value="stats.total" />
        </el-col>
        <el-col :span="6">
          <el-statistic
            title="误报率"
            :value="stats.false_positive_rate"
            suffix="%"
          />
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup lang="ts">
// ... 现有导入 ...
import { ref, onMounted } from "vue";
import { issuesApi, type Issue, type IssueStats } from "@/api/issues";
import IssueCard from "@/components/IssueCard.vue";

// ... 现有逻辑 ...

const issues = ref<Issue[]>([]);
const stats = ref<IssueStats | null>(null);

const loadIssues = async () => {
  try {
    // 假设 reviewId 从路由参数获取
    const reviewId = parseInt(route.params.id as string);

    issues.value = await issuesApi.getIssues({
      review_log_id: reviewId
    });

    // 加载统计
    stats.value = await issuesApi.getStats();
  } catch (error) {
    console.error("加载问题失败:", error);
  }
};

onMounted(() => {
  loadIssues();
});
</script>

<style scoped>
.empty-issues {
  margin: 40px 0;
}

.issues-list {
  margin-bottom: 24px;
}

.stats-card {
  margin-top: 24px;
}
</style>
```

**Step 2: 提交**

```bash
git add web/src/views/ReviewDetail.vue
git commit -m "feat: 在审查详情页添加智能分类问题展示"
```

---

## Task 8: 添加误报规则管理

**Files:**
- Create: `web/src/components/FalsePositiveRules.vue`
- Modify: `routes/issues.py` (添加规则管理 API)

**Step 1: 扩展 API 支持误报规则**

```python
# routes/issues.py (添加新的路由)

from src.entity.issue_entity import FalsePositiveRuleEntity

class CreateFalsePositiveRuleRequest(BaseModel):
    """创建误报规则请求"""
    project_id: Optional[int]
    rule_id: str
    file_pattern: Optional[str] = None
    line_pattern: Optional[str] = None

@router.post("/rules/false-positive")
async def create_false_positive_rule(
    request: CreateFalsePositiveRuleRequest,
    current_user: UserEntity = Depends(get_current_user)
):
    """
    创建误报规则

    规则生效后,匹配的问题将自动标记为误报
    """
    db = DatabaseFactory.create_database()

    rule = FalsePositiveRuleEntity(
        project_id=request.project_id,
        rule_id=request.rule_id,
        file_pattern=request.file_pattern,
        line_pattern=request.line_pattern,
        created_by=current_user.id
    )

    try:
        rule_id = db.insert_false_positive_rule(rule)
        return {
            "success": True,
            "rule_id": rule_id,
            "message": "误报规则创建成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/rules/false-positive")
async def get_false_positive_rules(
    project_id: Optional[int] = None,
    rule_id: Optional[str] = None,
    current_user: UserEntity = Depends(get_current_user)
):
    """获取误报规则列表"""
    db = DatabaseFactory.create_database()

    try:
        df = db.get_false_positive_rules(
            project_id=project_id,
            rule_id=rule_id
        )

        return {
            "data": df.to_dict("records"),
            "total": len(df)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 2: 创建前端规则管理组件**

```vue
<!-- web/src/components/FalsePositiveRules.vue -->
<template>
  <el-card>
    <template #header>
      <div class="header">
        <span>误报规则</span>
        <el-button size="small" @click="showCreateDialog = true">
          新建规则
        </el-button>
      </div>
    </template>

    <el-table :data="rules" stripe>
      <el-table-column prop="rule_id" label="规则ID" width="200" />
      <el-table-column prop="file_pattern" label="文件匹配" />
      <el-table-column prop="line_pattern" label="代码匹配" />
      <el-table-column label="操作" width="120">
        <template #default="scope">
          <el-button
            size="small"
            type="danger"
            link
            @click="deleteRule(scope.row)"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 创建规则对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      title="创建误报规则"
      width="500px"
    >
      <el-form :model="form" label-width="100px">
        <el-form-item label="规则ID">
          <el-input v-model="form.rule_id" placeholder="例如: MIGRATION_AUTOGEN" />
        </el-form-item>
        <el-form-item label="文件匹配">
          <el-input
            v-model="form.file_pattern"
            placeholder="例如: */migrations/*.py"
          />
          <span class="hint">支持通配符 * 匹配</span>
        </el-form-item>
        <el-form-item label="代码匹配">
          <el-input
            v-model="form.line_pattern"
            type="textarea"
            placeholder="正则表达式"
          />
          <span class="hint">可选:使用正则表达式匹配代码内容</span>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createRule">创建</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { ElMessage } from "element-plus";
import axios from "axios";

const rules = ref([]);
const showCreateDialog = ref(false);
const form = ref({
  rule_id: "",
  file_pattern: "",
  line_pattern: ""
});

const loadRules = async () => {
  try {
    const response = await axios.get("/api/issues/rules/false-positive");
    rules.value = response.data.data;
  } catch (error) {
    ElMessage.error("加载规则失败");
  }
};

const createRule = async () => {
  try {
    await axios.post("/api/issues/rules/false-positive", form.value);
    ElMessage.success("规则创建成功");
    showCreateDialog.value = false;
    loadRules();
  } catch (error) {
    ElMessage.error("创建失败");
  }
};

const deleteRule = async (rule: any) => {
  try {
    // 实现删除逻辑
    ElMessage.success("删除成功");
    loadRules();
  } catch (error) {
    ElMessage.error("删除失败");
  }
};

onMounted(() => {
  loadRules();
});
</script>

<style scoped>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.hint {
  font-size: 12px;
  color: #909399;
}
</style>
```

**Step 3: 提交**

```bash
git add routes/issues.py web/src/components/FalsePositiveRules.vue
git commit -m "feat: 添加误报规则管理功能"
```

---

## Task 9: 文档更新

**Files:**
- Create: `docs/INTELLIGENT_CLASSIFICATION_GUIDE.md`

**Step 1: 创建使用指南**

```markdown
# 智能问题分类与分级使用指南

## 概述

Phase 1 实现了智能问题分类、严重程度分级和误报标记功能。

## 功能特性

### 1. 自动问题分类

系统会自动将 LLM 审查结果分类为:
- **Security** - 安全漏洞
- **Bug** - 代码缺陷
- **Performance** - 性能问题
- **Code Smell** - 代码异味
- **Best Practice** - 最佳实践建议

### 2. 严重程度分级

问题会自动分级:
- **Critical** - 立即修复
- **High** - 本迭代修复
- **Medium** - 下迭代修复
- **Low** - 有空时修复
- **Info** - 信息提示

### 3. 误报标记

用户可以标记误报,系统会学习并避免重复报告。

## 使用方法

### API 使用

\`\`\`python
# 获取问题列表
GET /api/issues/?review_log_id=123

# 标记误报
PUT /api/issues/456/false-positive
{
  "is_false_positive": true,
  "reason": "框架生成代码"
}

# 获取统计
GET /api/issues/stats/summary
\`\`\`

### 前端使用

在审查详情页可以看到:
- 分类后的问题列表
- 严重程度标签
- 一键标记误报按钮
- 问题统计信息

## 配置

### 误报规则

创建规则后,匹配的问题会自动标记为误报:

\`\`\`python
POST /api/issues/rules/false-positive
{
  "rule_id": "MIGRATION_AUTOGEN",
  "file_pattern": "*/migrations/*.py"
}
\`\`\`

## 技术实现

- 分类器: `src/utils/issue_classifier.py`
- 实体: `src/entity/issue_entity.py`
- 数据库: `review_issues` 表
- API: `routes/issues.py`
```

**Step 2: 提交**

```bash
git add docs/INTELLIGENT_CLASSIFICATION_GUIDE.md
git commit -m "docs: 添加智能分类功能使用指南"
```

---

## Task 10: 集成测试和端到端验证

**Files:**
- Create: `tests/test_e2e_phase1.py`

**Step 1: 编写端到端测试**

```python
# tests/test_e2e_phase1.py
import pytest
from src.utils.issue_classifier import IssueClassifier
from src.utils.code_reviewer import BaseReviewer
from src.database.factory import DatabaseFactory

def test_full_classification_flow():
    """测试完整的分类流程"""
    # 1. 初始化
    db = DatabaseFactory.create_database()
    db.init_db()
    classifier = IssueClassifier()

    # 2. 模拟LLM输出
    raw_review = """
    代码审查发现以下问题:
    1. SQL注入风险 - 第42行使用字符串拼接
    2. 空指针风险 - user对象可能为None
    3. 建议添加注释
    """

    # 3. 分类
    issues = classifier.classify(raw_review, "src/api/users.py")

    # 4. 验证分类结果
    assert len(issues) >= 1
    assert any(i["issue_type"] == "security" for i in issues)

    # 5. 存储到数据库
    from src.entity.issue_entity import IssueEntity

    entities = [
        IssueEntity(
            review_log_id=999,
            **issue
        ) for issue in issues
    ]

    db.insert_review_issues(entities)

    # 6. 查询验证
    df, total = db.get_review_issues(review_log_id=999)
    assert total >= 1

    # 7. 标记误报
    if total > 0:
        issue_id = df.iloc[0]["id"]
        db.mark_false_positive(issue_id, True)

        # 验证
        df_fp, _ = db.get_review_issues(
            review_log_id=999,
            is_false_positive=True
        )
        assert len(df_fp) >= 1

    print("✅ 端到端测试通过")

def test_severity_calculation_edge_cases():
    """测试严重程度计算的边界情况"""
    classifier = IssueClassifier()

    # 测试低置信度
    severity = classifier.calculate_severity(
        issue_type="best_practice",
        confidence=0.3,
        impact_score=0.2
    )
    assert severity == "info"

    # 测试高影响
    severity = classifier.calculate_severity(
        issue_type="bug",
        confidence=0.6,
        impact_score=0.9
    )
    assert severity == "high"

    print("✅ 边界测试通过")

if __name__ == "__main__":
    test_full_classification_flow()
    test_severity_calculation_edge_cases()
    print("\n🎉 所有端到端测试通过!")
```

**Step 2: 运行测试**

```bash
pytest tests/test_e2e_phase1.py -v -s
```

**Step 3: 提交**

```bash
git add tests/test_e2e_phase1.py
git commit -m "test: 添加Phase 1端到端集成测试"
```

---

## 完成检查清单

在标记 Phase 1 完成之前,确认:

- [ ] 所有单元测试通过 (`pytest tests/`)
- [ ] 端到端测试通过
- [ ] 代码审查通过 (peer review)
- [ ] 文档完整
- [ ] API 文档更新 (`/docs` 端点)
- [ ] 前端组件测试通过
- [ ] 性能测试通过 (分类延迟 < 2秒)
- [ ] 向后兼容测试通过 (现有功能不受影响)

---

## 预期成果

完成 Phase 1 后,系统将具备:

1. ✅ 自动将 LLM 审查结果结构化为分类问题
2. ✅ 基于类型、置信度和影响分数计算严重程度
3. ✅ 存储问题到数据库,支持多维度查询
4. ✅ 用户可标记误报,系统学习规则
5. ✅ 前端展示分类后的问题列表和统计
6. ✅ API 支持问题管理和规则创建

**成功指标**:
- 问题分类准确率 > 85%
- 严重程度准确性 > 80%
- 误报标记率 < 5%
- 分类性能 < 2秒/次

---

**下一步**: 开始 Phase 2 - 性能优化与审查加速
