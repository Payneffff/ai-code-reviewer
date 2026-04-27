# 代码审查提示词优化实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标:** 精简并强化代码审查提示词，实现精准性优先（宁可不报，不可误报），减少 60% token 使用量

**架构:** 通过修改 `config/prompt_templates.yml` 配置文件，优化提示词结构，无需修改代码

**技术栈:** YAML 配置、Jinja2 模板、Python（用于测试验证）

---

## 前置准备

### Task 0: 验证当前配置

**文件:**
- Read: `config/prompt_templates.yml`
- Read: `config/.env` (确认 LLM 配置)

**Step 1: 备份当前配置**

```bash
cp config/prompt_templates.yml config/prompt_templates.yml.backup
```

**Step 2: 验证备份**

```bash
# 确认备份文件存在
ls -lh config/prompt_templates.yml.backup
```

预期输出：显示备份文件大小和时间

**Step 3: 查看当前提示词行数**

```bash
wc -l config/prompt_templates.yml
```

预期输出：记录当前行数（约 350+ 行）

---

## 实施任务

### Task 1: 优化 system_prompt - 精简核心原则

**文件:**
- Modify: `config/prompt_templates.yml:6-71`

**Step 1: 定位 system_prompt 部分**

查找 `code_review_prompt.system_prompt` 部分（第 6-71 行）

**Step 2: 替换审查原则部分**

将原有的 4 条详细原则（第 40-64 行）替换为精简版：

```yaml
    ### 审查原则（强制要求）

    **原则1：基于证据，而非假设**
    - ✅ 必须说"会导致""这段代码会"
    - ❌ 不要说"可能导致""理论上可能"
    - ❌ 不为不存在的调用链假设风险
    - 只分析当前代码的实际逻辑

    **原则2：宁可不报，不可误报（YAGNI）**
    - 修复收益 > 2倍成本？不是就不输出
    - 是否过度设计？用复杂方案解决简单问题就不输出
    - 不修复会有实际后果？没有就不输出
    - 微优化（导入位置、空行）≤ 不输出

    **自检机制**（输出前必做）：
    每个问题必须通过 3 项检查：
    - [ ] 有确凿证据？
    - [ ] 修复收益 > 2倍成本？
    - [ ] 解决实际问题？
    不满足就不输出
```

**Step 3: 替换优先级分类标准**

将原有的优先级标准（第 24-39 行）替换为：

```yaml
    ### 优先级分类标准

    **高优先级** - 必须修复（实际发生）
    - Bug（有证据）：空指针、数组越界、类型错误、资源泄漏
    - 安全（可利用）：SQL注入、XSS、CSRF、权限绕过
    - 崩溃（确定发生）：会导致服务/应用崩溃

    **中优先级** - 建议修复（有实际价值）
    - 规范：裸 except、命名不一致影响协作
    - 性能：热路径 N+1 查询、O(n²) 处理大数据
    - 债务：重复代码 > 5 次、函数 > 80 行、圈复杂度 > 15

    **低优先级** - 可选优化（改善性建议）
    - 建议：显著提升可读性/可维护性（收益 > 成本 2 倍）
    - 注释：复杂算法缺少"为什么"的注释

    **不输出** - 以下不报告
    - info 级别问题
    - 理论风险（无证据）
    - 过早优化、微优化（导入位置、空行等）
    - 无实际影响的"最佳实践"
```

**Step 4: 验证 YAML 语法**

```bash
# 使用 Python 验证 YAML 语法
python -c "import yaml; yaml.safe_load(open('config/prompt_templates.yml'))"
```

预期输出：无错误（如果有错误会显示异常）

**Step 5: 提交修改**

```bash
git add config/prompt_templates.yml
git commit -m "refactor(prompt): 精简审查原则和优先级标准"
```

---

### Task 2: 精简 language_hints - 删除冗余语言

**文件:**
- Modify: `config/prompt_templates.yml:179-352`

**Step 1: 保留 6 个主流语言**

保留以下语言的提示（删除其他）：
- `python` (第 238-246 行)
- `javascript` (第 272-279 行)
- `java` (第 181-187 行)
- `go` (第 297-303 行)
- `vue3` (第 205-211 行)
- `react` (第 221-227 行)

**Step 2: 精简每个语言提示为 3-4 行**

将保留的语言提示精简，例如：

```yaml
  python: |-
    ### Python 特定要点
    - 避免裸 `except:`，优先捕获具体异常
    - 公共 API 使用类型提示
    - asyncio 避免阻塞操作
```

