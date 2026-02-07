# AI 代码审查系统迭代计划

**创建日期**: 2026-02-07
**版本**: v1.0
**状态**: 设计阶段

---

## 概述

本文档规划 Easy-AI-CodeReview 的三个迭代阶段,旨在提升代码审查质量、系统性能和数据洞察能力。

### 核心目标

1. **智能审查质量** - 精准识别问题,智能分类分级
2. **性能优化** - 提升审查速度,优化用户体验
3. **数据洞察** - 提供深度质量分析和团队效能洞察

### 预计周期

9-12 周(约 2.5-3 个月)

---

## 第一阶段:智能问题分类与分级系统

**目标**: 实现 LLM 审查结果的智能分类、分级和降噪。

### 1.1 问题智能分类引擎

#### 架构设计

```
LLM 输出 → 问题分类器 → 结构化数据 → 数据库存储
```

#### 问题类型

- **Bug** - 逻辑错误、空指针、边界问题
- **Security** - SQL注入、XSS、敏感信息泄露
- **Performance** - 循环嵌套、N+1查询、内存泄漏
- **Code Smell** - 重复代码、过长函数、命名不规范
- **Best Practice** - 违反设计模式、缺少注释

#### 输出格式

```json
{
  "issues": [
    {
      "type": "security",
      "severity": "high",
      "rule_id": "SQL_INJECTION_001",
      "title": "潜在的 SQL 注入漏洞",
      "description": "使用字符串拼接构建 SQL 语句",
      "file_path": "src/api/users.py",
      "line": 42,
      "suggestion": "使用参数化查询替代字符串拼接"
    }
  ]
}
```

#### 实现位置

- 新建 `src/utils/issue_classifier.py`
- 集成到 `src/utils/code_reviewer.py`

### 1.2 严重程度分级

#### 分级标准

| 级别 | 定义 | 示例 | 修复优先级 |
|------|------|------|-----------|
| **Critical** | 安全漏洞、严重 Bug | SQL注入、空指针 | 立即 |
| **High** | 性能问题、逻辑错误 | N+1查询、死代码 | 本迭代 |
| **Medium** | 代码异味、规范问题 | 重复代码、命名不规范 | 下迭代 |
| **Low** | 最佳实践建议 | 缺少注释、可读性优化 | 有空时 |
| **Info** | 信息提示 | 文档说明、优化建议 | 可选 |

#### 计算逻辑

```python
def calculate_severity(issue_type, confidence, impact_score):
    """
    根据问题类型、置信度和影响分数计算严重程度
    """
    if issue_type == "security" and confidence > 0.8:
        return "critical"
    elif issue_type == "bug" and impact_score > 0.7:
        return "high"
    elif issue_type == "performance" and impact_score > 0.6:
        return "high"
    elif issue_type in ["code_smell", "best_practice"]:
        return "medium"
    else:
        return "low"
```

### 1.3 误报标记与学习

#### 功能

- 用户可标记审查建议为"误报"
- 误报记录存储到数据库
- 后续审查自动过滤误报规则

#### 前端交互

```
┌─────────────────────────────────────┐
│ 🔴 [Critical] SQL 注入风险          │
│ 第42行: cursor.execute(sql)         │
│                                     │
│ [标记为误报] [忽略此类问题]          │
└─────────────────────────────────────┘
```

### 数据库设计

#### review_issues 表

```sql
CREATE TABLE review_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    review_log_id INTEGER NOT NULL,
    issue_type VARCHAR(20) NOT NULL,  -- bug/security/performance/smell/practice
    severity VARCHAR(10) NOT NULL,     -- critical/high/medium/low/info
    rule_id VARCHAR(50),
    title VARCHAR(200),
    description TEXT,
    file_path VARCHAR(500),
    line_number INTEGER,
    suggestion TEXT,
    confidence DECIMAL(3,2),
    is_false_positive BOOLEAN DEFAULT 0,
    created_at INTEGER DEFAULT 0,
    FOREIGN KEY (review_log_id) REFERENCES mr_review_log(id),
    INDEX idx_review_log (review_log_id),
    INDEX idx_type_severity (issue_type, severity)
);
```

