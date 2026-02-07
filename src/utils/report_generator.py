"""
报告生成器

使用模板框架 + LLM 填充分析的方式生成报告
"""
import json
from datetime import datetime
from typing import Dict, List

from src.llm.factory import Factory
from src.entity.report_entity import ReportConfig, ReportEntity
from src.utils.log import logger


class ReportGenerator:
    """报告生成器"""

    def __init__(self):
        """初始化报告生成器"""
        self.client = Factory().getClient()

    def generate(self, data: Dict) -> str:
        """
        生成报告内容（Markdown 格式）

        Args:
            data: 收集的报告数据

        Returns:
            str: Markdown 格式的报告内容
        """
        report_type = data['report_type']
        start_time = data['start_time']
        end_time = data['end_time']

        # 生成报告标题
        title = self._generate_title(report_type, start_time, end_time)

        # 构建报告框架
        report_md = f"# {title}\n\n"

        # 添加概览部分
        report_md += self._generate_overview(data)

        # 根据数据源添加详细内容
        if 'mr_data' in data:
            report_md += self._generate_mr_section(data['mr_data'])

        if 'push_data' in data:
            report_md += self._generate_push_section(data['push_data'])

        if 'issues_data' in data:
            report_md += self._generate_issues_section(data['issues_data'])

        if 'quality_data' in data:
            report_md += self._generate_quality_section(data['quality_data'])

        # 添加开发者工作摘要（使用 LLM 生成）
        if 'mr_data' in data or 'push_data' in data:
            report_md += self._generate_developer_summary(data)

        # 添加生成时间
        generated_time = datetime.fromtimestamp(end_time).strftime('%Y-%m-%d %H:%M:%S')
        report_md += f"\n\n---\n\n*报告生成时间: {generated_time}*\n"

        return report_md

    def _generate_title(self, report_type: str, start_time: int, end_time: int) -> str:
        """生成报告标题"""
        type_label = ReportConfig.get_type_label(report_type)
        date_str = datetime.fromtimestamp(start_time).strftime('%Y-%m-%d')

        if report_type == ReportConfig.TYPE_DAILY:
            return f"{type_label} - {date_str}"
        elif report_type == ReportConfig.TYPE_WEEKLY:
            end_date_str = datetime.fromtimestamp(end_time).strftime('%Y-%m-%d')
            return f"{type_label} - {date_str} 至 {end_date_str}"
        elif report_type == ReportConfig.TYPE_MONTHLY:
            end_date_str = datetime.fromtimestamp(end_time).strftime('%Y-%m-%d')
            return f"{type_label} - {date_str} 至 {end_date_str}"
        else:
            return f"{type_label} - {date_str}"

    def _generate_overview(self, data: Dict) -> str:
        """生成概览部分"""
        overview = "## 📊 概览\n\n"

        # 统计总数
        mr_count = data.get('mr_data', {}).get('total_count', 0)
        push_count = data.get('push_data', {}).get('total_count', 0)
        issues_count = data.get('issues_data', {}).get('total_count', 0)

        overview += f"- **MR/PR 审查**: {mr_count} 个\n"
        overview += f"- **Push 提交**: {push_count} 次\n"
        overview += f"- **发现问题**: {issues_count} 个\n"

        # 质量指标
        if 'quality_data' in data:
            quality = data['quality_data']
            overview += f"- **综合质量评分**: {quality.get('overall_score', 0):.1f}/100\n"
            overview += f"- **代码变更**: +{quality.get('total_additions', 0)} / -{quality.get('total_deletions', 0)} 行\n"

        overview += "\n"
        return overview

    def _generate_mr_section(self, mr_data: Dict) -> str:
        """生成 MR/PR 审查部分"""
        section = "## 🔍 MR/PR 审查统计\n\n"

        if mr_data['total_count'] == 0:
            section += "本周期内无 MR/PR 审查记录。\n\n"
            return section

        # 总体统计
        section += f"- **审查总数**: {mr_data['total_count']} 个\n"
        section += f"- **平均评分**: {mr_data.get('avg_score', 0):.1f}/100\n"
        section += f"- **代码变更**: +{mr_data.get('total_additions', 0)} / -{mr_data.get('total_deletions', 0)} 行\n\n"

        # 按项目统计
        if mr_data.get('by_project'):
            section += "### 按项目统计\n\n"
            section += "| 项目 | MR 数量 |\n"
            section += "|------|--------|\n"
            for project, count in sorted(mr_data['by_project'].items(), key=lambda x: x[1], reverse=True):
                section += f"| {project} | {count} |\n"
            section += "\n"

        return section

    def _generate_push_section(self, push_data: Dict) -> str:
        """生成 Push 提交部分"""
        section = "## 💾 Push 提交统计\n\n"

        if push_data['total_count'] == 0:
            section += "本周期内无 Push 提交记录。\n\n"
            return section

        # 总体统计
        section += f"- **提交总数**: {push_data['total_count']} 次\n"
        section += f"- **代码变更**: +{push_data.get('total_additions', 0)} / -{push_data.get('total_deletions', 0)} 行\n\n"

        # 按项目统计
        if push_data.get('by_project'):
            section += "### 按项目统计\n\n"
            section += "| 项目 | 提交次数 |\n"
            section += "|------|----------|\n"
            for project, count in sorted(push_data['by_project'].items(), key=lambda x: x[1], reverse=True):
                section += f"| {project} | {count} |\n"
            section += "\n"

        return section

    def _generate_issues_section(self, issues_data: Dict) -> str:
        """生成问题统计部分"""
        section = "## ⚠️ 问题统计\n\n"

        if issues_data['total_count'] == 0:
            section += "本周期内未发现问题。\n\n"
            return section

        # 总体统计
        section += f"- **问题总数**: {issues_data['total_count']} 个\n"
        section += f"- **误报数量**: {issues_data.get('false_positive_count', 0)} 个\n\n"

        # 按类型统计
        if issues_data.get('by_type'):
            section += "### 按类型分布\n\n"
            section += "| 类型 | 数量 |\n"
            section += "|------|------|\n"
            for issue_type, count in sorted(issues_data['by_type'].items(), key=lambda x: x[1], reverse=True):
                type_label = self._get_issue_type_label(issue_type)
                section += f"| {type_label} | {count} |\n"
            section += "\n"

        # 按严重程度统计
        if issues_data.get('by_severity'):
            section += "### 按严重程度分布\n\n"
            section += "| 严重程度 | 数量 |\n"
            section += "|----------|------|\n"
            severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
            for severity, count in sorted(
                issues_data['by_severity'].items(),
                key=lambda x: severity_order.get(x[0], 999)
            ):
                severity_label = self._get_severity_label(severity)
                section += f"| {severity_label} | {count} |\n"
            section += "\n"

        return section

    def _generate_quality_section(self, quality_data: Dict) -> str:
        """生成质量指标部分"""
        section = "## 📈 质量指标\n\n"

        section += f"- **综合评分**: {quality_data.get('overall_score', 0):.1f}/100\n"
        section += f"- **MR 平均评分**: {quality_data.get('mr_avg_score', 0):.1f}/100\n"
        section += f"- **Push 平均评分**: {quality_data.get('push_avg_score', 0):.1f}/100\n"
        section += f"- **净增代码行数**: {quality_data.get('net_changes', 0):+d} 行\n\n"

        # 评分评级
        score = quality_data.get('overall_score', 0)
        if score >= 90:
            grade = "优秀 🌟"
        elif score >= 80:
            grade = "良好 👍"
        elif score >= 70:
            grade = "中等 👌"
        elif score >= 60:
            grade = "及格 ⚠️"
        else:
            grade = "需要改进 ❌"

        section += f"**整体评级**: {grade}\n\n"

        return section

    def _generate_developer_summary(self, data: Dict) -> str:
        """
        生成开发者工作摘要（使用 LLM）

        Args:
            data: 收集的报告数据

        Returns:
            str: 开发者工作摘要
        """
        section = "## 👥 开发者工作摘要\n\n"

        try:
            # 准备 LLM 提示词
            prompt = self._build_developer_summary_prompt(data)

            # 调用 LLM 生成摘要
            summary = self.client.completions(messages=[
                {"role": "user", "content": prompt}
            ])

            section += summary + "\n\n"

        except Exception as e:
            logger.error(f"LLM 生成开发者摘要失败: {e}")
            section += "*（摘要生成失败）*\n\n"

        return section

    def _build_developer_summary_prompt(self, data: Dict) -> str:
        """构建开发者摘要的 LLM 提示词"""
        # 合并 MR 和 Push 的作者数据
        author_stats = {}

        # 处理 MR 数据
        if 'mr_data' in data:
            for author, stats in data['mr_data'].get('by_author', {}).items():
                if author not in author_stats:
                    author_stats[author] = {
                        'mr_count': 0,
                        'push_count': 0,
                        'additions': 0,
                        'deletions': 0
                    }
                author_stats[author]['mr_count'] = stats['count']
                author_stats[author]['additions'] += stats.get('additions', 0)
                author_stats[author]['deletions'] += stats.get('deletions', 0)

        # 处理 Push 数据
        if 'push_data' in data:
            for author, stats in data['push_data'].get('by_author', {}).items():
                if author not in author_stats:
                    author_stats[author] = {
                        'mr_count': 0,
                        'push_count': 0,
                        'additions': 0,
                        'deletions': 0
                    }
                author_stats[author]['push_count'] = stats['count']
                author_stats[author]['additions'] += stats.get('additions', 0)
                author_stats[author]['deletions'] += stats.get('deletions', 0)

        # 构建 JSON 数据
        authors_json = json.dumps(author_stats, ensure_ascii=False, indent=2)

        prompt = f"""以下是开发者在本周期的代码提交统计信息（JSON 格式）：

```json
{authors_json}
```

请根据以上数据，为每个开发者生成简洁的工作摘要，要求：

1. **格式要求**：使用 Markdown 格式，每个开发者使用二级标题（##）
2. **内容要点**：
   - 总提交次数（MR + Push）
   - 代码变更量（新增/删除行数）
   - 主要工作内容（根据提交量和代码变更推断）
3. **语言风格**：专业、客观、简洁
4. **排序**：按提交次数从多到少排序

示例格式：
## 张三
- 提交 15 次（8 个 MR + 7 次 Push）
- 代码变更：+1,234 / -567 行
- 主要工作：用户模块重构和性能优化

请直接生成摘要，不要添加额外的开场白或总结。"""

        return prompt

    def _get_issue_type_label(self, issue_type: str) -> str:
        """获取问题类型的中文名称"""
        type_labels = {
            'bug': 'Bug',
            'code_smell': '代码异味',
            'security': '安全问题',
            'performance': '性能问题',
            'style': '代码风格',
            'documentation': '文档问题',
            'error_prone': '错误倾向',
            'duplication': '重复代码'
        }
        return type_labels.get(issue_type, issue_type)

    def _get_severity_label(self, severity: str) -> str:
        """获取严重程度的中文名称"""
        severity_labels = {
            'critical': '🔴 严重',
            'high': '🟠 高',
            'medium': '🟡 中',
            'low': '🟢 低'
        }
        return severity_labels.get(severity, severity)
