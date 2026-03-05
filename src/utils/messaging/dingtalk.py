import json
import os
import time

import requests

from src.utils.log import logger


class DingTalkNotifier:
    def __init__(self, webhook_url=None):
        self.enabled = os.environ.get("DINGTALK_ENABLED", "0") == "1"
        self.default_webhook_url = webhook_url or os.environ.get("DINGTALK_WEBHOOK_URL")

    def _get_webhook_url(self, project_name=None, url_slug=None):
        """
        获取项目对应的 Webhook URL
        :param project_name: 项目名称
        :param url_slug: 由 gitlab 项目的 url 转换而来的 slug
        :return: Webhook URL
        :raises ValueError: 如果未找到 Webhook URL
        """
        # 如果未提供 project_name，直接返回默认的 Webhook URL
        if not project_name:
            if self.default_webhook_url:
                return self.default_webhook_url
            else:
                raise ValueError("未提供项目名称，且未设置默认的钉钉 Webhook URL。")

        # 构造目标键
        target_key_project = f"DINGTALK_WEBHOOK_URL_{project_name.upper()}"
        target_key_url_slug = f"DINGTALK_WEBHOOK_URL_{url_slug.upper()}"

        # 遍历环境变量
        for env_key, env_value in os.environ.items():
            env_key_upper = env_key.upper()
            if env_key_upper == target_key_project:
                return env_value  # 找到项目名称对应的 Webhook URL，直接返回
            if env_key_upper == target_key_url_slug:
                return env_value  # 找到 GitLab URL 对应的 Webhook URL，直接返回

        # 如果未找到匹配的环境变量，降级使用全局的 Webhook URL
        if self.default_webhook_url:
            return self.default_webhook_url

        # 如果既未找到匹配项，也没有默认值，抛出异常
        raise ValueError(f"未找到项目 '{project_name}' 对应的钉钉Webhook URL，且未设置默认的 Webhook URL。")

    def send_message(
        self,
        content: str,
        msg_type="text",
        title="通知",
        is_at_all=False,
        project_name=None,
        url_slug=None,
        max_retries: int = 2,
        request_timeout: float = 10.0,
    ):
        """发送钉钉消息（带重试和超时）

        Args:
            content: 消息内容
            msg_type: 消息类型（text 或 markdown）
            title: 消息标题（仅 markdown 类型）
            is_at_all: 是否 @ 所有人
            project_name: 项目名称
            url_slug: GitLab URL 标识符
            max_retries: 最大重试次数（默认 2 次）
            request_timeout: 请求超时时间（秒，默认 10 秒）
        """
        if not self.enabled:
            logger.debug("钉钉推送未启用")
            return

        for attempt in range(max_retries + 1):
            try:
                post_url = self._get_webhook_url(project_name=project_name, url_slug=url_slug)
                headers = {"Content-Type": "application/json", "Charset": "UTF-8"}

                if msg_type == "markdown":
                    message = {
                        "msgtype": "markdown",
                        "markdown": {"title": title, "text": content},
                        "at": {"isAtAll": is_at_all},
                    }
                else:
                    message = {"msgtype": "text", "text": {"content": content}, "at": {"isAtAll": is_at_all}}

                # 添加超时参数
                response = requests.post(
                    url=post_url, data=json.dumps(message), headers=headers, timeout=request_timeout
                )
                response_data = response.json()

                if response_data.get("errmsg") == "ok":
                    logger.debug(f"钉钉消息发送成功! webhook_url:{post_url}")
                    return  # 成功，退出
                else:
                    error_msg = response_data.get("errmsg", "unknown error")
                    logger.error(f"钉钉消息发送失败! webhook_url:{post_url}, errmsg:{error_msg}")

                    # 不重试的错误（业务错误）
                    if error_msg in ["keywords not found", "sign not valid", "text is empty"]:
                        return

                    # 可重试的错误
                    if attempt < max_retries:
                        wait_time = 2**attempt
                        logger.warning(f"钉钉消息发送失败，{wait_time}秒后重试: {error_msg}")
                        time.sleep(wait_time)
                        continue

            except requests.exceptions.Timeout:
                logger.warning(f"钉钉消息发送超时（尝试 {attempt + 1}/{max_retries + 1}）")
                if attempt < max_retries:
                    time.sleep(2**attempt)
                    continue
                else:
                    logger.error("钉钉消息发送超时，已达最大重试次数")
            except requests.exceptions.RequestException as e:
                logger.warning(f"钉钉消息发送失败（网络错误）: {str(e)[:200]}")
                if attempt < max_retries:
                    time.sleep(2**attempt)
                    continue
                else:
                    logger.error("钉钉消息发送失败，已达最大重试次数")
            except Exception as e:
                logger.error(f"钉钉消息发送失败（未知错误）: {type(e).__name__}: {str(e)[:200]}")
                return  # 未知错误不重试