#### false_positive_rules 表

```sql
CREATE TABLE false_positive_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    rule_id VARCHAR(50),
    file_pattern VARCHAR(200),  -- 例如: */migrations/*.py
    line_pattern VARCHAR(500),  -- 正则匹配代码模式
    created_by INTEGER,
    created_at INTEGER DEFAULT 0,
    INDEX idx_project_rule (project_id, rule_id)
);
```

### 数据流

```mermaid
sequenceDiagram
    participant GitLab
    participant Webhook
    participant Classifier
    participant LLM
    participant Database

    GitLab->>Webhook: Push Event
    Webhook->>LLM: 发送代码 diff
    LLM->>Classifier: 原始审查结果
    Classifier->>Classifier: 分析并分类问题
    Classifier->>Classifier: 检查误报规则
    Classifier->>Database: 存储结构化问题
    Classifier->>GitLab: 发布分类后的评论
```

### 成功指标

| 指标 | 目标值 |
|------|--------|
| 问题分类准确率 | >85% |
| 严重程度准确性 | >80% |
| 误报标记率 | <5% |

---

## 第二阶段:性能优化与审查加速

**目标**: 提升审查速度,优化用户体验,解决性能瓶颈。

### 2.1 增量审查引擎

#### 问题

- 每次审查都重新分析整个文件
- 大型 MR 审查时间过长(几分钟甚至更长)
- LLM Token 消耗大,成本高

#### 解决方案

```
传统审查: 全量 diff → LLM 分析(慢) ❌
增量审查: 修改区域 → 智能切片 → 并行分析 → 结果合并(快) ✅
```

#### 实现逻辑

```python
class IncrementalReviewer:
    """增量审查引擎:只分析真正修改的部分"""

    def analyze_diff(self, diff_content):
        # 1. 解析 diff,提取修改的代码块
        chunks = self.parse_diff_chunks(diff_content)

        # 2. 智能切片(包含上下文)
        slices = self.create_context_slices(chunks, context_lines=10)

        # 3. 并行审查
        results = self.parallel_review(slices, max_workers=3)

        # 4. 去重和合并
        return self.merge_results(results)
```

#### 性能提升预期

| MR 规模 | 优化前 | 优化后 | 提升 |
|---------|--------|--------|------|
| 小型(<50行) | 30秒 | 15秒 | 50% |
| 中型(50-200行) | 2分钟 | 45秒 | 62% |
| 大型(>200行) | 5分钟+ | 2分钟 | 60% |

### 2.2 智能缓存机制

#### 三级缓存架构

```
L1: 内存缓存(已审查的代码块)
    ├── 文件内容哈希 → 审查结果
    └── TTL: 1小时

L2: 数据库缓存(历史审查记录)
    ├── 相似 diff 匹配
    └── 持久化存储

L3: LLM 响应缓存(相同 Prompt)
    ├── Prompt Hash → Response
    └── 跨项目共享
```

#### 实现位置

- 新建 `src/utils/review_cache.py`
- 可选:集成 Redis 作为分布式缓存

#### 数据库表

```sql
CREATE TABLE review_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cache_key VARCHAR(64) UNIQUE NOT NULL,
    file_path VARCHAR(500),
    diff_hash VARCHAR(64),
    review_result TEXT,  -- JSON 格式
    created_at INTEGER DEFAULT 0,
    expires_at INTEGER DEFAULT 0,
    INDEX idx_cache_key (cache_key),
    INDEX idx_expires (expires_at)
);
```

### 2.3 审查优先级队列

#### 优先级定义

```python
class Priority(Enum):
    CRITICAL = 1  # 安全相关、Hotfix 分支
    HIGH = 2      # 主分支、重要功能
    NORMAL = 3    # 普通开发分支
    LOW = 4       # 文档修改、格式调整
```

#### 计算逻辑