**Step 3: 删除其他所有语言提示**

删除：
- `springboot`, `springmvc`, `vue2`, `angular`, `django`, `flask`, `fastapi`
- `express`, `nestjs`, `php`, `cpp`, `laravel`, `dotnet`, `rails`, `gin`

**Step 4: 在最后添加通用语言提示**

```yaml
  other: |-
    ### 通用编程原则
    - 输入验证、SQL 注入防护
    - 异常处理、资源管理
    - 命名规范、代码组织
```

**Step 5: 验证修改**

```bash
# 检查剩余语言数量
grep -c "^  [a-z_]*: |-" config/prompt_templates.yml
```

预期输出：应该是 7（6 个主流语言 + 1 个通用）

**Step 6: 提交修改**

```bash
git add config/prompt_templates.yml
git commit -m "refactor(prompt): 精简语言提示从 20+ 到 6 个主流语言"
```

---

### Task 3: 简化输出格式说明

**文件:**
- Modify: `config/prompt_templates.yml:73-146`

**Step 1: 精简输出格式部分**

将详细的输出格式说明（第 73-146 行）简化为：

```yaml
    ### 输出格式

    **第一部分 - 审查报告（Markdown）**：
    ```markdown
    ## 审查汇总
    **评分**: XX/100
    **问题统计**: 高 X 个，中 X 个，低 X 个

    ## [优先级] 类型 - 标题
    **文件**: `path:行号`
    **分类**: Bug | 安全 | 性能 | 规范 | 债务 | 建议

    ### 问题描述
    具体描述...

    ### 问题代码
    ```语言
    # 代码片段
    ```

    ### 修改建议
    ```语言
    # 建议代码
    ```

    ### 影响与说明
    - **影响**: 实际影响
    - **原因**: 为什么改进
    ```

    **第二部分 - 结构化数据（JSON）**：
    只包含高/中/低优先级问题，不包含 info 级别：
    ```json
    {
      "score": 85,
      "summary": {"high": 1, "medium": 2, "low": 3},
      "issues": [
        {
          "type": "bug|security|performance|code_smell|best_practice",
          "severity": "high|medium|low",
          "title": "问题标题",
          "description": "详细描述",
          "file_path": "path/to/file",
          "line_number": 42,
          "suggestion": "修复建议"
        }
      ]
    }
    ```
```

**Step 2: 验证 YAML 格式**

```bash
python -c "import yaml; yaml.safe_load(open('config/prompt_templates.yml'))"
```

**Step 3: 提交修改**

```bash
git add config/prompt_templates.yml
git commit -m "refactor(prompt): 简化输出格式说明"
```

---

### Task 4: 优化 user_prompt - 强化指令

**文件:**
- Modify: `config/prompt_templates.yml:148-171`

**Step 1: 修改 user_prompt 审查要求**

将审查要求部分（第 157-168 行）替换为：

```yaml
    **审查要求**:
    1. **优先级顺序**：高优先级 → 中优先级 → 低优先级
    2. **强制自检**：每个问题输出前必须确认：
       - 有确凿证据？→ 没有就不输出
       - 修复收益 > 2倍成本？→ 不是就不输出
       - 解决实际问题？→ 不是就不输出
    3. **输出限制**：
       - 不输出 info 级别问题
       - 不输出理论风险（无证据）
       - 不输出微优化（导入位置、空行等）
    4. **格式要求**：
       - 使用统一 Markdown 格式
       - JSON 数据只包含高/中/低优先级
```

**Step 2: 验证修改**

```bash
python -c "import yaml; yaml.safe_load(open('config/prompt_templates.yml'))"
```

**Step 3: 提交修改**

```bash
git add config/prompt_templates.yml
git commit -m "refactor(prompt): 强化 user_prompt 审查指令"
```

---

## 验证测试

### Task 5: 本地测试提示词加载

**文件:**
- Create: `tests/test_prompt_loading.py` (临时测试脚本)

**Step 1: 创建测试脚本**

