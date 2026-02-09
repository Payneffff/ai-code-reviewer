# 后端时间处理规范

## 核心原则

**统一使用 UTC Unix 时间戳存储，格式化显示使用系统本地时区。**

## 时区策略

- **数据库存储**：UTC Unix 时间戳（秒）
- **后端格式化**：服务器系统时区（自动检测）
- **前端格式化**：浏览器本地时区（自动检测）
- **后端时间获取**：UTC 时间（`datetime.now(timezone.utc)`）
- **时间戳获取**：UTC 时间戳（`int(time.time())`）

### 为什么使用系统时区？

1. **简单直观**：无需配置，自动使用系统时区
2. **一致性**：后端统一使用 `src/utils/time_formatter.py` 进行格式化
3. **灵活性**：不同地区的服务器自动使用当地时区
4. **存储标准化**：底层仍使用 UTC 时间戳存储，便于全球部署

### 配置系统时区

如果需要统一使用特定时区（如北京时间），在服务器上设置系统时区：

```bash
# Linux
sudo timedatectl set-timezone Asia/Shanghai

# 或修改 /etc/timezone
echo "Asia/Shanghai" | sudo tee /etc/timezone
```

## 数据库存储规范

### 时间戳格式
- **类型**: `INTEGER`
- **单位**: 秒（seconds）
- **时区**: UTC（Coordinated Universal Time）
- **示例**: `1672531200` (2023-01-01 00:00:00 UTC)

### 表字段定义
```sql
CREATE TABLE example (
    id INTEGER PRIMARY KEY,
    created_at INTEGER NOT NULL,  -- 创建时间（UTC 时间戳，秒）
    updated_at INTEGER NOT NULL,  -- 更新时间（UTC 时间戳，秒）
    processed_at INTEGER           -- 处理时间（UTC 时间戳，秒）
);
```

### Python 实体定义
```python
from dataclasses import dataclass, field
import time

@dataclass
class ExampleEntity:
    name: str
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))
```

## 后端时间格式化工具

**统一使用 `src/utils/time_formatter.py` 中的方法进行时间格式化。**

### 可用方法

```python
from src.utils.time_formatter import format_timestamp, get_current_timestamp, format_date_range

# 格式化时间戳
format_timestamp(1672531200, 'datetime')  # 输出: '2023-01-01 08:00:00' (系统时区)
format_timestamp(1672531200, 'date')     # 输出: '2023-01-01'
format_timestamp(1672531200, 'time')     # 输出: '08:00:00'
format_timestamp(1672531200, 'compact')  # 输出: '2023/01/01 08:00'
format_timestamp(1672531200, 'filename') # 输出: '20230101'

# 获取当前时间戳
get_current_timestamp()  # 输出: 1672531200

# 格式化日期范围
format_date_range(1672531200, 1675209600)  # 输出: '2023-01-01 至 2023-01-31'
```

### 格式化类型

- `'datetime'`: 完整日期时间 (YYYY-MM-DD HH:MM:SS)
- `'date'`: 仅日期 (YYYY-MM-DD)
- `'time'`: 仅时间 (HH:MM:SS)
- `'compact'`: 紧凑日期时间 (YYYY/MM/DD HH:MM)
- `'filename'`: 文件名友好格式 (YYYYMMDD)
- `'iso'`: ISO 8601 格式 (YYYY-MM-DDTHH:MM:SSZ)

## 后端 API 规范

### ❌ 错误做法：后端格式化时间
```python
# 错误：不要在后端格式化时间
from datetime import datetime, timezone

def get_review_logs():
    df = db.get_review_logs()
    # ❌ 错误：后端不应该格式化时间
    df['created_at'] = df['created_at'].apply(
        lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    )
    return df.to_dict(orient='records')
```

### ✅ 正确做法：直接返回时间戳
```python
# 正确：直接返回时间戳数字
def get_review_logs():
    df = db.get_review_logs()
    # ✅ 正确：直接返回时间戳，不格式化
    return df.to_dict(orient='records')
```

### API 响应格式
```json
{
  "id": 1,
  "name": "Example",
  "created_at": 1672531200,
  "updated_at": 1672617600,
  "processed_at": 1672704000
}
```

## 时间获取规范

