import abc
import os
import re
from typing import Any

import yaml
from jinja2 import Template

from src.database.factory import DatabaseFactory
from src.entity.issue_entity import IssueEntity
from src.llm.factory import Factory
from src.utils.issue_classifier import IssueClassifier
from src.utils.language_detector import get_language_detector
from src.utils.log import logger
from src.utils.review_cache import get_review_cache
from src.utils.token_util import count_tokens, truncate_text_by_tokens


class BaseReviewer(abc.ABC):
    """代码审查基类"""

    def __init__(self, prompt_key: str):
        self.client = Factory().getClient()
        self.prompts = self._load_prompts(prompt_key, os.getenv("REVIEW_STYLE", "professional"))

        # Phase 1: 新增 - 初始化分类器和数据库
        try:
            self.classifier = IssueClassifier()
            self.db = DatabaseFactory.create_database()
            logger.info("✅ 分类器和数据库初始化成功")
        except Exception as e:
            logger.warning(f"⚠️ 分类器初始化失败: {e}")
            self.classifier = None
            self.db = None

        # Phase 2: 新增 - 初始化缓存系统
        try:
            self.cache = get_review_cache()
            logger.info("✅ 缓存系统初始化成功")
        except Exception as e:
            logger.warning(f"⚠️ 缓存系统初始化失败: {e}")
            self.cache = None

    def _load_prompts(self, prompt_key: str, style="professional") -> dict[str, Any]:
        """加载提示词配置"""
        prompt_templates_file = "config/prompt_templates.yml"
        try:
            # 在打开 YAML 文件时显式指定编码为 UTF-8，避免使用系统默认的 GBK 编码。
            with open(prompt_templates_file, encoding="utf-8") as file:
                prompts = yaml.safe_load(file).get(prompt_key, {})

                # 使用Jinja2渲染模板
                def render_template(template_str: str) -> str:
                    return Template(template_str).render(style=style)

                system_prompt = render_template(prompts["system_prompt"])
                user_prompt = render_template(prompts["user_prompt"])

                return {
                    "system_message": {"role": "system", "content": system_prompt},
                    "user_message": {"role": "user", "content": user_prompt},
                }
        except (FileNotFoundError, KeyError, yaml.YAMLError) as e:
            logger.error(f"加载提示词配置失败: {e}")
            raise Exception(f"提示词配置加载失败: {e}")

    def call_llm(self, messages: list[dict[str, Any]]) -> str:
        """调用 LLM 进行代码审核"""
        logger.info(f"向 AI 发送代码 Review 请求, messages: {messages}")
        review_result = self.client.completions(messages=messages)
        logger.info(f"收到 AI 返回结果: {review_result}")

        # Phase 1: 新增 - 自动分类和存储（返回原始结果保持向后兼容）
        self._classify_and_store_background(review_result)

        return review_result

    def _classify_and_store_background(self, raw_review: str) -> None:
        """
        分类并存储审查结果（后台处理，不影响主流程）

        Args:
            raw_review: 原始审查文本
        """
        if not self.classifier or not self.db:
            logger.debug("分类器或数据库未初始化，跳过分类存储")
            return

        try:
            # 尝试从审查结果中提取文件路径
            import re

            file_match = re.search(r'[`"\'/]([/\w\-_.]+\.\w+)', raw_review[:500])
            file_path = file_match.group(1) if file_match else ""

            # 分类问题
            issues = self.classifier.classify(raw_review, file_path)

            if issues:
                logger.info(f"✅ 分类成功: 识别到 {len(issues)} 个问题")

                # 注意: 这里无法获取review_log_id，实际集成时需要从外部传入
                # 当前版本仅记录日志，不实际存储
                # 后续在Webhook等具体场景中会传入review_log_id进行存储
                logger.debug(f"分类结果: {issues[:2]}")  # 只记录前2个避免日志过长

        except Exception as e:
            logger.error(f"❌ 分类存储失败: {e}")

    def classify_and_store(self, raw_review: str, file_path: str, review_log_id: int | None = None) -> list[dict[str, Any]]:
        """
        分类并存储审查结果（供外部调用的公共方法）

        Args:
            raw_review: 原始审查文本
            file_path: 文件路径
            review_log_id: 审查记录ID（用于数据库存储）

        Returns:
            分类后的问题列表
        """
        if not self.classifier:
            logger.warning("分类器未初始化")
            return []

        try:
            # 分类问题
            issues = self.classifier.classify(raw_review, file_path)

            # 如果有review_log_id，存储到数据库
            if review_log_id and self.db and issues:
                entities = []
                for issue_data in issues:
                    entity = IssueEntity(
                        review_log_id=review_log_id,
                        issue_type=issue_data.get("issue_type", "best_practice"),
                        severity=issue_data.get("severity", "info"),
                        rule_id=issue_data.get("rule_id"),
                        title=issue_data.get("title", "代码审查建议"),
                        description=issue_data.get("description"),
                        file_path=issue_data.get("file_path") or file_path,
                        line_number=issue_data.get("line_number"),
                        suggestion=issue_data.get("suggestion"),
                        confidence=issue_data.get("confidence"),
                    )
                    entities.append(entity)

                # 批量存储
                self.db.insert_review_issues(entities)
                logger.info(f"✅ 已存储 {len(entities)} 个分类问题到数据库")

            return issues

        except Exception as e:
            logger.error(f"❌ 分类存储失败: {e}")
            return []

    @abc.abstractmethod
    def review_code(self, *args, **kwargs) -> str:
        """抽象方法，子类必须实现"""
        pass


