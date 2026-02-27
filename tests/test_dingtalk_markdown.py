"""钉钉 Markdown 清理器测试脚本"""

from src.utils.messaging.dingtalk_markdown import DingTalkMarkdownCleaner


# 测试用例
test_cases = [
    {
        "name": "代码块保护",
        "input": "```python\ndef test():\n    user_id = 123\n```",
        "expected": "```python\ndef test():\n    user_id = 123\n```",
    },
    {
        "name": "行内代码保护",
        "input": "使用 `user_id` 变量",
        "expected": "使用 `user_id` 变量",
    },
    {
        "name": "加粗保护",
        "input": "**重要**: user_id 不能为空",
        "expected": "**重要**: user_id 不能为空",
    },
    {
        "name": "多余空行清理",
        "input": "第一行\n\n\n\n第二行",
        "expected": "第一行\n\n第二行",
    },
    {
        "name": "列表格式保护",
        "input": "- 第一项\n- 第二项",
        "expected": "- 第一项\n- 第二项",
    },
    {
        "name": "标题格式保护",
        "input": "## 二级标题",
        "expected": "## 二级标题",
    },
]


def run_tests():
    """运行测试用例"""
    print("=" * 60)
    print("钉钉 Markdown 清理器测试")
    print("=" * 60)

    passed = 0
    failed = 0

    for i, test_case in enumerate(test_cases, 1):
        name = test_case["name"]
        input_text = test_case["input"]
        expected = test_case.get("expected")
        expected_contains = test_case.get("expected_contains")

        result = DingTalkMarkdownCleaner.clean(input_text)

        # 验证结果
        is_passed = True
        if expected and result == expected:
            is_passed = True
        elif expected_contains:
            is_passed = all(exp in result for exp in expected_contains)
        else:
            is_passed = False

        status = "✅ PASS" if is_passed else "❌ FAIL"
        print(f"\n测试 {i}: {name} {status}")

        print(f"输入:\n{repr(input_text)}")
        print(f"\n输出:\n{repr(result)}")

        if expected:
            print(f"\n期望:\n{repr(expected)}")

        if is_passed:
            passed += 1
        else:
            failed += 1

    print("\n" + "=" * 60)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("=" * 60)

    # 实际审查结果测试
    print("\n" + "=" * 60)
    print("实际审查结果测试")
    print("=" * 60)

    real_review_result = """
## 代码审查结果

### 问题列表

- **安全问题**: 函数 `authenticate_user` 中的 SQL 注入风险
  - 位置: 第 45 行
  - 建议: 使用参数化查询
  ```python
  # 错误示例
  query = f"SELECT * FROM users WHERE id={user_id}"
  # 正确做法
  query = "SELECT * FROM users WHERE id=?"
  cursor.execute(query, (user_id,))
  ```

- **性能问题**: 循环嵌套导致 O(n²) 复杂度
  - 位置: 第 78-85 行
  - 建议: 使用字典优化查询

- **代码规范**: 变量命名不符合 PEP 8
  - 变量名: `user_name_list`
  - 建议: 改为 `user_name_list` (保持一致)

### 总结

代码质量评分: 7.5/10
主要问题: 安全风险较高，建议优先修复 SQL 注入问题。
    """

    cleaned = DingTalkMarkdownCleaner.clean(real_review_result)
    print("\n清理后的审查结果:")
    print("-" * 60)
    print(cleaned)
    print("-" * 60)


if __name__ == "__main__":
    run_tests()
