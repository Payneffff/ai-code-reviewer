from src.utils.messaging.dingtalk import DingTalkNotifier
from src.utils.messaging.dingtalk_markdown import DingTalkMarkdownCleaner


def send_notification(
    content, msg_type="text", title="通知", is_at_all=False, project_name=None, url_slug=None, webhook_data: dict = None
):
    """
    发送通知消息到钉钉
    :param content: 消息内容
    :param msg_type: 消息类型，支持text和markdown
    :param title: 消息标题(markdown类型时使用)
    :param is_at_all: 是否@所有人
    :param url_slug: 由gitlab服务器的url地址(如:http://www.gitlab.com)转换成的slug格式，如: www_gitlab_com
    :param webhook_data: push event、merge event的数据内容
    """
    if webhook_data is None:
        webhook_data = {}

    # 清理 Markdown 内容以适配钉钉
    cleaned_content = content
    if msg_type == "markdown":
        # 首先提取 Markdown 部分（移除 JSON 结构化数据）
        cleaned_content = DingTalkMarkdownCleaner.extract_markdown_for_dingtalk(content)
        # 然后清理格式以适配钉钉
        cleaned_content = DingTalkMarkdownCleaner.clean(cleaned_content)

    dingtalk_notifier = DingTalkNotifier()
    dingtalk_notifier.send_message(
        content=cleaned_content,
        msg_type=msg_type,
        title=title,
        is_at_all=is_at_all,
        project_name=project_name,
        url_slug=url_slug,
    )
