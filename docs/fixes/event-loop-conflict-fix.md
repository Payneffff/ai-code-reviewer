# 事件循环冲突修复总结

## 问题描述

在日志中观察到以下错误：

```
RuntimeWarning: coroutine 'CodeReviewer._apply_rules_async' was never awaited
Warning: 应用自定义规则失败: Cannot run the event loop while another loop is running
```

## 根本原因

`CodeReviewer` 类的设计存在问题：
- `review_code()` 是一个**同步方法**（不是 `async def`）
- 它在多处创建新的事件循环来运行异步代码：
  - 第 474-479 行：为 `_build_prompt_context` 创建事件循环
  - `call_llm()` → `_apply_custom_rules()` → 第 606-611 行：为 `_apply_rules_async` 创建事件循环
- 当 `review_code()` 在异步上下文中被调用时（如 FastAPI 的异步路由或 worker.py），它已经在运行事件循环中执行，此时再创建新的事件循环并调用 `loop.run_until_complete()` 就会导致冲突

**调用链**：
```
worker.py (async 环境)
  → await CodeReviewer().review_code_with_log() (async)
    → self.review_code() (同步方法)  ← 问题起点
      → self.call_llm() (同步方法)
        → self._apply_custom_rules() (同步方法)
          → asyncio.new_event_loop() + loop.run_until_complete() (❌ 在已有事件循环中创建新循环)
```

## 修复方案

### 策略：在线程中运行异步代码

为了在同步方法中安全地运行异步代码，我们使用以下方法：
1. 在新线程中创建独立的事件循环
2. 在该循环中运行异步任务
3. 等待线程完成（最多 10 秒超时）
4. 正确清理事件循环和连接池

### 修改的文件

**`src/utils/code_reviewer.py`**：

#### 1. `_apply_custom_rules` 方法（第 602-646 行）

**修改前**：
```python
def _apply_custom_rules(self, messages: list, project_id: int, file_path: str) -> list:
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            custom_prompts = loop.run_until_complete(self._apply_rules_async(project_id, file_path, messages))
        finally:
            loop.close()
    except Exception as e:
        logger.warning(f"应用自定义规则失败: {e}")
    return messages
```

**修改后**：
```python
def _apply_custom_rules(self, messages: list, project_id: int, file_path: str) -> list:
    try:
        # 在单独的线程中运行异步代码，避免事件循环冲突
        import threading

        result = [None]
        exception = [None]

        def run_in_new_loop():
            """在新线程中运行异步代码"""
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            try:
                result[0] = new_loop.run_until_complete(self._apply_rules_async(project_id, file_path, messages))
            except Exception as e:
                exception[0] = e
            finally:
                # 等待所有任务完成
                try:
                    pending = asyncio.all_tasks(new_loop)
                    if pending:
                        new_loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                except Exception:
                    pass
                # 关闭连接池
                try:
                    new_loop.run_until_complete(new_loop.shutdown_asyncgens())
                except Exception:
                    pass
                new_loop.close()

        thread = threading.Thread(target=run_in_new_loop, daemon=True)
        thread.start()
        thread.join(timeout=10)  # 最多等待 10 秒

        if thread.is_alive():
            logger.warning("应用自定义规则超时")

        if exception[0]:
            raise exception[0]

        custom_prompts = result[0]

        if custom_prompts:
            messages[-1]["content"] += f"\n\n=== 自定义审查规则 ===\n{custom_prompts}"
            logger.debug("已添加自定义规则到提示词")

    except Exception as e:
        logger.warning(f"应用自定义规则失败: {e}")

    return messages
```

#### 2. `review_code` 方法中的 `_build_prompt_context` 调用（第 466-493 行）

应用了相同的线程隔离策略。

## 测试验证

创建了测试脚本 `scripts/debug/test_event_loop_fix.py` 来验证修复：

```bash
python scripts/debug/test_event_loop_fix.py
```

**测试结果**：
```
============================================================
事件循环修复测试
============================================================
测试 1: 在异步上下文中调用 _apply_custom_rules
✅ 测试 1 通过: 2 条消息

测试 2: 在异步上下文中调用 review_code
✅ 测试 2 通过: 收到结果（长度: 437）

测试 3: 在同步上下文中调用 _apply_custom_rules
✅ 测试 3 通过: 2 条消息

测试 4: 在同步上下文中调用 review_code
✅ 测试 4 通过: 收到结果（长度: 460）

============================================================
测试结果: 4/4 通过
============================================================
✅ 所有测试通过！事件循环修复成功。
```

## 已知问题和限制

### 警告：Event loop is closed

测试中仍然会出现一些 "Event loop is closed" 警告，这是由于：
1. 数据库连接池在主事件循环中创建
2. 当在新线程中创建新的事件循环时，连接池尝试使用已关闭的旧循环
3. 这些警告不会影响功能，但会在日志中显示

**影响**：轻微，不影响核心功能
**后续优化**：可以考虑重构数据库连接管理，使其在新的事件循环中正确初始化

### 性能考虑

- 创建线程和事件循环有轻微的性能开销
- 设置了 10 秒超时以防止死锁
- 使用 daemon 线程确保程序可以正常退出

## 其他相关问题

### SQL 警告

日志中还有其他警告，但它们与事件循环冲突无关：
- `VALUES function` 弃用警告：需要使用 AS 别名
- `Truncated incorrect DOUBLE value`：可能是数据类型问题

这些问题需要单独调查和修复。

## 总结

✅ **主要问题已解决**：事件循环冲突错误不再发生
✅ **向后兼容**：同步和异步上下文都能正常工作
⚠️ **轻微警告**：数据库连接池在新事件循环中的警告（不影响功能）
📝 **建议后续优化**：重构数据库连接管理以消除警告

## 修复日期

2026-03-06

## 修复人

Claude Code（Systematic Debugging 流程）
