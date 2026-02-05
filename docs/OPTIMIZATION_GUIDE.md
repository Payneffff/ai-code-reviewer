# 优化功能指南

本文档说明 Easy-AI-CodeReview 的性能优化和新增功能。

## 📊 趋势分析功能

### 功能概述

趋势分析功能提供了代码质量变化的可视化展示，帮助团队了解代码库的健康状况变化。

### API 端点

#### 1. 获取审查趋势

```http
GET /api/review/trends
```

**查询参数**:
- `project_names`: 项目名称列表（可选，多个值用逗号分隔）
- `days`: 统计天数（默认 30，最大 365）
- `interval`: 时间间隔，`daily` 或 `weekly`（默认 daily）

**响应示例**:
```json
{
  "interval": "daily",
  "days": 30,
  "total_reviews": 150,
  "trend_data": [
    {
      "period": "2025-01-01",
      "avg_score": 75.5,
      "review_count": 5,
      "min_score": 60.0,
      "max_score": 90.0,
      "total_additions": 1200,
      "total_deletions": 800
    }
  ],
  "overall_avg_score": 78.5,
  "total_additions": 15000,
  "total_deletions": 10000
}
```

#### 2. 项目质量摘要

```http
GET /api/projects/<project_name>/quality-summary
```

**查询参数**:
- `days`: 统计天数（默认 30）

**响应示例**:
```json
{
  "project_name": "my-project",
  "total_reviews": 45,
  "avg_score": 82.3,
  "quality_trend": "improving",
  "top_contributors": [
    {
      "author": "张三",
      "avg_score": 85.5,
      "review_count": 15
    }
  ],
  "recent_activity": [...]
}
```

#### 3. 作者绩效统计

```http
GET /api/authors/<author>/performance
```

**查询参数**:
- `days`: 统计天数（默认 30）

**响应示例**:
```json
{
  "author": "张三",
  "total_reviews": 25,
  "avg_score": 85.2,
  "total_additions": 3500,
  "total_deletions": 1200,
  "projects": [
    {
      "project_name": "project-a",
      "avg_score": 88.0,
      "review_count": 15
    }
  ]
}
```

### 前端使用

访问 **统计分析** 页面查看趋势图表：
- **分数趋势图**: 展示代码质量分数的变化
  - 蓝色实线：平均分
  - 绿色虚线：最高分
  - 红色虚线：最低分

- **审查数量图**: 展示每天的审查次数

**功能控制**:
- 选择时间范围：7天、30天、90天
- 选择时间间隔：按天、按周

## 🚀 性能优化

### 分页查询

所有审查记录查询 API 都支持分页，减少大数据量下的内存占用。

**使用示例**:
```python
# 获取第 2 页，每页 20 条记录
df, total = service.get_mr_review_logs(
    limit=20,
    offset=20
)

print(f"总共 {total} 条记录，当前页 {len(df)} 条")
```

### 数据库索引

已优化的索引：
- `mr_review_log(updated_at)`
- `push_review_log(updated_at)`
- `file_review_log(project_id, created_at, user_id)`

这些索引显著提升了查询性能，特别是按时间范围和项目筛选的查询。

### 查询缓存

查询结果会被缓存，减少数据库访问：
- 审查记录缓存：5 分钟
- 趋势数据缓存：10 分钟
- 统计数据缓存：15 分钟

## 📈 数据库迁移

### 为现有记录添加 URL

如果数据库中有旧的 Push 审查记录没有 URL，可以运行迁移脚本：

```bash
python scripts/migrate_push_urls.py
```

该脚本会：
1. 查找所有没有 URL 的 Push 审查记录
2. 从 commit_messages 解析 commit hash
3. 查询项目信息
4. 生成 GitLab commit URL
5. 更新数据库记录

## 🔧 单元测试

### 运行测试

```bash
# 运行所有测试
pytest tests/

# 运行特定测试文件
pytest tests/test_trend_service.py

# 查看测试覆盖率
pytest --cov=src tests/
```

### 测试覆盖

当前测试覆盖：
- ✅ TrendService 趋势分析
- ✅ 分页查询功能
- ✅ 数据库索引验证
- 🔄 单元测试（待完善）
- 🔄 集成测试（待完善）

## 💡 最佳实践

### 1. 使用分页查询

避免一次性加载大量数据：

```python
# ❌ 不推荐
df = service.get_mr_review_logs(limit=10000)

# ✅ 推荐
page_size = 50
page = 0
while True:
    df, total = service.get_mr_review_logs(
        limit=page_size,
        offset=page * page_size
    )
    if df.empty:
        break
    # 处理数据
    page += 1
```

### 2. 合理设置时间范围

趋势分析时，不要设置过大的时间范围：

```python
# ❌ 不推荐：数据量大，响应慢
trends = service.get_review_trends(days=365)

# ✅ 推荐：按需选择
trends = service.get_review_trends(days=30)  # 日常使用
trends = service.get_review_trends(days=90)  # 月度回顾
```

### 3. 利用缓存

相同的查询请求会使用缓存结果：

```python
# 第一次查询：访问数据库
trends1 = service.get_review_trends(days=30)

# 10秒内再次查询：使用缓存
trends2 = service.get_review_trends(days=30)  # 快速返回
```

## 🐛 故障排查

### 问题：趋势图显示空白

**可能原因**：
1. 没有审查数据
2. 时间范围内没有数据
3. 数据库连接失败

**解决方法**：
1. 检查是否有审查记录
2. 调整时间范围
3. 查看浏览器控制台错误

### 问题：分页查询返回总数不准确

**可能原因**：
缓存未更新

**解决方法**：
```python
# 清除缓存并重新查询
service.cache.clear()
df, total = service.get_mr_review_logs()
```

## 📞 技术支持

如有问题，请：
1. 查看日志文件：`logs/app.log`
2. 检查数据库连接
3. 提交 Issue 到 GitHub

## 🔮 未来计划

- [ ] 实时数据推送（WebSocket）
- [ ] 更多的图表类型（热力图、饼图等）
- [ ] 自定义报表导出
- [ ] 团队对比分析
- [ ] 代码质量评分卡