class CodeReviewer(BaseReviewer):
    """代码 Diff 级别的审查"""

    def __init__(self):
        # 调用父类初始化以设置 classifier 和 db
        super().__init__(prompt_key="code_review_prompt")
        # 重新设置 client（父类也会设置，但这里需要保持兼容性）
        self.client = Factory().getClient()
        # 初始化语言检测器
        self.language_detector = get_language_detector()
        # 语言到提示词映射
        self.language_prompts = {
            # 基础语言
            "python": "python_review_prompt",
            "javascript": "javascript_review_prompt",
            "typescript": "javascript_review_prompt",
            "java": "java_review_prompt",
            "springboot": "springboot_review_prompt",  # SpringBoot
            "go": "go_review_prompt",
            "php": "php_review_prompt",
            "cpp": "cpp_review_prompt",
            "c": "cpp_review_prompt",
            "js": "javascript_review_prompt",
            "ts": "javascript_review_prompt",
            "py": "python_review_prompt",
            # Vue 组合
            "vue_vue2_js": "vue2_review_prompt",
            "vue_vue2_ts": "vue2_typescript_review_prompt",
            "vue_vue3_js": "vue3_review_prompt",
            "vue_vue3_ts": "vue3_typescript_review_prompt",
        }

    def _map_project_config_to_prompt_key(self, project_config: dict[str, Any] | None) -> str | None:
        """
        将项目配置（语言和框架）映射到提示词 key

        支持多语言和多框架配置，优先级匹配：
        1. 特殊组合：Java + Spring Boot
        2. Vue组合：Vue2/Vue3 + TypeScript/JavaScript
        3. 单语言映射

        Args:
            project_config: 项目配置，包含 language (JSON数组) 和 architecture (JSON数组)

        Returns:
            str | None: 提示词 key，如果无法映射则返回 None
        """
        if not project_config:
            return None

        import json

        # 解析语言列表（支持JSON数组或逗号分隔字符串）
        languages_str = project_config.get("language", "")
        if isinstance(languages_str, str):
            try:
                languages = json.loads(languages_str) if languages_str else []
            except (json.JSONDecodeError, ValueError):
                languages = [s.strip().lower() for s in languages_str.split(",") if s.strip()]
        else:
            languages = languages_str if languages_str else []

        # 解析框架列表（支持JSON数组或逗号分隔字符串）
        frameworks_str = project_config.get("architecture", "")
        if isinstance(frameworks_str, str):
            try:
                frameworks = json.loads(frameworks_str) if frameworks_str else []
            except (json.JSONDecodeError, ValueError):
                frameworks = [s.strip().lower() for s in frameworks_str.split(",") if s.strip()]
        else:
            frameworks = frameworks_str if frameworks_str else []

        if not languages and not frameworks:
            return None

        logger.info(f"项目配置 - 语言: {languages}, 框架: {frameworks}")

        # 转换为小写以便匹配
        languages_lower = [lang.lower() for lang in languages]
        frameworks_lower = [fw.lower() for fw in frameworks]

        # 1. 优先检查特殊组合：Java + Spring Boot
        if "java" in languages_lower and any("spring boot" in fw for fw in frameworks_lower):
            logger.info("✅ 使用项目配置: Java + Spring Boot")
            return "springboot"

        # 2. 检查 Vue 组合（框架中有 Vue2 或 Vue3）
        vue_version = None
        if "vue2" in frameworks_lower:
            vue_version = "vue2"
        elif "vue3" in frameworks_lower:
            vue_version = "vue3"
        elif "vue2" in languages_lower:
            vue_version = "vue2"
        elif "vue3" in languages_lower:
            vue_version = "vue3"

        if vue_version:
            # 检查脚本类型（TypeScript 或 JavaScript）
            if any("typescript" in fw or "ts" in fw for fw in frameworks_lower):
                script_type = "ts"
            elif any("javascript" in fw or "js" in fw for fw in frameworks_lower):
                script_type = "js"
            elif "typescript" in languages_lower:
                script_type = "ts"
            elif "javascript" in languages_lower:
                script_type = "js"
            else:
                # 默认使用 js
                script_type = "js"

            prompt_key = f"vue_{vue_version}_{script_type}"
            logger.info(f"✅ 使用项目配置: {prompt_key}")
            return prompt_key

        # 3. 其他语言映射（按优先级排序）
        language_priority = [
            "java",
            "python",
            "javascript",
            "typescript",
            "go",
            "rust",
            "cpp",
            "c",
            "php",
            "ruby",
            "swift",
            "kotlin",
            "scala",
            "dart",
            "c#",
        ]
        language_mapping = {
            "python": "python",
            "javascript": "javascript",
            "typescript": "javascript",
            "java": "java",
            "go": "go",
            "rust": "rust",
            "php": "php",
            "cpp": "cpp",
            "c": "c",
            "ruby": "ruby",
            "swift": "swift",
            "kotlin": "kotlin",
            "scala": "scala",
            "dart": "dart",
            "c#": "cpp",
        }

        # 按优先级查找第一个匹配的语言
        for lang in language_priority:
            if lang in languages_lower:
                prompt_key = language_mapping.get(lang)
                if prompt_key:
                    logger.info(f"✅ 使用项目配置语言: {prompt_key}")
                    return prompt_key

        logger.info("项目配置无法映射到特定提示词，将使用自动检测")
        return None

    def _detect_language_from_diff(self, diffs_text: str) -> str:
        """从diff文本中检测主要编程语言，支持区分 Vue2/Vue3 和 JS/TS"""
        # 文件扩展名到语言的映射
        file_extensions = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".vue": "vue",  # 会在后续进一步判断 vue2/vue3 和 js/ts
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

        # 统计各种语言的文件数量
        language_counts = {}
        vue_details = []  # 存储Vue文件的详细信息 {'file': str, 'version': 'vue2'|'vue3', 'script_type': 'js'|'ts'}

        # 尝试多种文件路径模式
        file_patterns = [
            r"^\+\+\+ b/(.+)$",  # Git diff格式: +++ b/file.vue
            r"^\+\+\+ (.+)$",  # 简化格式: +++ file.vue
            r"^--- a/(.+)$",  # Git diff格式: --- a/file.vue
            r"^--- (.+)$",  # 简化格式: --- file.vue
            r"^diff --git a/(.+) b/(.+)$",  # Git diff格式: diff --git a/file.vue b/file.vue
        ]

        # 用于检测Vue版本和脚本类型的内容累加器
        vue_file_content = ""
        current_vue_file = None

        for line in diffs_text.split("\n"):
            # 尝试所有文件路径模式
            file_path = None
            for pattern in file_patterns:
                match = re.search(pattern, line)
                if match:
                    if pattern == r"^diff --git a/(.+) b/(.+)$":
                        # 对于diff --git格式，取第一个文件路径
                        file_path = match.group(1)
                    else:
                        file_path = match.group(1)
                    break

            if file_path:
                # 获取文件扩展名
                ext = os.path.splitext(file_path)[1].lower()
                if ext in file_extensions:
                    lang = file_extensions[ext]
                    if ext == ".vue":
                        # 对于Vue文件，记录当前文件，准备收集内容
                        current_vue_file = file_path
                        vue_file_content = ""
                    else:
                        language_counts[lang] = language_counts.get(lang, 0) + 1
                        logger.info(f"检测到文件: {file_path}, 扩展名: {ext}, 语言: {lang}")

            # 如果正在处理Vue文件，累加内容用于版本和脚本类型检测
            if current_vue_file:
                vue_file_content += line + "\n"
                # 如果文件已结束（遇到新的diff头或文件结束标记），进行Vue版本检测
                if line.startswith("diff --git") or (line.startswith("@@") and "vue_file_content" in locals()):
                    # 检测Vue版本和脚本类型
                    vue_info = self.language_detector._detect_vue_version_and_script_type(vue_file_content)
                    vue_info["file"] = current_vue_file
                    vue_details.append(vue_info)
                    logger.info(
                        f"检测到Vue文件: {current_vue_file}, 版本: {vue_info['version']}, 脚本类型: {vue_info['script_type']}"
                    )
                    current_vue_file = None
                    vue_file_content = ""

        # 处理最后一个Vue文件（如果没有遇到新的diff头）
        if current_vue_file and vue_file_content:
            vue_info = self._detect_vue_version_and_script_type(vue_file_content)
            vue_info["file"] = current_vue_file
            vue_details.append(vue_info)
            logger.info(
                f"检测到Vue文件: {current_vue_file}, 版本: {vue_info['version']}, 脚本类型: {vue_info['script_type']}"
            )

        # 如果检测到Vue文件，统计最常见组合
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
            # 检查是否包含Vue相关的内容
            if any(
                indicator in diffs_text.lower() for indicator in ["<template>", "<script>", "<style>", "vue", ".vue"]
            ):
                # 从内容中检测Vue版本
                vue_info = self._detect_vue_version_and_script_type(diffs_text)
                combo = f"vue_{vue_info['version']}_{vue_info['script_type']}"
                language_counts[combo] = 1
                logger.info(f"通过内容检测到Vue文件: {combo}")

            # 检查JavaScript特征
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

            # 检查Python特征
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

        # 返回出现最多的语言，如果没有检测到则返回默认
        if language_counts:
            primary_language = max(language_counts, key=language_counts.get)
            logger.info(f"检测到主要编程语言: {primary_language}")

            # 对于Java代码，进一步检测是否为SpringBoot
            if primary_language == "java" and self.language_detector._is_springboot_project(diffs_text):
                logger.info("检测到SpringBoot项目，使用SpringBoot专用审查")
                return "springboot"

            return primary_language

        logger.info("未检测到特定编程语言，使用通用审查提示词")
        return "default"

    def _detect_vue_version_and_script_type(self, content: str) -> dict:
        """
        检测Vue代码的版本（Vue2/Vue3）和脚本类型（JS/TS）

        检测策略：
        1. 强特征优先级高于弱特征
        2. 先检查明确的API，再检查模糊的特征
        3. TypeScript检测更严格，避免误判

        Returns:
            dict: {'version': 'vue2'|'vue3', 'script_type': 'js'|'ts'}
        """
        content_lower = content.lower()

        # ============== 第一步：检测脚本类型（JS vs TS）=============
        # 强TypeScript特征（权重高）
        ts_strong_indicators = [
            'lang="ts"',
            'lang="typescript"',
            "lang='ts'",
            "lang='typescript'",
            '<script setup lang="ts">',
            '<script lang="ts">',
            '<script lang="typescript">',
        ]

        # 中等TypeScript特征
        ts_medium_indicators = [
            "interface ",
            "type ",
            "enum ",
            "implements ",
            "extends ",  # 类继承时可能有泛型
            ": import(",  # 类型导入
            ": require(",  # 类型导入
        ]

        # 泛型语法特征
        ts_generic_indicators = [
            "<",  # 配合>使用
            "function<",
            "class<",
            "<T>",
            "<T extends",
            "<T =",
        ]

        has_typescript = False
        ts_score = 0

        # 检查强特征（直接命中）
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

            # 检查泛型特征（需要配合其他证据）
            for indicator in ts_generic_indicators:
                if indicator in content:
                    ts_score += 1

            # 需要至少3分才算TypeScript
            if ts_score >= 3:
                has_typescript = True

        script_type = "ts" if has_typescript else "js"

        # ============== 第二步：检测Vue版本 ==============
        # 强Vue3特征（优先级最高，权重=10）
        vue3_strong = [
            "<script setup>",  # Vue3 setup语法糖
            "defineprops(",
            "defineemits(",
            "defineexpose(",
            "definemodel(",
            "<script setup lang=",  # TypeScript setup
            "createrapp",  # Vue3创建方式
            "vue.createapp",
            "<teleport>",  # Vue3组件
            "<suspense>",
        ]

        # 中等Vue3特征（优先级中等，权重=5）
        vue3_medium = [
            "watcheffect(",  # Vue3独有
            "onmounted(",
            "onunmounted(",
            "onbeforemount(",
            "onbeforeunmount(",
            "onupdated(",
            "onbeforeupdate(",
            "usestore(",
            "createpinia",
            "composition api",
            "v-model:",  # Vue3参数语法
            "emits:",  # Vue3 emits选项
        ]

        # 弱Vue3特征（优先级低，权重=2，Vue2可能也有）
        vue3_weak = [
            "ref(",
            "reactive(",
            "computed(",
            "watch(",
            "setup(",
        ]

        # 强Vue2特征（优先级最高，权重=10）
        vue2_strong = [
            "new vue(",  # Vue2创建方式
            "vue.component(",
            "vue.mixin(",
            "vue.filter(",
            "@component",  # 类组件装饰器
            "@prop",
            "@watch",
            "@vue/component",
        ]

        # 中等Vue2特征（优先级中等，权重=5）
        vue2_medium = [
            "beforecreate:",  # Vue2生命周期
            "beforedestroy:",
            "destroyed:",
            "$on(",  # Vue2事件总线
            "$once(",
            "$off(",
            "vue.set(",
            "vue.delete(",
            "filters:",  # Vue2过滤器
            ".sync",  # Vue2 .sync修饰符
            "slot-scope",  # Vue2作用域插槽
        ]

        # 弱Vue2特征（优先级低，权重=2）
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

        # 统计强特征
        for indicator in vue3_strong:
            count = content_lower.count(indicator.lower())
            vue3_score += count * 10

        for indicator in vue2_strong:
            count = content_lower.count(indicator.lower())
            vue2_score += count * 10

        # 统计中等特征
        for indicator in vue3_medium:
            count = content_lower.count(indicator.lower())
            vue3_score += count * 5

        for indicator in vue2_medium:
            count = content_lower.count(indicator.lower())
            vue2_score += count * 5

        # 统计弱特征
        for indicator in vue3_weak:
            count = content_lower.count(indicator.lower())
            vue3_score += count * 2

        for indicator in vue2_weak:
            count = content_lower.count(indicator.lower())
            vue2_score += count * 2

        # 判断Vue版本（考虑分数差异）
        score_diff = abs(vue3_score - vue2_score)
        threshold = 5  # 分数差异阈值

        if vue3_score > vue2_score and score_diff > threshold:
            version = "vue3"
        elif vue2_score > vue3_score and score_diff > threshold:
            version = "vue2"
        else:
            # 如果分数接近或相等，检查强特征
            has_vue3_strong = any(ind in content_lower for ind in vue3_strong)
            has_vue2_strong = any(ind in content_lower for ind in vue2_strong)

            if has_vue3_strong and not has_vue2_strong:
                version = "vue3"
            elif has_vue2_strong and not has_vue3_strong:
                version = "vue2"
            else:
                # 确实无法判断，默认为Vue2（保守策略）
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
        检测Java代码是否为SpringBoot项目

        检测策略：
        1. 检查SpringBoot核心注解
        2. 检查SpringBoot特有包名
        3. 检查SpringBoot配置文件

        Args:
            content: 代码差异内容

        Returns:
            bool: 是否为SpringBoot项目
        """
        content_lower = content.lower()

        # 强SpringBoot特征（权重高）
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

        # SpringBoot核心包名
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

        # SpringBoot配置文件
        springboot_config_files = [
            "application.yml",
            "application.properties",
            "application-",
            "bootstrap.yml",
            "bootstrap.properties",
        ]

        # 统计特征数量
        springboot_score = 0

        # 检查注解
        for annotation in springboot_strong:
            if annotation in content_lower:
                springboot_score += 10

        # 检查包名
        for package in springboot_packages:
            if package in content_lower:
                springboot_score += 5

        # 检查配置文件
        for config in springboot_config_files:
            if config in content_lower:
                springboot_score += 3

        # 阈值：至少15分才算SpringBoot项目
        # （至少1个注解 + 其他特征）
        is_springboot = springboot_score >= 15

        if is_springboot:
            logger.info(f"检测到SpringBoot项目 (分数: {springboot_score})")
        else:
            logger.info(f"不是SpringBoot项目 (分数: {springboot_score})")

        return is_springboot

    def _get_appropriate_prompt(self, diffs_text: str) -> str:
        """根据代码内容选择合适的提示词"""
        detected_lang = self.language_detector.detect_from_diff(diffs_text)
        prompt_key = self.language_prompts.get(detected_lang, "code_review_prompt")

        # 添加详细的调试日志
        logger.info(f"语言检测结果: {detected_lang}")
        logger.info(f"语言映射: {detected_lang} -> {prompt_key}")
        logger.info(f"可用的语言映射: {self.language_prompts}")

        return prompt_key

    def _load_language_specific_prompts(self, prompt_key: str, style="professional") -> dict[str, Any]:
        """加载语言特定的提示词配置"""
        prompt_templates_file = "config/prompt_templates.yml"
        try:
            with open(prompt_templates_file, encoding="utf-8") as file:
                prompts = yaml.safe_load(file).get(prompt_key, {})

                def render_template(template_str: str) -> str:
                    return Template(template_str).render(style=style)

                system_prompt = render_template(prompts["system_prompt"])
                user_prompt = render_template(prompts["user_prompt"])

                return {
                    "system_message": {"role": "system", "content": system_prompt},
                    "user_message": {"role": "user", "content": user_prompt},
                }
        except (FileNotFoundError, KeyError, yaml.YAMLError) as e:
            logger.error(f"加载语言特定提示词配置失败: {e}")
            # 如果加载失败，回退到通用提示词
            return self._load_fallback_prompts(style)

    def _load_fallback_prompts(self, style="professional") -> dict[str, Any]:
        """加载通用提示词作为回退"""
        prompt_templates_file = "config/prompt_templates.yml"
        try:
            with open(prompt_templates_file, encoding="utf-8") as file:
                prompts = yaml.safe_load(file).get("code_review_prompt", {})

                def render_template(template_str: str) -> str:
                    return Template(template_str).render(style=style)

                system_prompt = render_template(prompts["system_prompt"])
                user_prompt = render_template(prompts["user_prompt"])

                return {
                    "system_message": {"role": "system", "content": system_prompt},
                    "user_message": {"role": "user", "content": user_prompt},
                }
        except (FileNotFoundError, KeyError, yaml.YAMLError) as e:
            logger.error(f"加载通用提示词配置失败: {e}")
            raise Exception(f"提示词配置加载失败: {e}")

    def _convert_changes_to_diff_format(self, changes: list) -> str:
        """将changes列表转换为标准的diff格式"""
        if not changes:
            return ""

        diff_content = []
        for change in changes:
            # 处理不同的change格式
            if isinstance(change, dict):
                # GitLab API返回的格式
                if "diff" in change:
                    diff_text = change["diff"]
                    # 如果diff不包含文件路径信息，但有new_path，则添加标准diff头
                    if not diff_text.startswith("diff --git") and "new_path" in change:
                        diff_text = f"diff --git a/{change['new_path']} b/{change['new_path']}\nindex 0000000..0000000 100644\n--- a/{change['new_path']}\n+++ b/{change['new_path']}\n{diff_text}"
                    diff_content.append(diff_text)
                elif "new_path" in change and "old_path" in change:
                    # 构建简单的diff格式
                    diff_content.append(f"diff --git a/{change['old_path']} b/{change['new_path']}")
                    if "new_file" in change and change["new_file"]:
                        diff_content.append("new file mode 100644")
                    elif "deleted_file" in change and change["deleted_file"]:
                        diff_content.append("deleted file mode 100644")
                    diff_content.append(f"--- a/{change['old_path']}")
                    diff_content.append(f"+++ b/{change['new_path']}")
                    if "diff" in change:
                        diff_content.append(change["diff"])
            elif isinstance(change, str):
                # 如果已经是字符串格式，直接添加
                diff_content.append(change)

        return "\n".join(diff_content)

    def review_and_strip_code(
        self, changes_text: str, commits_text: str = "", changes_data: list = None, project_config: dict = None
    ) -> str:
        """
        Review判断changes_text超出取前REVIEW_MAX_TOKENS个token，超出则截断changes_text，
        调用review_code方法，返回review_result，如果review_result是markdown格式，则去掉头尾的```
        :param changes_text: 可以是字符串或列表格式的changes
        :param commits_text:
        :param changes_data: 原始的changes数据，用于语言检测
        :param project_config: 项目配置，包含 language 和 architecture
        :return:
        """
        # 保存原始的changes数据用于语言检测
        original_changes_data = changes_data

        # 如果changes_text是列表格式，转换为diff格式
        if isinstance(changes_text, list):
            changes_text = self._convert_changes_to_diff_format(changes_text)
        elif hasattr(changes_text, "__iter__") and not isinstance(changes_text, str):
            # 处理其他可迭代对象
            changes_text = self._convert_changes_to_diff_format(list(changes_text))

        # 如果changes为空,打印日志
        if not changes_text:
            logger.info("代码为空, diffs_text = %", str(changes_text))
            return "代码为空"

        # 在截断之前先进行语言检测，确保能正确识别文件类型
        detected_language = self.language_detector.detect_from_diff(changes_text)
        logger.info(f"在截断前检测到的语言: {detected_language}")

        # 如果从diff中检测失败，尝试从changes数据中检测
        if detected_language == "default" and original_changes_data:
            logger.info("从diff中检测语言失败，尝试从changes数据中检测")
            detected_language = self.language_detector.detect_from_changes(original_changes_data)
            logger.info(f"从changes数据中检测到的语言: {detected_language}")

        # 如果超长，取前REVIEW_MAX_TOKENS个token
        review_max_tokens = int(os.getenv("REVIEW_MAX_TOKENS", 10000))

        # 计算tokens数量，如果超过REVIEW_MAX_TOKENS，截断changes_text
        tokens_count = count_tokens(changes_text)
        if tokens_count > review_max_tokens:
            logger.info(f"代码过长，从 {tokens_count} tokens 截断到 {review_max_tokens} tokens")
            changes_text = truncate_text_by_tokens(changes_text, review_max_tokens)
            # 截断后再次检测语言，以防截断破坏了文件路径信息
            truncated_language = self.language_detector.detect_from_diff(changes_text)
            logger.info(f"截断后检测到的语言: {truncated_language}")
            # 如果截断后检测不到语言，使用截断前的检测结果
            if truncated_language == "default" and detected_language != "default":
                logger.info(f"截断后语言检测失败，使用截断前的检测结果: {detected_language}")
                final_language = detected_language
            else:
                final_language = truncated_language
        else:
            final_language = detected_language

        review_result = self.review_code(
            changes_text, commits_text, final_language, original_changes_data, project_config
        ).strip()
        if review_result.startswith("```markdown") and review_result.endswith("```"):
            return review_result[11:-3].strip()
        return review_result

    def review_code(
        self,
        diffs_text: str,
        commits_text: str = "",
        pre_detected_language: str = None,
        changes_data: list = None,
        project_config: dict = None,
    ) -> str:
        """
        Review 代码并返回结果

        Args:
            diffs_text: 代码差异文本
            commits_text: 提交信息文本
            pre_detected_language: 预先检测到的语言（已弃用，建议使用 project_config）
            changes_data: 变更数据列表
            project_config: 项目配置，包含 language、architecture 和自定义提示词信息

        优先级：
            1. 项目自定义提示词
            2. 项目配置（language + architecture）匹配
            3. 预检测语言
            4. 自动检测语言
        """
        # 【优先级 1】检查项目自定义提示词
        if project_config and project_config.get("use_custom_prompt"):
            custom_system = project_config.get("custom_system_prompt", "").strip()
            custom_user = project_config.get("custom_user_prompt", "").strip()

            if custom_system or custom_user:
                logger.info("✅ 使用项目自定义提示词")
                style = os.getenv("REVIEW_STYLE", "professional")

                # System prompt：优先使用自定义，否则使用通用模板
                system_prompt = custom_system or self._load_fallback_prompts(style)["system_message"]["content"]

                # User prompt：优先使用自定义，否则使用通用模板
                if custom_user:
                    try:
                        user_prompt = custom_user.format(diffs_text=diffs_text, commits_text=commits_text)
                    except KeyError as e:
                        logger.warning(f"自定义 user_prompt 缺少变量 {e}，使用通用模板")
                        user_prompt = self._load_fallback_prompts(style)["user_message"]["content"].format(
                            diffs_text=diffs_text, commits_text=commits_text
                        )
                else:
                    user_prompt = self._load_fallback_prompts(style)["user_message"]["content"].format(
                        diffs_text=diffs_text, commits_text=commits_text
                    )

                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ]
                return self.call_llm(messages)

        # 【优先级 2-4】智能选择提示词 - 项目配置 > 预检测语言 > 自动检测
        detected_lang = None

        # 1. 优先使用项目配置
        if project_config:
            detected_lang = self._map_project_config_to_prompt_key(project_config)
            if detected_lang:
                logger.info(f"✅ 使用项目配置选择的提示词: {detected_lang}")

        # 2. 如果项目配置无效，使用预检测语言
        if not detected_lang and pre_detected_language and pre_detected_language != "default":
            detected_lang = pre_detected_language
            logger.info(f"使用预先检测到的语言: {detected_lang}")

        # 3. 如果都没有，自动检测
        if not detected_lang:
            detected_lang = self.language_detector.detect_from_diff(diffs_text)
            logger.info(f"自动检测到的语言: {detected_lang}")

            # 如果从diff中检测失败，尝试从changes数据中检测
            if detected_lang == "default" and changes_data:
                logger.info("从diff中检测语言失败，尝试从changes数据中检测")
                detected_lang = self.language_detector.detect_from_changes(changes_data)
                logger.info(f"从changes数据中检测到的语言: {detected_lang}")

        prompt_key = self.language_prompts.get(detected_lang, "code_review_prompt")
        style = os.getenv("REVIEW_STYLE", "professional")

        logger.info(f"检测到的语言对应的提示词: {prompt_key}")
        logger.info(f"当前审查风格: {style}")
        logger.info(f"可用的语言提示词映射: {self.language_prompts}")

        # 缓存检查：使用 diffs_text 和 prompt_key 生成缓存键
        if self.cache:
            try:
                cached_result = self.cache.get("", diffs_text, prompt_key)
                if cached_result:
                    logger.info(f"✅ 缓存命中，跳过 LLM 调用")
                    return cached_result
            except Exception as e:
                logger.warning(f"缓存读取失败: {e}")

        # 加载对应的提示词
        if prompt_key != "code_review_prompt":
            logger.info(f"使用语言特定提示词: {prompt_key}")
            try:
                prompts = self._load_language_specific_prompts(prompt_key, style)
                logger.info(f"成功加载语言特定提示词: {prompt_key}")
            except Exception as e:
                logger.error(f"加载语言特定提示词失败: {e}, 回退到通用提示词")
                prompts = self._load_fallback_prompts(style)
        else:
            logger.info("使用通用提示词: code_review_prompt")
            prompts = self._load_fallback_prompts(style)

        # 记录实际使用的提示词内容（前100个字符）
        system_content = prompts["system_message"]["content"]
        logger.info(f"实际使用的system prompt前100字符: {system_content[:100]}...")

        messages = [
            prompts["system_message"],
            {
                "role": "user",
                "content": prompts["user_message"]["content"].format(diffs_text=diffs_text, commits_text=commits_text),
            },
        ]
        result = self.call_llm(messages)

        # 缓存存储：将结果存入缓存
        if self.cache and result:
            try:
                self.cache.set("", diffs_text, result, prompt_key)
                logger.info(f"✅ 结果已存储到缓存")
            except Exception as e:
                logger.warning(f"缓存存储失败: {e}")

        return result

    def _detect_language_from_changes(self, changes_data: list) -> str:
        """从changes数据中检测主要编程语言"""
        file_extensions = {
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

        language_counts = {}

        for change in changes_data:
            if isinstance(change, dict):
                # 尝试从new_path获取文件路径
                file_path = change.get("new_path") or change.get("old_path")
                if file_path:
                    ext = os.path.splitext(file_path)[1].lower()
                    if ext in file_extensions:
                        lang = file_extensions[ext]
                        language_counts[lang] = language_counts.get(lang, 0) + 1
                        logger.info(f"从changes数据检测到文件: {file_path}, 扩展名: {ext}, 语言: {lang}")

        if language_counts:
            primary_language = max(language_counts, key=language_counts.get)
            logger.info(f"从changes数据检测到主要编程语言: {primary_language}")
            return primary_language

        logger.info("从changes数据中未检测到特定编程语言")
        return "default"

    @staticmethod
    def parse_review_score(review_text: str) -> int:
        """解析 AI 返回的 Review 结果，返回评分"""
        if not review_text:
            return 0
        match = re.search(r"总分[:：]\s*(\d+)分?", review_text)
        return int(match.group(1)) if match else 0
