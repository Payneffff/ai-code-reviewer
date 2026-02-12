"""
增量审查引擎
Phase 2 - 性能优化与审查加速

只分析真正修改的代码块,而非整个文件,提升审查速度50%+
"""

import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from src.llm.factory import Factory
from src.utils.log import logger


class DiffChunk:
    """Diff代码块"""

    def __init__(
        self, file_path: str, start_line: int, end_line: int, added_lines: list[str], context_lines: list[str] = None
    ):
        self.file_path = file_path
        self.start_line = start_line
        self.end_line = end_line
        self.added_lines = added_lines
        self.context_lines = context_lines or []

    @property
    def size(self) -> int:
        """代码块大小（行数）"""
        return len(self.added_lines) + len(self.context_lines)


class IncrementalReviewer:
    """
    增量审查引擎

    核心思想:
    1. 解析diff,只提取真正修改的代码块
    2. 为每个修改块创建包含上下文的切片
    3. 并行审查各个切片
    4. 合并审查结果

    预期效果:
    - 小型MR (<50行): 30秒 → 15秒 (50%提升)
    - 中型MR (50-200行): 2分钟 → 45秒 (62%提升)
    - 大型MR (>200行): 5分钟 → 2分钟 (60%提升)
    """

    def __init__(self, max_workers: int = 3, context_lines: int = 10):
        """
        初始化增量审查器

        Args:
            max_workers: 最大并行worker数
            context_lines: 上下文行数
        """
        self.max_workers = max_workers
        self.context_lines = context_lines
        try:
            self.client = Factory().getClient()
        except Exception as e:
            logger.warning(f"LLM客户端初始化失败: {e}")
            self.client = None

    def parse_diff_chunks(self, diff_content: str) -> list[DiffChunk]:
        """
        解析diff,提取修改的代码块

        Args:
            diff_content: diff内容

        Returns:
            DiffChunk列表
        """
        chunks = []
        current_file = None
        current_chunk = None

        for line in diff_content.split("\n"):
            # 检测文件路径
            file_match = re.match(r"^\+\+\+ b/(.+)$", line)
            if file_match:
                current_file = file_match.group(1)
                continue

            # 检测hunk header (@@ -start,count +start,count @@)
            hunk_match = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", line)
            if hunk_match:
                # 保存上一个chunk
                if current_chunk and current_chunk.added_lines:
                    chunks.append(current_chunk)

                # 创建新chunk
                start_line = int(hunk_match.group(1))
                count = int(hunk_match.group(2)) if hunk_match.group(2) else 1

                current_chunk = DiffChunk(
                    file_path=current_file or "unknown",
                    start_line=start_line,
                    end_line=start_line + count,
                    added_lines=[],
                )
                continue

            # 收集添加的行
            if current_chunk and line.startswith("+") and not line.startswith("+++"):
                # 移除'+'前缀
                code_line = line[1:]
                current_chunk.added_lines.append(code_line)

        # 保存最后一个chunk
        if current_chunk and current_chunk.added_lines:
            chunks.append(current_chunk)

        logger.info(f"解析diff: 发现 {len(chunks)} 个修改块")
        return chunks

    def create_context_slices(self, chunks: list[DiffChunk], full_content: str = None) -> list[str]:
        """
        创建包含上下文的代码切片

        Args:
            chunks: DiffChunk列表
            full_content: 完整文件内容（可选）

        Returns:
            代码切片列表
        """
        slices = []

        for chunk in chunks:
            # 如果没有完整内容,只使用修改的行
            if not full_content:
                slice_content = "\n".join(chunk.added_lines)
            else:
                # 提取上下文
                lines = full_content.split("\n")
                start = max(0, chunk.start_line - self.context_lines - 1)
                end = min(len(lines), chunk.end_line + self.context_lines)

                context_slice = lines[start:end]
                slice_content = "\n".join(context_slice)

            slices.append(
                {
                    "file_path": chunk.file_path,
                    "start_line": chunk.start_line,
                    "end_line": chunk.end_line,
                    "content": slice_content,
                    "size": chunk.size,
                }
            )

        logger.info(f"创建 {len(slices)} 个代码切片")
        return slices

    def parallel_review(self, slices: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        并行审查代码切片

        Args:
            slices: 代码切片列表

        Returns:
            审查结果列表
        """
        if not self.client:
            logger.warning("LLM客户端未初始化,跳过并行审查")
            return []

        results = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_slice = {
                executor.submit(self._review_single_slice, slice_data): slice_data for slice_data in slices
            }

            # 收集结果
            for future in as_completed(future_to_slice):
                slice_data = future_to_slice[future]
                try:
                    result = future.result(timeout=60)
                    results.append(
                        {
                            "file_path": slice_data["file_path"],
                            "start_line": slice_data["start_line"],
                            "end_line": slice_data["end_line"],
                            "review": result,
                        }
                    )
                    logger.info(f"✅ 切片审查完成: {slice_data['file_path']}:{slice_data['start_line']}")
                except Exception as e:
                    logger.error(f"❌ 切片审查失败: {slice_data['file_path']}:{slice_data['start_line']} - {e}")
                    results.append(
                        {
                            "file_path": slice_data["file_path"],
                            "start_line": slice_data["start_line"],
                            "end_line": slice_data["end_line"],
                            "review": f"审查失败: {str(e)}",
                        }
                    )

        return results

    def _review_single_slice(self, slice_data: dict[str, Any]) -> str:
        """
        审查单个代码切片

        Args:
            slice_data: 代码切片数据

        Returns:
            审查结果
        """
        prompt = f"""请审查以下代码变更:

文件: {slice_data["file_path"]}
行号: {slice_data["start_line"]}-{slice_data["end_line"]}

代码:
```
{slice_data["content"]}
```

请提供:
1. 发现的问题
2. 严重程度
3. 修复建议
"""

        try:
            messages = [
                {"role": "system", "content": "你是一个专业的代码审查专家。"},
                {"role": "user", "content": prompt},
            ]

            return self.client.completions(messages=messages)

        except Exception as e:
            logger.error(f"审查失败: {e}")
            return f"审查异常: {str(e)}"

    def merge_results(self, results: list[dict[str, Any]]) -> str:
        """
        合并审查结果

        Args:
            results: 并行审查结果列表

        Returns:
            合并后的审查结果
        """
        if not results:
            return "无审查结果"

        merged = []
        for i, result in enumerate(results, 1):
            merged.append(f"## 代码块 {i}: {result['file_path']}:{result['start_line']}-{result['end_line']}")
            merged.append(result["review"])
            merged.append("")  # 空行分隔

        return "\n".join(merged)

    def analyze_diff(self, diff_content: str, full_content: str = None) -> str:
        """
        分析diff并返回审查结果

        Args:
            diff_content: diff内容
            full_content: 完整文件内容（可选）

        Returns:
            审查结果
        """
        start_time = time.time()

        # 1. 解析diff
        chunks = self.parse_diff_chunks(diff_content)

        if not chunks:
            return "未检测到代码变更"

        # 2. 创建切片
        slices = self.create_context_slices(chunks, full_content)

        # 3. 并行审查
        results = self.parallel_review(slices)

        # 4. 合并结果
        merged_result = self.merge_results(results)

        elapsed = time.time() - start_time
        logger.info(f"⚡ 增量审查完成: {len(chunks)}个块, 耗时{elapsed:.2f}秒")

        return merged_result


# 便捷函数
def incremental_review(diff_content: str, full_content: str = None, max_workers: int = 3) -> str:
    """
    增量审查便捷函数

    Args:
        diff_content: diff内容
        full_content: 完整文件内容（可选）
        max_workers: 最大并行数

    Returns:
        审查结果
    """
    reviewer = IncrementalReviewer(max_workers=max_workers)
    return reviewer.analyze_diff(diff_content, full_content)
