import tiktoken

MODEL_TOKEN_LIMITS = {
    "glm-4.7-flash": 4000,
    "qwen3.5": 4000,
    "gemma4": 4000,
}

MODEL_PRICING = {
    "glm-4.7-flash": {"input": 0, "output": 0},
    "qwen3.5": {"input": 0, "output": 0},
    "gemma4": {"input": 0, "output": 0},
}


def get_model_token_limit(model: str) -> int:
    """
    获取模型的 Token 限制

    Args:
        model: 模型名称

    Returns:
        int: Token 限制
    """
    model_lower = model.lower()

    for key, limit in MODEL_TOKEN_LIMITS.items():
        if key in model_lower or model_lower in key:
            return limit

    return 4096


def estimate_tokens(text: str) -> int:
    """
    估算文本的 token 数量（快速估算）

    Args:
        text: 输入文本

    Returns:
        int: 估算的 token 数量
    """
    if not text:
        return 0

    total_chars = len(text)
    chinese_chars = len([c for c in text if "\u4e00" <= c <= "\u9fff"])
    other_chars = total_chars - chinese_chars

    estimated = (chinese_chars / 1.5) + (other_chars / 4)
    return int(estimated)


def count_tokens(text: str) -> int:
    """
    计算文本的 token 数量。

    Args:
        text (str): 输入文本。

    Returns:
        int: token 数量。
    """
    encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def truncate_text_by_tokens(text: str, max_tokens: int, encoding_name: str = "cl100k_base") -> str:
    """
    根据最大 token 数量截断文本。

    Args:
        text (str): 需要截断的原始文本。
        max_tokens (int): 最大 token 数量。
        encoding_name (str): 使用的编码器名称，默认为 "cl100k_base"。

    Returns:
        str: 截断后的文本。
    """
    encoding = tiktoken.get_encoding(encoding_name)

    tokens = encoding.encode(text)

    if len(tokens) > max_tokens:
        truncated_tokens = tokens[:max_tokens]
        truncated_text = encoding.decode(truncated_tokens)
        return truncated_text

    return text


def calculate_cost(input_tokens: int, output_tokens: int, model: str = "glm-4.7-flash") -> float:
    """
    计算 LLM API 调用成本。

    Args:
        input_tokens: 输入 token 数量
        output_tokens: 输出 token 数量
        model: 模型名称

    Returns:
        float: 成本（当前项目尚未启用计费核算，统一返回 0）
    """
    return 0.0


if __name__ == "__main__":
    text = "Hello, world! This is a test text for token counting."
    print(count_tokens(text))
    print(truncate_text_by_tokens(text, 5))
