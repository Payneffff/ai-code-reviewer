"""
语言检测器模块

自动检测代码的编程语言、框架和版本，支持：
- 基础语言检测（Python, JavaScript, TypeScript, Java, Go, PHP, C/C++）
- Vue 版本检测（Vue2/Vue3 + JS/TS）
- Spring Boot 检测
- 从 diff 内容或文件列表中检测
"""

import os
import re
from typing import Any

from src.utils.log import logger


class LanguageDetector:
    """语言检测器"""

    def __init__(self):
        """初始化语言检测器"""
        # 文件扩展名到语言的映射
        self.file_extensions = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".vue": "vue",
            ".java": "java",
            ".go": "go",
            ".php": "php",
            ".cpp": "cpp",
            ".cc": "cpp",
            ".cxx": "cpp",
            ".c": "c",
            ".h": "cpp",
            ".hpp": "cpp",
        }

    def detect_from_diff(self, diffs_text: str) -> str:
        """
        从 diff 文本中检测主要编程语言，支持区分 Vue2/Vue3 和 JS/TS

        Args:
            diffs_text: Git diff 文本

        Returns:
            检测到的语言标识（如 "python", "vue_vue3_ts" 等）
        """
        # 统计各种语言的文件数量
        language_counts = {}
        vue_details = []

        # 尝试多种文件路径模式
        file_patterns = [
            r"^\+\+\+ b/(.+)$",
            r"^\+\+\+ (.+)$",
            r"^--- a/(.+)$",
            r"^--- (.+)$",
            r"^diff --git a/(.+) b/(.+)$",
        ]

        # 用于检测 Vue 版本和脚本类型的内容累加器
        vue_file_content = ""
        current_vue_file = None

        for line in diffs_text.split("\n"):
            # 尝试所有文件路径模式
            file_path = None
            for pattern in file_patterns:
                match = re.search(pattern, line)
                if match:
                    if pattern == r"^diff --git a/(.+) b/(.+)$":
                        file_path = match.group(1)
                    else:
                        file_path = match.group(1)
                    break

            if file_path:
                # 获取文件扩展名
                ext = os.path.splitext(file_path)[1].lower()
                if ext in self.file_extensions:
                    lang = self.file_extensions[ext]
                    if ext == ".vue":
                        # 对于 Vue 文件，记录当前文件，准备收集内容
                        current_vue_file = file_path
                        vue_file_content = ""
                    else:
                        language_counts[lang] = language_counts.get(lang, 0) + 1
                        logger.info(f"检测到文件: {file_path}, 扩展名: {ext}, 语言: {lang}")

            # 如果正在处理 Vue 文件，累加内容用于版本和脚本类型检测
            if current_vue_file:
                vue_file_content += line + "\n"
                # 如果文件已结束，进行 Vue 版本检测
                if line.startswith("diff --git") or (line.startswith("@@") and "vue_file_content" in locals()):
                    # 检测 Vue 版本和脚本类型
                    vue_info = self._detect_vue_version_and_script_type(vue_file_content)
                    vue_info["file"] = current_vue_file
                    vue_details.append(vue_info)
                    logger.info(
                        f"检测到Vue文件: {current_vue_file}, 版本: {vue_info['version']}, 脚本类型: {vue_info['script_type']}"
                    )
                    current_vue_file = None
                    vue_file_content = ""

        # 处理最后一个 Vue 文件
        if current_vue_file and vue_file_content:
            vue_info = self._detect_vue_version_and_script_type(vue_file_content)
            vue_info["file"] = current_vue_file
            vue_details.append(vue_info)
            logger.info(
                f"检测到Vue文件: {current_vue_file}, 版本: {vue_info['version']}, 脚本类型: {vue_info['script_type']}"
            )

        # 如果检测到 Vue 文件，统计最常见组合
        if vue_details:
            vue_combinations = {}
            for detail in vue_details:
                combo = f"vue_{detail['version']}_{detail['script_type']}"
                vue_combinations[combo] = vue_combinations.get(combo, 0) + 1

            most_common = max(vue_combinations, key=vue_combinations.get)
            logger.info(f"检测到Vue文件组合统计: {vue_combinations}, 选择: {most_common}")
            return most_common

        # 如果没有通过文件路径检测到语言，尝试从内容中检测
        if not language_counts:
            # 检查是否包含 Vue 相关的内容
            if any(
                indicator in diffs_text.lower() for indicator in ["<template>", "<script>", "<style>", "vue", ".vue"]
            ):
                # 从内容中检测 Vue 版本
                vue_info = self._detect_vue_version_and_script_type(diffs_text)
                combo = f"vue_{vue_info['version']}_{vue_info['script_type']}"
                language_counts[combo] = 1
                logger.info(f"通过内容检测到Vue文件: {combo}")

            # 检查 JavaScript 特征
            elif any(
                indicator in diffs_text.lower()
                for indicator in [
                    "function",
                    "var ",
                    "let ",
                    "const ",
                    "=>",
                    "prompt(",
                    "alert(",
                    "console.log",
                    "document.",
                    "window.",
                    "addEventListener",
                ]
            ):
                language_counts["javascript"] = 1
                logger.info("通过内容检测到JavaScript代码")

            # 检查 Python 特征
            elif any(
                indicator in diffs_text.lower()
                for indicator in [
                    "def ",
                    "import ",
                    "from ",
                    "class ",
                    "if __name__",
                    "print(",
                    "self.",
                    "return ",
                    "try:",
                    "except:",
                    "with open(",
                ]
            ):
                language_counts["python"] = 1
                logger.info("通过内容检测到Python代码")

        # 返回出现最多的语言
        if language_counts:
            primary_language = max(language_counts, key=language_counts.get)
            logger.info(f"检测到主要编程语言: {primary_language}")

            # 对于 Java 代码，进一步检测是否为 SpringBoot
            if primary_language == "java" and self._is_springboot_project(diffs_text):
                logger.info("检测到SpringBoot项目，使用SpringBoot专用审查")
                return "springboot"

            return primary_language

        logger.info("未检测到特定编程语言，使用通用审查提示词")
        return "default"

    def _detect_vue_version_and_script_type(self, content: str) -> dict[str, str]:
        """
        检测 Vue 代码的版本（Vue2/Vue3）和脚本类型（JS/TS）

        Args:
            content: Vue 文件内容

        Returns:
            dict: {'version': 'vue2'|'vue3', 'script_type': 'js'|'ts'}
        """
        content_lower = content.lower()

        # TypeScript 强特征
        ts_strong_indicators = [
            'lang="ts"',
            'lang="typescript"',
            "lang='ts'",
            "lang='typescript'",
            '<script setup lang="ts">',
            '<script lang="ts">',
            '<script lang="typescript">',
        ]

        # TypeScript 中等特征
        ts_medium_indicators = [
            "interface ",
            "type ",
            "enum ",
            "implements ",
            "extends ",
            ": import(",
            ": require(",
        ]

        # 泛型语法特征
        ts_generic_indicators = [
            "<",
            "function<",
            "class<",
            "<T>",
            "<T extends",
            "<T =",
        ]

        has_typescript = False
        ts_score = 0

        # 检查强特征
        for indicator in ts_strong_indicators:
            if indicator in content_lower:
                ts_score += 10
                has_typescript = True
                break

        # 如果没有强特征，检查中等特征
        if not has_typescript:
            for indicator in ts_medium_indicators:
                if indicator in content_lower:
                    ts_score += 3

            for indicator in ts_generic_indicators:
                if indicator in content:
                    ts_score += 1

            if ts_score >= 3:
                has_typescript = True

        script_type = "ts" if has_typescript else "js"

        # Vue 版本检测
        vue3_strong = [
            "<script setup>",
            "defineprops(",
            "defineemits(",
            "defineexpose(",
            "definemodel(",
            '<script setup lang=',
            "createrapp",
            "vue.createapp",
            "<teleport>",
            "<suspense>",
        ]

        vue3_medium = [
            "watcheffect(",
            "onmounted(",
            "onunmounted(",
            "onbeforemount(",
            "onbeforeunmount(",
            "onupdated(",
            "onbeforeupdate(",
            "usestore(",
            "createpinia",
            "composition api",
            "v-model:",
            "emits:",
        ]

        vue3_weak = [
            "ref(",
            "reactive(",
            "computed(",
            "watch(",
            "setup(",
        ]

        vue2_strong = [
            "new vue(",
            "vue.component(",
            "vue.mixin(",
            "vue.filter(",
            "@component",
            "@prop",
            "@watch",
            "@vue/component",
        ]

        vue2_medium = [
            "beforecreate:",
            "beforedestroy:",
            "destroyed:",
            "$on(",
            "$once(",
            "$off(",
            "vue.set(",
            "vue.delete(",
            "filters:",
            ".sync",
            "slot-scope",
        ]

        vue2_weak = [
            "created:",
            "beforemount:",
            "mounted:",
            "beforeupdate:",
            "updated:",
            "vue.use(",
            "vue.directive(",
            "v-model.lazy",
        ]

        # 计算加权分数
        vue3_score = 0
        vue2_score = 0

        for indicator in vue3_strong:
            count = content_lower.count(indicator.lower())
            vue3_score += count * 10

        for indicator in vue2_strong:
            count = content_lower.count(indicator.lower())
            vue2_score += count * 10

        for indicator in vue3_medium:
            count = content_lower.count(indicator.lower())
            vue3_score += count * 5

        for indicator in vue2_medium:
            count = content_lower.count(indicator.lower())
            vue2_score += count * 5

        for indicator in vue3_weak:
            count = content_lower.count(indicator.lower())
            vue3_score += count * 2

        for indicator in vue2_weak:
            count = content_lower.count(indicator.lower())
            vue2_score += count * 2

        # 判断 Vue 版本
        score_diff = abs(vue3_score - vue2_score)
        threshold = 5

        if vue3_score > vue2_score and score_diff > threshold:
            version = "vue3"
        elif vue2_score > vue3_score and score_diff > threshold:
            version = "vue2"
        else:
            # 如果分数接近，检查强特征
            has_vue3_strong = any(ind in content_lower for ind in vue3_strong)
            has_vue2_strong = any(ind in content_lower for ind in vue2_strong)

            if has_vue3_strong and not has_vue2_strong:
                version = "vue3"
            elif has_vue2_strong and not has_vue3_strong:
                version = "vue2"
            else:
                version = "vue2"
                logger.info(
                    f"无法明确判断Vue版本，默认使用Vue2 (Vue3分数: {vue3_score}, Vue2分数: {vue2_score}, 差异: {score_diff})"
                )

        logger.info(
            f"Vue版本检测结果: {version}, 脚本类型: {script_type} (Vue3分数: {vue3_score}, Vue2分数: {vue2_score}, TS分数: {ts_score})"
        )

        return {"version": version, "script_type": script_type}

    def _is_springboot_project(self, content: str) -> bool:
        """
        检测 Java 代码是否为 SpringBoot 项目

        Args:
            content: 代码差异内容

        Returns:
            bool: 是否为 SpringBoot 项目
        """
        content_lower = content.lower()

        # 强 SpringBoot 特征
        springboot_strong = [
            "@springbootapplication",
            "@restcontroller",
            "@requestmapping",
            "@getmapping",
            "@postmapping",
            "@putmapping",
            "@deletemapping",
            "@patchmapping",
            "@requestbody",
            "@requestparam",
            "@pathvariable",
            "@service",
            "@repository",
            "@configuration",
            "@autowired",
            "@value",
            "@component",
            "@controller",
        ]

        # SpringBoot 核心包名
        springboot_packages = [
            "org.springframework.boot",
            "org.springframework.web",
            "org.springframework.stereotype",
            "org.springframework.web.bind",
            "org.springframework.context",
            "org.springframework.beans",
            "org.springframework.transaction",
            "org.springframework.data",
            "org.springframework.security",
        ]

        # SpringBoot 配置文件
        springboot_config_files = [
            "application.yml",
            "application.properties",
            "application-",
            "bootstrap.yml",
            "bootstrap.properties",
        ]

        # 统计特征数量
        springboot_score = 0

        for annotation in springboot_strong:
            if annotation in content_lower:
                springboot_score += 10

        for package in springboot_packages:
            if package in content_lower:
                springboot_score += 5

        for config in springboot_config_files:
            if config in content_lower:
                springboot_score += 3

        # 阈值：至少 15 分才算 SpringBoot 项目
        is_springboot = springboot_score >= 15

        if is_springboot:
            logger.info(f"检测到SpringBoot项目 (分数: {springboot_score})")
        else:
            logger.info(f"不是SpringBoot项目 (分数: {springboot_score})")

        return is_springboot

    def detect_from_changes(self, changes_data: list) -> str:
        """
        从 changes 数据列表中检测编程语言

        Args:
            changes_data: 变更数据列表

        Returns:
            检测到的语言标识
        """
        if not changes_data:
            return "default"

        language_counts = {}
        vue_details = []

        for change in changes_data:
            if not isinstance(change, dict):
                continue

            # 获取文件路径
            file_path = change.get("new_path") or change.get("old_path") or ""
            if not file_path:
                continue

            # 获取文件扩展名
            ext = os.path.splitext(file_path)[1].lower()
            if ext in self.file_extensions:
                lang = self.file_extensions[ext]
                if ext == ".vue":
                    # 对于 Vue 文件，尝试获取 diff 内容来检测版本
                    diff_content = change.get("diff", "")
                    vue_info = self._detect_vue_version_and_script_type(diff_content)
                    vue_info["file"] = file_path
                    vue_details.append(vue_info)
                    logger.info(
                        f"从 changes 检测到Vue文件: {file_path}, 版本: {vue_info['version']}, 脚本类型: {vue_info['script_type']}"
                    )
                else:
                    language_counts[lang] = language_counts.get(lang, 0) + 1
                    logger.info(f"从 changes 检测到文件: {file_path}, 语言: {lang}")

        # 如果检测到 Vue 文件，统计最常见组合
        if vue_details:
            vue_combinations = {}
            for detail in vue_details:
                combo = f"vue_{detail['version']}_{detail['script_type']}"
                vue_combinations[combo] = vue_combinations.get(combo, 0) + 1

            most_common = max(vue_combinations, key=vue_combinations.get)
            logger.info(f"从 changes 检测到Vue文件组合统计: {vue_combinations}, 选择: {most_common}")
            return most_common

        # 返回出现最多的语言
        if language_counts:
            primary_language = max(language_counts, key=language_counts.get)
            logger.info(f"从 changes 检测到主要编程语言: {primary_language}")
            return primary_language

        logger.info("从 changes 未检测到特定编程语言，使用通用审查提示词")
        return "default"


# 全局单例
_global_detector = None


def get_language_detector() -> LanguageDetector:
    """获取全局语言检测器实例"""
    global _global_detector
    if _global_detector is None:
        _global_detector = LanguageDetector()
    return _global_detector