### ✅ 统一使用 `time.time()`
```python
import time

# 获取当前 UTC 时间戳（秒）
current_timestamp = int(time.time())

# 示例：更新记录
def update_record(record_id: int):
    updated_at = int(time.time())
    db.execute(
        "UPDATE records SET updated_at = ? WHERE id = ?",
        (updated_at, record_id)
    )
```

### ❌ 避免使用的方法
```python
# ❌ 不要使用 datetime.now()（可能受系统时区影响）
from datetime import datetime
timestamp = int(datetime.now().timestamp())

# ❌ 不要使用 datetime.utcnow()（已废弃）
timestamp = int(datetime.utcnow().timestamp())

# ❌ 不要使用 calendar.timegm()（过于复杂）
import calendar
import datetime
timestamp = calendar.timegm(datetime.datetime.utctimetuple())
```

## 时间比较规范

### ✅ 直接比较时间戳
```python
# 查询最近 7 天的记录
from datetime import timedelta
import time

seven_days_ago = int(time.time()) - (7 * 24 * 3600)

df = db.get_review_logs(updated_at_gte=seven_days_ago)
```

### ✅ 使用时间戳范围
```python
# 查询指定时间范围的记录
import time

start_timestamp = int(time.time()) - 30 * 24 * 3600  # 30天前
end_timestamp = int(time.time())                    # 现在

df = db.get_review_logs(
    start_time_gte=start_timestamp,
    start_time_lte=end_timestamp
)
```

## 前端时间格式化

前端负责所有 API 响应中时间的格式化显示，使用 `@/utils/format` 中的工具函数（浏览器本地时区）：

```javascript
import { formatTimestamp, formatRelativeTime } from '@/utils/format'

// 绝对时间（浏览器本地时区）
formatTimestamp(1672531200)
// 输出: "2023/01/01 00:00" （浏览器本地时区）

// 相对时间
formatRelativeTime(1672531200)
// 输出: "X年前" / "X个月前" / "X天前"
```

## 迁移检查清单

当添加新的时间相关功能时，请确保：

- [ ] 数据库字段使用 `INTEGER` 类型存储时间戳（秒）
- [ ] 使用 `int(time.time())` 获取当前时间戳
- [ ] 实体使用 `field(default_factory=lambda: int(time.time()))` 作为默认值
- [ ] API 直接返回时间戳数字，不格式化
- [ ] 不使用 `datetime.fromtimestamp().strftime()` 在 API 中格式化
- [ ] 不使用 `datetime.now()` 或 `datetime.utcnow()`
- [ ] 前端使用 `formatTimestamp` 或 `formatRelativeTime` 格式化显示

## 特殊情况（可以保留时间格式化）

以下情况可以保留时间格式化：

### 1. 文件命名

```python
# 文件名需要人类可读的日期格式
date_str = datetime.fromtimestamp(report.start_time).strftime('%Y%m%d')
filename = f"report_{date_str}.md"
```

### 2. 日志输出

```python
# 日志可以使用人类可读时间
logger.info(f"Processing started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
```

### 3. 调试端点

```python
# 测试端点可以返回 ISO 格式时间戳
return {
    "status": "ok",
    "timestamp": datetime.now().isoformat()
}
```

**原则：只在不暴露给最终用户的场景中使用时间格式化。**

## 为什么要这样规范？

### 1. 时区无关性
- Unix 时间戳是 UTC 时间，全球统一
- 不需要考虑服务器时区设置
- 避免夏令时（DST）切换问题

### 2. 存储效率
- `INTEGER` 类型占用 4-8 字节
- 相比 `DATETIME` 字符串更节省空间
- 索引和查询性能更好

### 3. 前后端分离
- 后端专注于数据存储和业务逻辑
- 前端负责展示和用户体验
- API 响应更小、更简洁

### 4. 国际化支持
- 前端可以根据用户语言偏好显示不同格式
- 后端不需要关心多语言时间格式

## 常见问题

### Q: 为什么不用 ISO 8601 字符串（如 "2023-01-01T00:00:00Z"）？
A: ISO 字符串占用更多空间，查询效率低，且需要解析。时间戳是数字，存储和查询更高效。

### Q: 如何处理用户的本地时间？
A: 前端根据时区库（如 dayjs）自动处理。后端只存储 UTC 时间戳。