```python
def calculate_priority(self, task):
    """根据多个维度计算优先级"""
    score = 0

    # 分支权重
    if task.branch in ['main', 'master', 'release/*']:
        score -= 30  # 主分支优先
    elif task.branch.startswith('hotfix/'):
        score -= 50  # 紧急修复最优先

    # 文件数量权重
    if len(task.file_paths) <= 3:
        score -= 10  # 小任务优先

    return score
```

#### 实现位置

- 扩展 `src/service/review_queue.py`
- 添加 `PriorityReviewQueue` 类

### 2.4 自适应并发控制

#### 功能

根据队列状态动态调整并发数

```python
class AdaptiveConcurrency:
    """自适应并发控制器"""

    def adjust_workers(self, queue_size, avg_response_time):
        # 队列积压 + 响应快 → 增加并发
        if queue_size > 10 and avg_response_time < 30:
            return min(self.max_workers, self.current_workers + 1)

        # 队列空闲 + 响应慢 → 减少并发
        if queue_size < 3 and avg_response_time > 60:
            return max(self.min_workers, self.current_workers - 1)

        return self.current_workers
```

### 成功指标

| 指标 | 目标值 |
|------|--------|
| 审查速度提升 | >50% |
| 缓存命中率 | >40% |
| 用户等待时间 | <60秒 |

---

## 第三阶段:数据洞察与质量分析

**目标**: 提供深入的代码质量分析、团队贡献洞察和趋势预测。

### 3.1 多维度代码质量仪表盘

#### 数据维度

- 整体健康度(代码质量评分、安全漏洞趋势、技术债务占比)
- 问题分布(按类型和严重程度)
- 团队贡献(审查活跃度、提交趋势、问题修复率)

#### 数据库视图

```sql
CREATE VIEW v_quality_summary AS
SELECT
    project_id,
    DATE(updated_at, 'unixepoch') as review_date,
    COUNT(*) as total_reviews,
    AVG(score) as avg_score,
    SUM(CASE WHEN severity='critical' THEN 1 ELSE 0 END) as critical_count,
    SUM(CASE WHEN severity='high' THEN 1 ELSE 0 END) as high_count
FROM mr_review_log
GROUP BY project_id, review_date;
```

#### 前端组件

- 新建 `web/src/components/QualityDashboard.vue`
- 新建 `web/src/components/IssueRadarChart.vue`
- 新建 `web/src/components/SeverityTrendChart.vue`

### 3.2 团队效能分析

#### 分析维度

1. **开发速度** - 提交频率、代码变更量
2. **审查响应时间** - MR 创建到首次审查的时间
3. **问题修复率** - 问题生命周期管理

#### 数据库表

```sql
CREATE TABLE review_response_time (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    mr_id INTEGER,
    author VARCHAR(100),
    created_at INTEGER,
    first_review_at INTEGER,
    response_minutes INTEGER,
    reviewer VARCHAR(100),
    INDEX idx_project (project_id)
);

CREATE TABLE issue_lifecycle (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id INTEGER,
    status VARCHAR(20),  -- open/in_progress/fixed/closed
    opened_at INTEGER DEFAULT 0,
    first_responded_at INTEGER DEFAULT 0,
    fixed_at INTEGER DEFAULT 0,
    closed_at INTEGER DEFAULT 0,
    fix_duration_minutes INTEGER,
    assigned_to VARCHAR(100)
);
```

### 3.3 智能趋势预测

#### 预测模型

使用线性回归预测未来趋势

```python
class QualityTrendPredictor:
    """代码质量趋势预测器"""

    def predict_bug_trend(self, project_id, days=30):
        """预测未来 30 天的 Bug 趋势"""
        # 1. 获取历史数据
        history = self.get_historical_data(project_id, days=90)

        # 2. 训练模型
        X, y = self.prepare_features(history)
        model = LinearRegression().fit(X, y)

        # 3. 预测
        future = model.predict(future_X)

        return {
            'predicted': future.tolist(),
            'trend': 'increasing' if model.coef_[0] > 0 else 'decreasing',
            'confidence': self.calculate_confidence(y)
        }
```

### 3.4 质量预警系统

#### 预警规则

