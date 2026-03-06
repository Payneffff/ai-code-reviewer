"""
代码审查模块

提供代码差异级别的审查功能，支持多语言和自定义规则。
"""

import asyncio
import json
import os
import re
from typing import Any

import yaml
from jinja2 import Template

from src.database.factory import DatabaseFactory
from src.database.unified_impl import IssueEntity
from src.llm.client import get_llm_client
from src.utils.issue_classifier import IssueClassifier
from src.utils.language_detector import get_language_detector
from src.utils.log import logger
from src.utils.token_util import count_tokens, truncate_text_by_tokens

DEFAULT_REVIEW_MAX_TOKENS = 10000
PROMPT_TEMPLATES_FILE = "config/prompt_templates.yml"

# 语言优先级列表（用于语言检测）
LANGUAGE_PRIORITY = [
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


class PromptLoader:
    """提示词加载器"""

    def __init__(self, templates_file: str = PROMPT_TEMPLATES_FILE):
        self.templates_file = templates_file
        self._cache: dict[str, dict] = {}

    def load(
        self,
        prompt_key: str,
        context: dict | None = None,
    ) -> dict[str, Any]:
        """加载并渲染提示词模板"""
        # 如果没有自定义上下文，尝试使用缓存
        if not context:
            cache_key = prompt_key
            if cache_key in self._cache:
                return self._cache[cache_key]

        try:
            with open(self.templates_file, encoding="utf-8") as file:
                prompts = yaml.safe_load(file).get(prompt_key, {})

                # 合并默认上下文和自定义上下文
                render_context = {}
                if context:
                    render_context.update(context)

                system_prompt = self._render_template(prompts.get("system_prompt", ""), render_context)
                user_prompt = self._render_template(prompts.get("user_prompt", ""), render_context)

                result = {
                    "system_message": {"role": "system", "content": system_prompt},
                    "user_message": {"role": "user", "content": user_prompt},
                }

                # 只在没有自定义上下文时缓存
                if not context:
                    cache_key = prompt_key
                    self._cache[cache_key] = result

                return result
        except (FileNotFoundError, KeyError, yaml.YAMLError) as e:
            logger.error(
                "加载提示词配置失败",
                exc_info=True,
                extra={
                    "extra_data": {
                        "prompt_key": prompt_key,
                        "templates_file": self.templates_file,
                        "has_context": context is not None,
                        "error_type": type(e).__name__,
                    }
                },
            )
            raise Exception(f"提示词配置加载失败: {e}") from e

    def _render_template(self, template_str: str, context: dict) -> str:
        """使用 Jinja2 渲染模板"""
        if not template_str:
            return ""
        try:
            return Template(template_str).render(**context)
        except Exception as e:
            logger.warning(f"渲染模板失败: {e}，使用原始模板")
            return template_str

    def load_with_fallback(self, prompt_key: str) -> dict[str, Any]:
        """加载提示词，失败时回退到通用提示词"""
        try:
            return self.load(prompt_key)
        except Exception as e:
            logger.warning(f"加载提示词 {prompt_key} 失败，回退到通用提示词: {e}")
            return self.load("code_review_prompt")

    def get_language_hints(self, language: str) -> str:
        """获取语言补充提示"""
        try:
            with open(self.templates_file, encoding="utf-8") as file:
                hints_dict = yaml.safe_load(file).get("language_hints", {})
                return hints_dict.get(language, "")
        except Exception as e:
            logger.warning(f"加载语言提示失败: {e}")
            return ""


class LanguageMapper:
    """语言配置映射器（用于检测项目使用的语言）"""

    def __init__(self):
        self.language_priority = LANGUAGE_PRIORITY

    def detect_language_from_config(self, project_config: dict[str, Any] | None) -> str | None:
        """从项目配置检测主要语言（用于获取语言提示）"""
        if not project_config:
            return None

        languages, frameworks = self._parse_config_lists(project_config)

        if not languages and not frameworks:
            return None

        logger.debug(f"项目配置 - 语言: {languages}, 框架: {frameworks}")

        languages_lower = [lang.lower() for lang in languages]
        frameworks_lower = [fw.lower() for fw in frameworks]

        # 检查特殊组合
        lang = self._check_special_combinations(languages_lower, frameworks_lower)
        if lang:
            return lang

        # 检查 Vue 组合
        lang = self._check_vue_combinations(languages_lower, frameworks_lower)
        if lang:
            return lang

        # 检查单一语言
        return self._check_single_language(languages_lower)

    def _parse_config_lists(self, config: dict) -> tuple[list, list]:
        """解析配置中的语言和框架列表"""
        import json

        languages_str = config.get("language", "")
        if isinstance(languages_str, str):
            try:
                languages = json.loads(languages_str) if languages_str else []
            except (json.JSONDecodeError, ValueError):
                languages = [s.strip().lower() for s in languages_str.split(",") if s.strip()]
        else:
            languages = languages_str if languages_str else []

        frameworks_str = config.get("architecture", "")
        if isinstance(frameworks_str, str):
            try:
                frameworks = json.loads(frameworks_str) if frameworks_str else []
            except (json.JSONDecodeError, ValueError):
                frameworks = [s.strip().lower() for s in frameworks_str.split(",") if s.strip()]
        else:
            frameworks = frameworks_str if frameworks_str else []

        return languages, frameworks

    def _check_special_combinations(self, languages: list, frameworks: list) -> str | None:
        """检查特殊组合：Java + Spring Boot"""
        if "java" in languages and any("spring boot" in fw for fw in frameworks):
            logger.debug("使用项目配置: Java + Spring Boot")
            return "springboot"  # 匹配 language_hints 中的键
        return None

    def _check_vue_combinations(self, languages: list, frameworks: list) -> str | None:
        """检查 Vue 组合"""
        vue_version = None
        if "vue2" in frameworks:
            vue_version = "vue2"
        elif "vue3" in frameworks:
            vue_version = "vue3"
        elif "vue2" in languages:
            vue_version = "vue2"
        elif "vue3" in languages:
            vue_version = "vue3"

        if not vue_version:
            return None

        logger.debug(f"检测到 Vue 版本: {vue_version}")
        return vue_version  # 返回 vue2 或 vue3，匹配 language_hints 中的键

    def _check_single_language(self, languages: list) -> str | None:
        """检查单一语言"""
        for lang in self.language_priority:
            if lang in languages:
                logger.debug(f"检测到语言: {lang}")
                return lang
        return None

    def get_prompt_key_for_language(self, detected_lang: str) -> str:
        """根据检测到的语言获取提示词 key（现在统一使用通用模板）"""
        # 语言特定提示通过 language_hints 注入，这里始终返回通用模板
        return "code_review_prompt"


class CodeReviewer:
    """代码 Diff 级别的审查"""

    def __init__(self):
        self.client = get_llm_client()
        self.language_detector = get_language_detector()
        self.prompt_loader = PromptLoader()
        self.language_mapper = LanguageMapper()
        self.classifier = self._init_classifier()
        self.db = self._init_database()
        self.rule_service = self._init_rule_service()
        self.false_positive_service = self._init_false_positive_service()
        self.strategy_engine = self._init_strategy_engine()
        self.cache = self._init_cache()

    def _init_classifier(self) -> IssueClassifier | None:
        try:
            classifier = IssueClassifier()
            logger.debug("分类器初始化成功")
            return classifier
        except Exception as e:
            logger.warning(f"分类器初始化失败: {e}")
            return None

    def _init_database(self):
        try:
            # 使用 get_instance 获取已初始化的数据库实例
            db = DatabaseFactory.get_instance()
            logger.debug("数据库初始化成功")
            return db
        except Exception as e:
            logger.warning(f"数据库初始化失败: {e}")
            return None

    def _init_rule_service(self):
        try:
            from src.service.rule_service import RuleService

            service = RuleService()
            logger.debug("规则服务初始化成功")
            return service
        except Exception as e:
            logger.warning(f"规则服务初始化失败: {e}")
            return None

    def _init_strategy_engine(self):
        try:
            from src.service.strategy_engine import StrategyEngine

            engine = StrategyEngine()
            logger.debug("策略引擎初始化成功")
            return engine
        except Exception as e:
            logger.warning(f"策略引擎初始化失败: {e}")
            return None

    def _init_cache(self):
        try:
            from src.utils.cache import ReviewCache

            cache = ReviewCache()
            logger.debug("缓存初始化成功")
            return cache
        except Exception as e:
            logger.warning(f"缓存初始化失败: {e}")
            return None

    def _init_false_positive_service(self):
        """初始化误报规则服务"""
        try:
            from src.service.false_positive_service import FalsePositiveService

            service = FalsePositiveService()
            logger.debug("误报规则服务初始化成功")
            return service
        except Exception as e:
            logger.warning(f"误报规则服务初始化失败: {e}")
            return None

    async def _build_prompt_context(self, project_config: dict | None, project_id: int | None = None) -> dict[str, Any]:
        """
        构建提示词上下文

        Args:
            project_config: 项目配置
            project_id: 项目 ID

        Returns:
            包含项目上下文、语言提示和误报摘要的字典
        """
        context = {
            "language": "Unknown",
            "architecture": "Unknown",
            "false_positive_summary": "无",
        }

        # 1. 从项目配置获取信息
        detected_lang = "Unknown"
        if project_config:
            language = project_config.get("language", "")
            if isinstance(language, str) and language:
                try:
                    languages = json.loads(language)
                    if isinstance(languages, list):
                        context["language"] = ", ".join(languages) if languages else "Unknown"
                        # 转为小写用于查找 language_hints
                        detected_lang = languages[0].lower() if languages else "Unknown"
                    else:
                        context["language"] = str(languages)
                        detected_lang = str(languages).lower()
                except json.JSONDecodeError:
                    # 不是 JSON 格式，直接使用原始值
                    context["language"] = language
                    detected_lang = language.lower()

            architecture = project_config.get("architecture", "")
            if architecture:
                context["architecture"] = architecture

        # 2. 获取语言补充提示
        language_hints = self.prompt_loader.get_language_hints(detected_lang)
        if language_hints:
            context["language_hints"] = language_hints

        # 3. 获取误报摘要
        if self.false_positive_service and project_id:
            try:
                patterns = await self.false_positive_service.get_recent_patterns(project_id, limit=5)
                if patterns:
                    summary_lines = []
                    for p in patterns:
                        line_pattern = p.get("line_pattern", "")
                        file_pattern = p.get("file_pattern", "")
                        summary_lines.append(f"- {line_pattern} (文件模式: {file_pattern})")
                    context["false_positive_summary"] = "\n".join(summary_lines)
            except Exception as e:
                logger.warning(f"获取误报摘要失败: {e}")

        return context

    def review_and_strip_code(
        self,
        changes_text: str,
        commits_text: str = "",
        changes_data: list = None,
        project_config: dict = None,
        prompt_context: dict = None,
    ) -> str:
        """审查代码并去除 markdown 格式标记"""
        if isinstance(changes_text, list):
            changes_text = self._convert_changes_to_diff_format(changes_text)
        elif hasattr(changes_text, "__iter__") and not isinstance(changes_text, str):
            changes_text = self._convert_changes_to_diff_format(list(changes_text))

        if not changes_text:
            logger.debug("代码为空")
            return "代码为空"

        detected_language = self._detect_language(changes_text, changes_data)
        changes_text, final_language = self._truncate_if_needed(changes_text, detected_language)

        review_result = self.review_code(
            changes_text, commits_text, final_language, changes_data, project_config, prompt_context
        ).strip()

        return self._strip_markdown(review_result)

    def _detect_language(self, diffs_text: str, changes_data: list = None) -> str:
        """检测代码语言"""
        detected = self.language_detector.detect_from_diff(diffs_text)
        logger.debug(f"检测到的语言: {detected}")

        if detected == "default" and changes_data:
            detected = self.language_detector.detect_from_changes(changes_data)
            logger.debug(f"从 changes 数据检测到的语言: {detected}")

        return detected

    def _truncate_if_needed(self, diffs_text: str, detected_language: str) -> tuple[str, str]:
        """如果需要则截断文本"""
        max_tokens = int(os.getenv("REVIEW_MAX_TOKENS", DEFAULT_REVIEW_MAX_TOKENS))
        tokens_count = count_tokens(diffs_text)

        if tokens_count <= max_tokens:
            return diffs_text, detected_language

        logger.debug(f"代码过长，从 {tokens_count} tokens 截断到 {max_tokens} tokens")
        truncated_text = truncate_text_by_tokens(diffs_text, max_tokens)

        truncated_language = self.language_detector.detect_from_diff(truncated_text)
        if truncated_language == "default" and detected_language != "default":
            final_language = detected_language
        else:
            final_language = truncated_language

        return truncated_text, final_language

    def _strip_markdown(self, text: str) -> str:
        """去除 markdown 格式标记"""
        if text.startswith("```markdown") and text.endswith("```"):
            return text[11:-3].strip()
        return text

    def review_code(
        self,
        diffs_text: str,
        commits_text: str = "",
        pre_detected_language: str = None,
        changes_data: list = None,
        project_config: dict = None,
        prompt_context: dict = None,
    ) -> str:
        """审查代码并返回结果

        Args:
            diffs_text: 代码差异文本
            commits_text: 提交信息文本
            pre_detected_language: 预先检测到的语言
            changes_data: 变更数据
            project_config: 项目配置
            prompt_context: 提示词上下文（如果提供，则不再查询数据库）
        """
        # 先获取 project_id，确保在函数范围内可用
        project_id = project_config.get("project_id") if project_config else None

        if project_config and project_config.get("use_custom_prompt"):
            return self._review_with_custom_prompt(diffs_text, commits_text, project_config)

        detected_lang = self._determine_language(project_config, pre_detected_language, diffs_text, changes_data)

        prompt_key = self.language_mapper.get_prompt_key_for_language(detected_lang)

        cached_result = self._get_cached_result(diffs_text, prompt_key)
        if cached_result:
            return cached_result

        # 获取项目上下文（包含误报摘要）
        # 如果外部已提供 prompt_context，则直接使用，避免在子线程中查询数据库
        if prompt_context is None:
            prompt_context = {}
            if project_config or project_id:
                try:
                    # 在单独的线程中运行异步代码，避免事件循环冲突
                    import threading

                    result = [{}]
                    exception = [None]

                    def run_in_new_loop():
                        """在新线程中运行异步代码"""
                        new_loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(new_loop)
                        try:
                            result[0] = new_loop.run_until_complete(self._build_prompt_context(project_config, project_id))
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
                        logger.warning("获取提示词上下文超时")

                    if exception[0]:
                        raise exception[0]

                    prompt_context = result[0]

                except Exception as e:
                    logger.warning(f"获取提示词上下文失败: {e}")

        # 使用上下文加载提示词
        prompts = self.prompt_loader.load(prompt_key, context=prompt_context)
        messages = self._build_messages(prompts, diffs_text, commits_text)

        result = self.call_llm(messages, project_id=project_id)

        self._cache_result(diffs_text, result, prompt_key)
        return result

    def _review_with_custom_prompt(self, diffs_text: str, commits_text: str, project_config: dict) -> str:
        """使用自定义提示词审查"""
        logger.debug("使用项目自定义提示词")

        custom_system = project_config.get("custom_system_prompt", "").strip()
        custom_user = project_config.get("custom_user_prompt", "").strip()

        fallback_prompts = self.prompt_loader.load_with_fallback("code_review_prompt")

        system_prompt = custom_system or fallback_prompts["system_message"]["content"]
        user_prompt = self._build_user_prompt(custom_user, fallback_prompts, diffs_text, commits_text)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return self.call_llm(messages)

    def _build_user_prompt(
        self,
        custom_user: str,
        fallback_prompts: dict,
        diffs_text: str,
        commits_text: str,
    ) -> str:
        """构建用户提示词"""
        if custom_user:
            try:
                return custom_user.format(diffs_text=diffs_text, commits_text=commits_text)
            except KeyError as e:
                logger.warning(f"自定义 user_prompt 缺少变量 {e}，使用通用模板")

        return fallback_prompts["user_message"]["content"].format(diffs_text=diffs_text, commits_text=commits_text)

    def _determine_language(
        self,
        project_config: dict | None,
        pre_detected_language: str | None,
        diffs_text: str,
        changes_data: list | None,
    ) -> str:
        """确定使用的语言（用于获取语言提示）"""
        if project_config:
            detected = self.language_mapper.detect_language_from_config(project_config)
            if detected:
                logger.debug(f"从项目配置检测语言: {detected}")
                return detected

        if pre_detected_language and pre_detected_language != "default":
            logger.debug(f"使用预先检测到的语言: {pre_detected_language}")
            return pre_detected_language

        detected = self.language_detector.detect_from_diff(diffs_text)
        if detected == "default" and changes_data:
            detected = self.language_detector.detect_from_changes(changes_data)
            logger.debug(f"从 changes 数据检测到的语言: {detected}")

        return detected

    def _get_cached_result(self, diffs_text: str, prompt_key: str) -> str | None:
        """获取缓存结果"""
        if not self.cache:
            return None
        try:
            cached = self.cache.get("", diffs_text, prompt_key)
            if cached:
                logger.debug("缓存命中，跳过 LLM 调用")
                return cached
        except Exception as e:
            logger.warning(f"缓存读取失败: {e}")
        return None

    def _cache_result(self, diffs_text: str, result: str, prompt_key: str) -> None:
        """缓存结果"""
        if not self.cache or not result:
            return
        try:
            self.cache.set("", diffs_text, result, prompt_key)
            logger.debug("结果已存储到缓存")
        except Exception as e:
            logger.warning(f"缓存存储失败: {e}")

    def _build_messages(self, prompts: dict, diffs_text: str, commits_text: str) -> list[dict]:
        """构建消息列表"""
        return [
            prompts["system_message"],
            {
                "role": "user",
                "content": prompts["user_message"]["content"].format(diffs_text=diffs_text, commits_text=commits_text),
            },
        ]

    def call_llm(
        self,
        messages: list[dict[str, Any]],
        project_id: int = None,
        file_path: str = None,
    ) -> str:
        """调用 LLM 进行代码审核（不自动分类存储，由调用方决定）"""
        logger.debug(f"向 AI 发送代码 Review 请求, messages: {messages}")

        if self.rule_service and project_id and file_path:
            messages = self._apply_custom_rules(messages, project_id, file_path)

        review_result = self.client.completions(messages=messages)
        logger.debug(f"收到 AI 返回结果: {review_result[:200]}...")

        # 注意：不在此自动分类存储，由调用方（如 review_code_with_log）决定何时调用 classify_and_store
        return review_result

    def _apply_custom_rules(self, messages: list, project_id: int, file_path: str) -> list:
        """应用自定义规则"""
        try:
            # 在单独的线程中运行异步代码，避免事件循环冲突
            import concurrent.futures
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

    async def _apply_rules_async(self, project_id: int, file_path: str, messages: list) -> str | None:
        """异步应用自定义规则"""
        rules = await self.rule_service.get_active_rules(project_id, file_path)
        if not rules:
            return None

        logger.debug(f"找到 {len(rules)} 条自定义规则")

        context = {
            "file_path": file_path,
            "diffs_text": messages[-1].get("content", "") if messages else "",
        }

        matched_rules = await self.rule_service.match_keywords_triggers(rules, context)
        if matched_rules:
            return await self.rule_service.render_custom_prompts(matched_rules, context)
        return None

    async def classify_and_store(
        self,
        raw_review: str,
        file_path: str,
        review_log_id: int | None = None,
        project_id: int | None = None,
        review_type: str = "mr",
        project_name: str | None = None,
        branch: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        分类并存储审查结果（公共方法）

        Args:
            raw_review: 原始审查结果
            file_path: 文件路径
            review_log_id: 审查日志 ID
            project_id: 项目 ID（用于误报规则过滤）
            review_type: 审查类型 (mr/push/file)
            project_name: 项目名称
            branch: 分支名

        Returns:
            过滤后的问题列表
        """
        if not self.classifier:
            logger.warning("分类器未初始化，无法分类问题")
            return []

        try:
            logger.debug(
                f"开始分类审查结果，文件: {file_path}, review_log_id: {review_log_id}, review_type: {review_type}"
            )
            issues = self.classifier.classify(raw_review, file_path)
            logger.info(f"分类完成，识别到 {len(issues)} 个问题")

            if not issues:
                logger.debug(f"未识别到任何问题，原始内容前200字符: {raw_review[:200]}")
                return []

            if review_log_id and self.db:
                logger.debug("数据库连接正常，准备处理和存储问题")
                # 应用误报规则过滤
                filtered_issues = []
                skipped_count = 0

                for issue_data in issues:
                    # 检查是否应该过滤此问题
                    if self.false_positive_service and project_id:
                        should_filter = await self.false_positive_service.should_filter_issue(
                            issue=issue_data,
                            file_path=issue_data.get("file_path") or file_path,
                            project_id=project_id,
                        )

                        if should_filter:
                            skipped_count += 1
                            logger.debug(f"过滤误报: {issue_data.get('title', '')}")
                            continue

                    filtered_issues.append(issue_data)

                if skipped_count > 0:
                    logger.debug(f"过滤了 {skipped_count} 个误报问题")

                # 存储过滤后的问题
                entities = [
                    IssueEntity(
                        review_log_id=review_log_id,
                        review_type=review_type,
                        project_name=project_name,
                        branch=branch,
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
                    for issue_data in filtered_issues
                ]

                if entities:
                    logger.debug(f"准备存储 {len(entities)} 个问题到数据库")
                    await self.db.insert_review_issues(entities)
                    logger.info(f"已存储 {len(entities)} 个分类问题到数据库")
                else:
                    logger.debug("没有实体需要存储")
            else:
                logger.debug(
                    f"无法存储问题: review_log_id={review_log_id}, db={'已初始化' if self.db else '未初始化'}"
                )

            return issues
        except Exception as e:
            logger.error(
                "分类存储失败",
                exc_info=True,
                extra={
                    "extra_data": {
                        "file_path": file_path,
                        "review_log_id": review_log_id,
                        "project_id": project_id,
                        "error_type": type(e).__name__,
                    }
                },
            )
            return []

    def _convert_changes_to_diff_format(self, changes: list) -> str:
        """将 changes 列表转换为标准 diff 格式"""
        if not changes:
            return ""

        diff_content = []
        for change in changes:
            if isinstance(change, dict):
                if "diff" in change:
                    diff_text = change["diff"]
                    if not diff_text.startswith("diff --git") and "new_path" in change:
                        diff_text = (
                            f"diff --git a/{change['new_path']} b/{change['new_path']}\n"
                            f"index 0000000..0000000 100644\n"
                            f"--- a/{change['new_path']}\n"
                            f"+++ b/{change['new_path']}\n{diff_text}"
                        )
                    diff_content.append(diff_text)
                elif "new_path" in change and "old_path" in change:
                    diff_content.append(f"diff --git a/{change['old_path']} b/{change['new_path']}")
                    if change.get("new_file"):
                        diff_content.append("new file mode 100644")
                    elif change.get("deleted_file"):
                        diff_content.append("deleted file mode 100644")
                    diff_content.append(f"--- a/{change['old_path']}")
                    diff_content.append(f"+++ b/{change['new_path']}")
                    if "diff" in change:
                        diff_content.append(change["diff"])
            elif isinstance(change, str):
                diff_content.append(change)

        return "\n".join(diff_content)

    async def review_code_with_log(
        self,
        changes_text: str,
        commits_text: str = "",
        changes_data: list = None,
        project_config: dict = None,
        review_log_id: int = None,
        project_id: int = None,
        file_path: str = "",
        review_type: str = "mr",
        branch: str = None,
    ) -> str:
        """
        审查代码并关联到审查日志（新增方法）

        Args:
            changes_text: 代码变更文本
            commits_text: 提交信息
            changes_data: 变更数据列表
            project_config: 项目配置
            review_log_id: 审查日志 ID
            project_id: 项目 ID
            file_path: 文件路径
            review_type: 审查类型 (mr/push/file)
            branch: 分支名

        Returns:
            审查结果
        """
        if isinstance(changes_text, list):
            changes_text = self._convert_changes_to_diff_format(changes_text)
        elif hasattr(changes_text, "__iter__") and not isinstance(changes_text, str):
            changes_text = self._convert_changes_to_diff_format(list(changes_text))

        if not changes_text:
            logger.debug("代码为空")
            return "代码为空"

        detected_language = self._detect_language(changes_text, changes_data)
        changes_text, final_language = self._truncate_if_needed(changes_text, detected_language)

        # 获取项目上下文
        prompt_context = {}
        if project_config or project_id:
            try:
                prompt_context = await self._build_prompt_context(project_config, project_id)
            except Exception as e:
                logger.warning(f"获取提示词上下文失败: {e}")

        # 加载提示词
        prompt_key = self.language_mapper.get_prompt_key_for_language(detected_language)
        prompts = self.prompt_loader.load(prompt_key, context=prompt_context)
        messages = self._build_messages(prompts, changes_text, commits_text)

        # 调用 LLM（传入 review_log_id 和 project_id）
        result = self.call_llm_with_log(messages, review_log_id, project_id, file_path)

        # 分类并存储问题
        if review_log_id and result:
            try:
                # 获取项目名称
                project_name = None
                if project_id and self.db:
                    try:
                        project = await self.db.get_project(project_id)
                        if project:
                            project_name = project.name
                    except Exception as e:
                        logger.warning(f"获取项目名称失败: {e}")

                issues = await self.classify_and_store(
                    raw_review=result,
                    file_path=file_path,
                    review_log_id=review_log_id,
                    project_id=project_id,
                    review_type=review_type,
                    project_name=project_name,
                    branch=branch,
                )
                if issues:
                    logger.info(f"分类并存储了 {len(issues)} 个问题")
            except Exception as e:
                logger.error(f"分类存储问题失败: {e}")

        return result

    def call_llm_with_log(
        self, messages: list[dict[str, Any]], review_log_id: int = None, project_id: int = None, file_path: str = None
    ) -> str:
        """调用 LLM 进行代码审查（带日志 ID）"""
        logger.debug(f"向 AI 发送代码 Review 请求 (review_log_id={review_log_id})")

        if self.rule_service and project_id and file_path:
            messages = self._apply_custom_rules(messages, project_id, file_path)

        review_result = self.client.completions(messages=messages)
        logger.debug(f"收到 AI 返回结果: {review_result[:200]}...")

        return review_result

    @staticmethod
    def parse_review_score(review_text: str) -> int:
        """解析 AI 返回的 Review 结果，返回评分

        优先从JSON结构化数据中提取，其次从Markdown文本中提取
        """
        if not review_text:
            return 0

        # 方法1: 优先从JSON结构化数据中提取（最可靠）
        try:
            json_matches = re.findall(r"```json\s*(.*?)\s*```", review_text, re.DOTALL)
            for json_str in json_matches:
                try:
                    data = json.loads(json_str)
                    if isinstance(data, dict) and "score" in data:
                        score = data["score"]
                        if isinstance(score, (int, float)) and 0 <= score <= 100:
                            logger.debug(f"从JSON结构化数据中提取到评分: {score}")
                            return int(score)
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            logger.debug(f"从JSON提取评分失败: {e}")

        # 方法2: 从Markdown文本中提取（兼容旧格式）
        patterns = [
            r"\*\*评分\*\*[：:]\s*(\d+)/100",  # **评分**: 85/100
            r"评分[：:]\s*(\d+)/100",  # 评分: 85/100
            r"总分[：:]\s*(\d+)/100",  # 总分: 85/100
            r"总分[：:]\s*(\d+)分",  # 总分：85分
            r"综合评分[：:]\s*(\d+)/100",  # 综合评分: 85/100
            r"质量评分[：:]\s*(\d+)/100",  # 质量评分: 85/100
            r"[评分分][：:]\s*(\d+)/100",  # 评分/分: 85/100 (通用)
            r"[:：]\s*(\d+)\s*[/／]\s*100",  # : 85/100 或 ： 85／100
        ]

        for pattern in patterns:
            match = re.search(pattern, review_text)
            if match:
                try:
                    score = int(match.group(1))
                    logger.debug(f"从Markdown文本中提取到评分: {score}")
                    return score
                except (ValueError, IndexError):
                    continue

        # 如果都没匹配到，尝试查找任何 XX/100 的模式
        match = re.search(r"(\d{2,3})\s*[/／]\s*100", review_text)
        if match:
            try:
                score = int(match.group(1))
                logger.debug(f"从通用模式中提取到评分: {score}")
                return score
            except (ValueError, IndexError):
                pass

        logger.warning("未能从审查结果中提取到评分")
        return 0
