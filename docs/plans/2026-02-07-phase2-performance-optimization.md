# Phase 2: 性能优化与审查加速 - 实施指南

**目标**: 提升审查速度50%+,优化用户体验,解决性能瓶颈

---

## 核心功能

### 1. 增量审查引擎

**原理**: 只分析真正修改的代码块,而非整个文件

**实现位置**: `src/utils/incremental_reviewer.py`

**关键方法**:
```python
class IncrementalReviewer:
    def parse_diff_chunks(self, diff_content):
        """解析diff,提取修改的代码块"""

    def create_context_slices(self, chunks, context_lines=10):
        """创建包含上下文的代码切片"""

    def parallel_review(self, slices, max_workers=3):
        """并行审查代码切片"""
```

**预期效果**:
- 小型MR (<50行): 30秒 → 15秒 (50%提升)
- 中型MR (50-200行): 2分钟 → 45秒 (62%提升)
- 大型MR (>200行): 5分钟 → 2分钟 (60%提升)

### 2. 智能缓存机制

**三级缓存**:
- L1: 内存缓存 (TTL 1小时)
- L2: 数据库缓存 (持久化)
- L3: LLM响应缓存 (跨项目)

**实现位置**: `src/utils/review_cache.py`

**数据库表**:
```sql
CREATE TABLE review_cache (
    id INTEGER PRIMARY KEY,
    cache_key VARCHAR(64) UNIQUE,
    file_path VARCHAR(500),
    diff_hash VARCHAR(64),
    review_result TEXT,
    created_at INTEGER,
    expires_at INTEGER
);
```

**预期效果**:
- 缓存命中率 >40%
- 重复审查延迟 <100ms

### 3. 审查优先级队列

**优先级定义**:
```python
class Priority(Enum):
    CRITICAL = 1  # Hotfix分支
    HIGH = 2      # 主分支
    NORMAL = 3    # 功能分支
    LOW = 4       # 文档修改
```

**计算逻辑**:
- 主分支/hotfix: 高优先级
- 小文件(<3个): 优先处理
- 重要用户: 提升优先级

**实现位置**: 扩展 `src/service/review_queue.py`

### 4. 自适应并发控制

**动态调整并发数**:
```python
class AdaptiveConcurrency:
    def adjust_workers(self, queue_size, avg_response_time):
        # 队列积压 + 响应快 → 增加并发
        # 队列空闲 + 响应慢 → 减少并发
```

**配置**:
- 最小并发: 2
- 最大并发: 10
- 默认: 3

---

## 实施步骤

### Step 1: 创建增量审查器
```bash
# 创建文件
touch src/utils/incremental_reviewer.py
touch tests/test_incremental_reviewer.py
```

### Step 2: 实现缓存系统
```bash
touch src/utils/review_cache.py
touch tests/test_review_cache.py
```

### Step 3: 扩展队列系统
```bash
# 修改 src/service/review_queue.py
# 添加 PriorityReviewQueue 类
```

### Step 4: 集成到现有流程
```bash
# 修改 src/utils/code_reviewer.py
# 使用 IncrementalReviewer 包装
```

---

## 性能测试

### 基准测试
```python
def test_review_performance():
    # 测试不同规模MR的审查时间
    small_mr = create_mr(size=30)
    medium_mr = create_mr(size=150)
    large_mr = create_mr(size=500)

    assert review_time(small_mr) < 15  # 秒
    assert review_time(medium_mr) < 45  # 秒
    assert review_time(large_mr) < 120  # 秒
```

### 缓存测试
```python
def test_cache_hit_rate():
    # 重复审查相同代码
    for _ in range(10):
        review(code)

    assert cache_hit_rate() > 0.4
```

---

## 配置选项

```bash
# .env
ENABLE_INCREMENTAL_REVIEW=1
ENABLE_REVIEW_CACHE=1
CACHE_TTL=3600
MAX_CONCURRENT_REVIEWS=3
ADAPTIVE_CONCURRENCY=1
```

---

**预计开发周期**: 2-3周
**成功指标**: 审查速度提升 >50%, 缓存命中率 >40%