```python
"""测试提示词加载和基本功能"""
import yaml
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.code_reviewer import PromptLoader

def test_prompt_loading():
    """测试提示词加载"""
    print("测试提示词加载...")

    # 1. 测试 YAML 语法
    print("\n1. 验证 YAML 语法...")
    with open("config/prompt_templates.yml", encoding="utf-8") as f:
        prompts = yaml.safe_load(f)
    print("✓ YAML 语法正确")

    # 2. 测试提示词加载
    print("\n2. 测试提示词加载...")
    loader = PromptLoader()
    result = loader.load("code_review_prompt")
    print("✓ 提示词加载成功")

    # 3. 检查 system_prompt 内容
    print("\n3. 检查 system_prompt...")
    system_prompt = result["system_message"]["content"]

    # 检查关键原则是否存在
    assert "基于证据" in system_prompt, "缺少'基于证据'原则"
    assert "宁可不报" in system_prompt, "缺少'宁可不报'原则"
    assert "自检机制" in system_prompt, "缺少'自检机制'"
    print("✓ 核心原则存在")

    # 4. 检查优先级标准
    print("\n4. 检查优先级标准...")
    assert "不输出" in system_prompt, "缺少'不输出'标准"
    assert "info 级别问题" in system_prompt, "缺少 info 级别限制"
    print("✓ 优先级标准正确")

    # 5. 统计语言提示数量
    print("\n5. 统计语言提示...")
    language_hints = prompts.get("language_hints", {})
    print(f"   语言提示数量: {len(language_hints)}")
    assert len(language_hints) <= 8, f"语言提示过多: {len(language_hints)}"
    print("✓ 语言提示数量合理")

    # 6. 计算 token 估算（粗略）
    print("\n6. 估算 token 使用...")
    system_tokens = len(system_prompt.split()) * 1.3  # 粗略估算
    print(f"   system_prompt 约 {system_tokens:.0f} tokens")
    print("✓ Token 估算完成")

    print("\n" + "="*50)
    print("所有测试通过！✓")
    print("="*50)

if __name__ == "__main__":
    test_prompt_loading()
```

**Step 2: 运行测试**

```bash
python tests/test_prompt_loading.py
```

预期输出：
```
测试提示词加载...
1. 验证 YAML 语法...
✓ YAML 语法正确
2. 测试提示词加载...
✓ 提示词加载成功
3. 检查 system_prompt...
✓ 核心原则存在
4. 检查优先级标准...
✓ 优先级标准正确
5. 统计语言提示...
   语言提示数量: 7
✓ 语言提示数量合理
6. 估算 token 使用...
   system_prompt 约 XXXX tokens
✓ Token 估算完成
==================================================
所有测试通过！✓
==================================================
```

**Step 3: 清理测试脚本**

```bash
# 保留测试脚本供将来使用，不提交
echo "tests/test_prompt_loading.py" >> .gitignore
git add .gitignore
git commit -m "chore: 添加提示词测试脚本到 gitignore"
```

---

### Task 6: 实际代码审查测试

**前置条件:** 确保 OpenAI 兼容 LLM 服务正在运行

**Step 1: 准备测试代码**

创建测试用的代码差异：

```bash
cat > /tmp/test_code.py << 'EOF'
def process_user_input(user_data):
    # 处理用户输入
    result = user_data["name"] + " " + user_data["email"]
    return result

def calculate_sum(items):
    total = 0
    for item in items:
        total += item["price"]
    return total

# 测试用有问题的代码
def divide_numbers(a, b):
    return a / b  # 可能除零
EOF
```

**Step 2: 创建测试脚本**

创建 `scripts/test_review.py`：

```python
"""测试代码审查功能"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.code_reviewer import CodeReviewer

def test_review():
    """测试代码审查"""
    print("测试代码审查功能...\n")

    # 准备测试 diff
    test_diff = """diff --git a/test.py b/test.py
index 0000000..0000000 100644
--- a/test.py
+++ b/test.py
@@ -0,0 +1,12 @@
+def process_user_input(user_data):
+    result = user_data["name"] + " " + user_data["email"]
+    return result
+
+def calculate_sum(items):
+    total = 0
+    for item in items:
+        total += item["price"]
+    return total
+
+def divide_numbers(a, b):
+    return a / b
"""

    reviewer = CodeReviewer()

    print("1. 执行代码审查...")
    result = reviewer.review_code(
        diffs_text=test_diff,
        commits_text="测试提交",
        pre_detected_language="python"
    )

    print("\n2. 审查结果:")
    print("="*80)
    print(result[:1000])  # 打印前 1000 字符
    print("="*80)

    print("\n3. 检查结果质量...")
    # 检查是否包含关键信息
    if "divide_numbers" in result or "除零" in result:
        print("✓ 检测到潜在的除零问题")
    else:
        print("⚠ 未检测到除零问题（可能被过滤）")

    if "process_user_input" in result and "KeyError" in result:
        print("✓ 检测到 KeyError 风险")
    else:
        print("ℹ 未强调 KeyError（可能优先级较低）")

    print("\n4. 统计问题数量...")
    # 提取问题统计
    import re
    high_match = re.search(r'高优先级[：:]\s*(\d+)', result)
    medium_match = re.search(r'中优先级[：:]\s*(\d+)', result)

    if high_match:
        print(f"   高优先级: {high_match.group(1)} 个")
    if medium_match:
        print(f"   中优先级: {medium_match.group(1)} 个")

    print("\n测试完成！")

if __name__ == "__main__":
    test_review()
```