```python
ALERT_RULES = [
    {
        'name': '安全漏洞激增',
        'condition': lambda stats: stats['critical_count'] > 5,
        'severity': 'critical',
        'action': 'send_im_notification'
    },
    {
        'name': '代码质量持续下降',
        'condition': lambda stats: stats['score_trend'] < -0.1,
        'severity': 'warning',
        'action': 'create_ticket'
    }
]
```

#### 实现位置

- 新建 `src/service/quality_alert_service.py`
- 集成到 `routes/daily_report.py` 定时任务

### 3.5 个人代码质量报告

#### 功能

为每个开发者生成个人质量报告,包含:

- 提交和审查统计
- 问题类型分布
- 改进建议
- 团队对比

#### API 端点

```http
GET /api/users/me/quality-report?period=weekly
Response:
{
  "period": "last_7_days",
  "summary": {...},
  "top_issues": [...],
  "improvement_suggestions": [...],
  "comparison_with_team": {...}
}
```

#### 实现位置

- 新建 `src/service/personal_quality_service.py`
- 新建路由 `routes/quality_report.py`

### 成功指标

| 指标 | 目标值 |
|------|--------|
| 质量趋势预测准确率 | >70% |
| 预警及时性 | <24小时 |
| 用户使用频率增长 | +30% |

---

## 附赠功能:快速迭代项

### 1. 批量操作 API

```http
POST /api/review/issues/batch-mark-false-positive
{
  "issue_ids": [1, 2, 3],
  "reason": "框架生成代码"
}

POST /api/review/batch-assign
{
  "review_ids": [10, 11, 12],
  "assignee": "senior_dev"
}
```

### 2. 审查模板库

```yaml
# config/review_templates.yml
templates:
  - name: "Python 安全审查"
    focus: ["security", "sql_injection", "xss"]
    severity: "high"

  - name: "前端性能审查"
    focus: ["performance", "bundle_size"]
    severity: "medium"
```

### 3. CLI 工具

```bash
# 安装
pip install easy-aicheck

# 使用
easy-aicheck check --path=./src --rules=security,performance
```

---

## 技术选型

### 新增 Python 依赖

```txt
scikit-learn>=1.3.0      # 机器学习(趋势预测)
numpy>=1.24.0            # 数据处理
pandas>=2.0.0            # 数据分析
redis>=5.0.0             # 可选:分布式缓存
```

### 新增前端依赖

```json
{
  "echarts": "^5.4.3",
  "vue-echarts": "^6.6.0"
}
```

---

## 实施时间表

```
Phase 1: 智能分类与分级 (3-4 周)
├── Week 1-2: 问题分类器开发
├── Week 2-3: 严重程度分级引擎
└── Week 3-4: 误报标记与学习系统

Phase 2: 性能优化 (2-3 周)
├── Week 1: 增量审查引擎
├── Week 2: 智能缓存机制
└── Week 3: 优先级队列与并发优化

Phase 3: 数据洞察 (4-5 周)
├── Week 1-2: 质量仪表盘开发
├── Week 2-3: 团队效能分析
├── Week 3-4: 趋势预测与预警
└── Week 4-5: 个人质量报告

总计: 9-12 周
```

---

## 风险与挑战

### 技术风险

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| LLM 分类准确率不足 | 中 | 收集训练数据,持续优化提示词 |
| 缓存一致性 | 低 | 设置合理的 TTL,提供缓存清除机制 |
| 趋势预测不准确 | 中 | 结合多种算法,提供置信度指标 |

### 资源风险

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 开发周期超期 | 中 | 分阶段交付,优先核心功能 |
| 人员变动 | 低 | 完善文档,知识分享 |

---

## 后续优化方向

1. **深度学习模型** - 训练专用的代码审查模型
2. **跨项目学习** - 利用多项目数据提升准确率
3. **自然语言交互** - 支持自然语言查询审查结果
4. **移动端支持** - 开发移动应用,随时随地查看

---

**文档版本**: v1.0
**最后更新**: 2026-02-07
**维护者**: Easy-AI-CodeReview Team