### Q: 如何显示时间范围（如 "2023-01-01 ~ 2023-01-31"）？
A: 前端根据两个时间戳格式化显示。后端只返回两个数字。

## 时区配置总结

### 简化方案

- ✅ **后端**：使用服务器系统时区（无需配置）
- ✅ **前端**：使用浏览器本地时区（无需配置）
- ✅ **存储**：UTC Unix 时间戳（秒）

### 后端时间格式化

所有后端时间格式化统一使用 `src/utils/time_formatter.py` 中的方法：
- 报告生成（Markdown 文件）
- 文件命名
- 日志输出
- 其他非 API 响应场景

### API 响应

后端 API 直接返回时间戳数字，不进行格式化：
```json
{
  "created_at": 1672531200,
  "updated_at": 1672617600
}
```

前端负责根据浏览器本地时区格式化显示。

## 已修改的文件

以下文件已更新为符合本规范：

### 后端文件 - API 响应（移除时间格式化）

- [x] `routes/review.py` - ✅ 移除 API 响应中的时间格式化逻辑
- [x] `routes/file_review.py` - ✅ 移除 API 响应中的时间格式化逻辑
- [x] `src/service/trend_service.py` - ✅ 移除 API 响应中的时间格式化逻辑

### 后端文件 - 统一使用 `int(time.time())`

- [x] `src/entity/issue_entity.py` - ✅ 已使用 `int(time.time())`
- [x] `src/entity/report_entity.py` - ✅ 使用 `int` 类型时间戳
- [x] `src/entity/project_entity.py` - ✅ 使用 `int` 类型时间戳
- [x] `src/entity/user_entity.py` - ✅ 使用 `int` 类型时间戳
- [x] `src/database/sqlite_impl.py` - ✅ 已使用 `int(time.time())`
- [x] `src/database/sqlite_user_impl.py` - ✅ 已使用 `int(time.time())`
- [x] `src/database/mysql_impl.py` - ✅ 统一使用 `int(time.time())`

### 后端文件 - 使用统一时间格式化工具

- [x] `src/utils/time_formatter.py` - ✅ 新建统一时间格式化工具
- [x] `src/utils/report_generator.py` - ✅ 使用 `format_timestamp` 和 `format_date_range`
- [x] `routes/reports.py` - ✅ 使用 `format_timestamp` 生成文件名
- [x] `routes/daily_report.py` - ✅ 使用 `get_current_timestamp` 和 `format_timestamp`
- [x] `src/service/chat_review_service.py` - ✅ 使用 `get_current_timestamp` 和 `format_timestamp`

**保留时间格式化的场景（符合规范）：**

以下场景保留了时间格式化，但已改为使用统一的 `time_formatter` 工具：

- `src/utils/report_generator.py` - Markdown 报告内容生成（已使用 `format_timestamp`）
- `src/service/chat_review_service.py` - 对话标题生成（已使用 `format_timestamp`）
- `routes/reports.py` - 文件命名（已使用 `format_timestamp`）
- `routes/daily_report.py` - 文件命名（已使用 `format_timestamp`）
- `src/service/project_service.py` - Git API 时间字符串转换（保持解析逻辑）
- `src/queue/worker.py` - Git Issue 评论内容（保持）
- `routes/webhook.py` - 测试端点响应（保持）

### 前端文件

- [x] `web/src/utils/format.js` - ✅ 使用 dayjs 统一格式化
- [x] `web/src/views/Users.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/FileReviewHistory.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/Dashboard.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/ChatReview.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/ReviewLogs.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/ProjectDetail.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/Reports.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/views/ReportDetail.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/components/projects/ProjectCard.vue` - ✅ 使用 `formatRelativeTime`
- [x] `web/src/components/data-table/DataTable.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/components/statistics/CodeStatistics.vue` - ✅ 使用 `formatTimestamp`
- [x] `web/src/components/statistics/QualityDashboard.vue` - ✅ 使用 `formatTimestamp`

## 参考资料

- [Unix Time](https://en.wikipedia.org/wiki/Unix_time)
- [ISO 8601](https://en.wikipedia.org/wiki/ISO_8601)
- [dayjs Documentation](https://day.js.org/)
