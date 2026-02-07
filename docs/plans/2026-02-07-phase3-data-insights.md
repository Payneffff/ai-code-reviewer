# Phase 3: 数据洞察与质量分析 - 实施指南

**目标**: 提供深入的代码质量分析、团队贡献洞察和趋势预测

---

## 核心功能

### 1. 多维度质量仪表盘

**数据维度**:
- 代码质量评分 (0-100)
- 安全漏洞趋势
- 技术债务占比
- 审查覆盖率
- 问题分布 (按类型和严重程度)
- 团队贡献统计

**实现位置**: `web/src/components/QualityDashboard.vue`

**后端API**: `routes/quality_dashboard.py`

### 2. 团队效能分析

**分析维度**:
- 开发速度 (提交频率、代码变更量)
- 审查响应时间 (MR创建到首次审查)
- 问题修复率 (问题生命周期)
- 活跃度排行

**数据库视图**:
```sql
CREATE VIEW v_team_metrics AS
SELECT
    author,
    COUNT(*) as commit_count,
    AVG(sum_added_lines) as avg_changes,
    COUNT(DISTINCT DATE(updated_at, 'unixepoch')) as active_days
FROM mr_review_log
WHERE updated_at > strftime('%s', 'now', '-30 days')
GROUP BY author;
```

### 3. 智能趋势预测

**预测模型**: 使用线性回归预测未来30天趋势

**实现位置**: `src/utils/quality_predictor.py`

**支持预测**:
- Bug数量趋势
- 质量评分趋势
- 提交量趋势

**预警规则**:
- 安全漏洞激增 (>5个)
- 质量持续下降 (>10%)
- 审查覆盖率过低 (<50%)

### 4. 个人质量报告

**报告内容**:
- 提交和审查统计
- 问题类型分布
- 改进建议
- 团队对比

**API端点**: `GET /api/users/me/quality-report?period=weekly`

---

## 实施步骤

### Step 1: 创建数据服务
```bash
touch src/service/quality_analytics_service.py
touch src/service/quality_predictor.py
touch src/service/team_metrics_service.py
```

### Step 2: 创建API路由
```bash
touch routes/quality_dashboard.py
touch routes/team_metrics.py
touch routes/quality_report.py
```

### Step 3: 实现前端组件
```bash
# Dashboard
touch web/src/components/QualityDashboard.vue
touch web/src/components/IssueRadarChart.vue
touch web/src/components/SeverityTrendChart.vue

# Team metrics
touch web/src/components/TeamMetricsTable.vue
touch web/src/components/ContributionChart.vue

# Personal report
touch web/src/views/QualityReport.vue
```

### Step 4: 添加依赖
```bash
# requirements.txt
scikit-learn>=1.3.0
numpy>=1.24.0
pandas>=2.0.0

# package.json
npm install echarts vue-echarts
```

---

## 数据库扩展

### 新增表

```sql
-- 审查响应时间表
CREATE TABLE review_response_time (
    id INTEGER PRIMARY KEY,
    project_id INTEGER,
    mr_id INTEGER,
    author VARCHAR(100),
    created_at INTEGER,
    first_review_at INTEGER,
    response_minutes INTEGER,
    reviewer VARCHAR(100)
);

-- 问题生命周期表
CREATE TABLE issue_lifecycle (
    id INTEGER PRIMARY KEY,
    issue_id INTEGER,
    status VARCHAR(20),
    opened_at INTEGER,
    first_responded_at INTEGER,
    fixed_at INTEGER,
    closed_at INTEGER,
    fix_duration_minutes INTEGER,
    assigned_to VARCHAR(100)
);
```

---

## API端点

```python
# 质量仪表盘
GET /api/quality/dashboard?project_id=1

# 团队效能
GET /api/team/metrics?period=30d

# 趋势预测
GET /api/quality/predict?project_id=1&days=30

# 个人报告
GET /api/users/me/quality-report?period=weekly

# 预警列表
GET /api/quality/alerts?status=active
```

---

## 配置

```bash
# .env
ENABLE_QUALITY_ANALYTICS=1
ENABLE_TREND_PREDICTION=1
QUALITY_ALERT_ENABLED=1
PREDICTION_MODEL=linear_regression
```

---

## 成功指标

| 指标 | 目标值 |
|------|--------|
| 趋势预测准确率 | >70% |
| 预警及时性 | <24小时 |
| 用户使用频率增长 | +30% |

---

**预计开发周期**: 4-5周
**技术栈**: Python + scikit-learn + Vue 3 + ECharts