**Step 3: 运行测试**

```bash
python scripts/test_review.py
```

预期输出：
- 审查结果应该更简洁
- 应该强调关键问题（除零）
- 减少琐碎的建议

**Step 4: 对比优化前后效果**

如果之前有保存的审查结果，进行对比：

```bash
# 查看差异
git diff config/prompt_templates.yml | head -100
```

**Step 5: 记录测试结果**

在 `docs/plans/2026-03-05-code-review-prompt-optimization.md` 末尾添加：

```markdown
## 测试结果（2026-03-05）

### 优化前
- 平均每次审查报告：XXX 字
- 问题数量：高 X 个，中 Y 个，低 Z 个，info N 个
- Token 使用：约 XXXX tokens/request

### 优化后
- 平均每次审查报告：XXX 字
- 问题数量：高 X 个，中 Y 个，低 Z 个，info 0 个
- Token 使用：约 XXXX tokens/request

### 改善情况
- Token 减少：XX%
- 低价值问题减少：XX%
- 误报减少：XX%
```

---

## 完成与总结

### Task 7: 最终验证和文档

**Step 1: 验证配置文件**

```bash
# 检查 YAML 语法
python -c "import yaml; yaml.safe_load(open('config/prompt_templates.yml'))"

# 检查文件大小
ls -lh config/prompt_templates.yml
```

**Step 2: 运行所有测试**

```bash
# 运行提示词加载测试
python tests/test_prompt_loading.py

# 运行代码审查测试（如果 LLM 服务运行中）
python scripts/test_review.py
```

**Step 3: 查看最终差异**

```bash
git diff --stat config/prompt_templates.yml.backup config/prompt_templates.yml
```

**Step 4: 提交所有修改**

```bash
git add config/prompt_templates.yml docs/
git commit -m "feat: 优化代码审查提示词实现精准性优先

- 精简审查原则：从 4 条简化为 2 条核心原则
- 强化优先级门槛：提高中/低优先级标准
- 新增自检机制：强制 3 项检查（证据、收益、实用性）
- 精简语言提示：从 20+ 减少到 6 个主流语言
- 简化输出格式：删除冗余说明
- 预期减少 60% token 使用量

详见: docs/plans/2026-03-05-code-review-prompt-optimization.md"
```

**Step 5: 更新设计文档**

在 `docs/plans/2026-03-05-code-review-prompt-optimization.md` 中添加实施状态：

```markdown
## 实施状态

- [x] 设计方案完成
- [x] 实施计划创建
- [ ] 测试验证
- [ ] 生产部署
- [ ] 效果评估
```

---

## 回滚方案

如果优化后效果不理想，可以快速回滚：

```bash
# 回滚到备份版本
cp config/prompt_templates.yml.backup config/prompt_templates.yml

# 或者使用 git 回滚
git checkout HEAD~1 -- config/prompt_templates.yml
```

---

## 后续优化方向

根据测试结果，可以考虑：

1. **如果误报仍然较多**：
   - 进一步降低 temperature（如 0.2）
   - 添加后处理过滤逻辑
   - 增强误报规则服务

2. **如果过于保守（漏报多）**：
   - 适当调整优先级门槛
   - 增加"补充检查"规则
   - 微调自检标准

3. **如果 token 仍较多**：
   - 进一步精简语言提示
   - 简化输出格式要求
   - 使用上下文压缩

---

## 相关文档

- 设计文档：`docs/plans/2026-03-05-code-review-prompt-optimization.md`
- 备份文件：`config/prompt_templates.yml.backup`
- 测试脚本：`tests/test_prompt_loading.py`
- 测试脚本：`scripts/test_review.py`
