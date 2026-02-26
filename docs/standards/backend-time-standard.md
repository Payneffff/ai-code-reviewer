# 后端时间处理规范

## 核心原则

**统一使用 UTC Unix 时间戳存储，格式化显示使用系统本地时区。**

---

## 时区策略

| 层级 | 格式 | 说明 |
|------|------|------|
| 数据库存储 | Unix 时间戳（秒） | UTC，INTEGER 类型 |
| 后端格式化 | 系统时区 | 使用 `time_formatter.py` |
| 前端格式化 | 浏览器时区 | 使用 `formatTimestamp()` |

---

## 数据库存储

```sql
CREATE TABLE example (
    created_at INTEGER NOT NULL,  -- UTC 时间戳（秒）
    updated_at INTEGER NOT NULL
);
```

```python
import time
from pydantic import BaseModel, Field

# 获取当前时间戳
timestamp = int(time.time())

# Pydantic 模型默认值
class ExampleModel(BaseModel):
    created_at: int = Field(default_factory=lambda: int(time.time()))
```

---

## 后端格式化工具

```python
from src.utils.time_formatter import format_timestamp, get_current_timestamp

# 格式化时间戳
format_timestamp(1672531200, 'datetime')  # '2023-01-01 08:00:00'
format_timestamp(1672531200, 'date')     # '2023-01-01'
format_timestamp(1672531200, 'compact')  # '2023/01/01 08:00'

# 获取当前时间戳
get_current_timestamp()  # 1672531200
```

**格式类型**: `datetime`, `date`, `time`, `compact`, `filename`, `iso`

---

## API 规范

### ❌ 错误：后端格式化
```python
# 不要在 API 响应中格式化时间
df['created_at'] = df['created_at'].apply(
    lambda ts: datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
)
```

### ✅ 正确：返回时间戳
```python
# 直接返回时间戳数字
return df.to_dict(orient='records')
```

**API 响应格式**:
```json
{
  "created_at": 1672531200,
  "updated_at": 1672617600
}
```

---

## 前端格式化

```javascript
import { formatTimestamp, formatRelativeTime } from '@/utils/format'

// 绝对时间
formatTimestamp(1672531200)  // "2023/01/01 00:00"

// 相对时间
formatRelativeTime(1672531200)  // "X年前"
```

---

## 最佳实践

| 场景 | 做法 |
|------|------|
| 数据库存储 | `int(time.time())` |
| API 响应 | 返回时间戳数字 |
| 报告生成 | 使用 `format_timestamp()` |
| 文件命名 | 使用 `format_timestamp(ts, 'filename')` |
| 日志输出 | 使用 `datetime.now().strftime()` |

---

**最后更新**: 2026-02-26
