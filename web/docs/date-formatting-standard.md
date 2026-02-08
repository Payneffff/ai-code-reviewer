# 前端日期格式化规范

## 规范说明

所有日期格式化操作统一由前端处理，使用 `@/utils/format` 中的 `formatTimestamp` 和 `formatRelativeTime` 函数。

**技术栈：dayjs**

## 使用方法

### 导入

```javascript
import { formatTimestamp, formatRelativeTime } from '@/utils/format'
```

### 函数签名

```javascript
formatTimestamp(timestamp, format = 'datetime')
formatRelativeTime(timestamp)
```

### 参数

**formatTimestamp:**
- `timestamp`: 时间戳（秒）或 ISO 字符串
  - 类型：`number | string`
  - 示例：`1672531200`（秒）或 `"2023-01-01T00:00:00Z"`（ISO）

- `format`: 格式类型（可选）
  - 类型：`'date' | 'time' | 'datetime' | 'full'`
  - 默认值：`'datetime'`
  - 选项：
    - `'date'`: 日期部分 - `YYYY/MM/DD`
    - `'time'`: 时间部分 - `HH:mm`
    - `'datetime'`: 日期时间 - `YYYY/MM/DD HH:mm`
    - `'full'`: 完整时间 - `YYYY/MM/DD HH:mm:ss`

**formatRelativeTime:**
- `timestamp`: 时间戳（秒）或 ISO 字符串
  - 类型：`number | string`
- 返回相对时间，如："刚刚"、"5分钟前"、"2小时前"、"3天前"、"1个月前"

### 返回值

- 类型：`string`
- 无效输入返回：`'-'`

## 使用示例

```javascript
// 基础用法
formatTimestamp(1672531200)
// 输出: "2023/01/01 00:00"

// 只显示日期
formatTimestamp(1672531200, 'date')
// 输出: "2023/01/01"

// 只显示时间
formatTimestamp(1672531200, 'time')
// 输出: "00:00"

// 完整时间
formatTimestamp(1672531200, 'full')
// 输出: "2023/01/01 00:00:00"

// 相对时间
formatRelativeTime(1672531200)
// 输出: "X年前" / "X个月前" / "X天前" / "X小时前" / "X分钟前" / "刚刚"

// 处理 null 或 undefined
formatTimestamp(null)
// 输出: "-"

// 处理 ISO 字符串
formatTimestamp("2023-01-01T00:00:00Z")
// 输出: "2023/01/01 00:00"

// 在表格列渲染中使用
{
  title: '创建时间',
  key: 'created_at',
  render: (row) => formatTimestamp(row.created_at)
}

// 相对时间在项目卡片中使用
{
  title: '更新时间',
  key: 'updated_at',
  render: (row) => formatRelativeTime(row.updated_at)
}
```

## Dayjs 配置

项目已安装：
- `dayjs`: v1.11.19
- `dayjs/plugin/relativeTime`: 相对时间插件
- `zh-cn`: 中文本地化

## 已修改的文件

以下文件已更新为使用统一的日期格式化方法：

1. ✅ `@/utils/format.js` - 使用 dayjs 重写所有格式化函数
2. ✅ `@/views/Users.vue` - 移除自定义 `formatDate` 函数
3. ✅ `@/views/FileReviewHistory.vue` - 移除自定义 `formatDate` 函数
4. ✅ `@/views/Dashboard.vue` - 移除自定义 `formatReportTime` 函数
5. ✅ `@/views/ChatReview.vue` - 移除自定义 `formatDate` 函数
6. ✅ `@/views/ReviewLogs.vue` - 移除自定义 `formatDate` 函数，添加时间列格式化
7. ✅ `@/components/projects/ProjectCard.vue` - 移除自定义 `formatTime` 函数，使用 `formatRelativeTime`

## 注意事项

1. **不要在组件中定义自定义的日期格式化函数**
2. **始终使用 `formatTimestamp` 或 `formatRelativeTime` 函数**
3. **时间戳统一使用秒为单位**（不是毫秒）
4. **后端返回的时间戳假设为秒级 Unix 时间戳**
5. **不要直接使用 `new Date().toLocaleString()` 或 `dayjs()` 在组件中**

## 迁移检查清单

当添加新的日期显示功能时，请确保：

- [ ] 导入 `formatTimestamp` 或 `formatRelativeTime` from '@/utils/format'
- [ ] 使用统一的格式化函数，而不是 `new Date().toLocaleString()` 或原生 dayjs
- [ ] 不要创建自定义的 `formatDate`、`formatTime` 等函数
- [ ] 在表格渲染中使用 `render: (row) => formatTimestamp(row.field_name)`
- [ ] 相对时间使用 `formatRelativeTime`（如项目卡片的时间显示）
