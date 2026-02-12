import tiktoken

# ===== 模型 Token 限制 =====

MODEL_TOKEN_LIMITS = {
    "gpt-4": 8192,
    "gpt-4-turbo": 128000,
    "gpt-4o": 128000,
    "gpt-3.5-turbo": 4096,
    "gpt-3.5-turbo-16k": 16384,
    "claude-3-opus": 200000,
    "claude-3-sonnet": 200000,
    "claude-3-haiku": 200000,
    "qwen": 32000,
    "qwen-turbo": 8000,
    "qwen-plus": 32000,
    "qwen-max": 32000,
    "deepseek-chat": 16000,
    "deepseek-coder": 16000,
    "ollama": 4000,  # 默认值，实际取决于模型
}

# ===== 模型定价（美元/1K tokens） =====

MODEL_PRICING = {
    "gpt-4": {"input": 0.03, "output": 0.06},
    "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "gpt-3.5-turbo-16k": {"input": 0.0003, "output": 0.0004},
    "claude-3-opus": {"input": 0.015, "output": 0.075},
    "claude-3-sonnet": {"input": 0.003, "output": 0.015},
    "claude-3-haiku": {"input": 0.00025, "output": 0.00125},
    "qwen": {"input": 0.0001, "output": 0.0002},
    "qwen-turbo": {"input": 0.0008, "output": 0.0008},
    "qwen-plus": {"input": 0.0004, "output": 0.0004},
    "qwen-max": {"input": 0.0012, "output": 0.0012},
    "deepseek-chat": {"input": 0.00014, "output": 0.00028},
    "deepseek-coder": {"input": 0.00014, "output": 0.00028},
    "ollama": {"input": 0, "output": 0},  # 本地运行，无成本
}


def get_model_token_limit(model: str) -> int:
    """
    获取模型的 Token 限制

    Args:
        model: 模型名称

    Returns:
        int: Token 限制

    Examples:
        >>> get_model_token_limit("gpt-4")
        8192
        >>> get_model_token_limit("unknown")
        4096
    """
    # 标准化模型名称
    model_lower = model.lower()

    # 查找匹配的模型
    for key, limit in MODEL_TOKEN_LIMITS.items():
        if key in model_lower or model_lower in key:
            return limit

    # 默认值
    return 4096


def estimate_tokens(text: str) -> int:
    """
    估算文本的 token 数量（快速估算）

    Args:
        text: 输入文本

    Returns:
        int: 估算的 token 数量

    Examples:
        >>> estimate_tokens("Hello world")
        2
        >>> estimate_tokens("")
        0
    """
    if not text:
        return 0

    # 快速估算：英文约 4 字符 = 1 token，中文约 1.5 字符 = 1 token
    # 混合文本取平均值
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
    encoding = tiktoken.get_encoding("cl100k_base")  # 适用于 OpenAI GPT 系列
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
    # 获取编码器
    encoding = tiktoken.get_encoding(encoding_name)

    # 将文本编码为 tokens
    tokens = encoding.encode(text)

    # 如果 tokens 数量超过最大限制，则截断
    if len(tokens) > max_tokens:
        truncated_tokens = tokens[:max_tokens]
        truncated_text = encoding.decode(truncated_tokens)
        return truncated_text

    return text


def calculate_cost(input_tokens: int, output_tokens: int, model: str = "gpt-4") -> float:
    """
    计算 LLM API 调用成本（美元）

    Args:
        input_tokens: 输入 token 数量
        output_tokens: 输出 token 数量
        model: 模型名称

    Returns:
        float: 成本（美元）

    Examples:
        >>> calculate_cost(1000, 500, "gpt-4")
        0.045
        >>> calculate_cost(1000, 500, "gpt-4-turbo")
        0.01
    """
    model_lower = model.lower()

    # 查找定价配置
    pricing = None
    for key, limits in MODEL_TOKEN_LIMITS.items():
        if key in model_lower or model_lower in key:
            pricing_key = (
                "gpt-4-turbo" if "turbo" in model_lower else "gpt-4o" if "gpt-4o" in model_lower else key.split("-")[0]
            )
            pricing = MODEL_PRICING.get(pricing_key, MODEL_PRICING["gpt-4"])
            break

    if pricing:
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        total_cost = input_cost + output_cost
        return total_cost

    # 默认 GPT-4 定价
    return (input_tokens / 1000) * 0.03 + (output_tokens / 1000) * 0.06


if __name__ == "__main__":
    text = "Hello, world! This is a test text for token counting."
    print(count_tokens(text))  # 输出：11
    print(truncate_text_by_tokens(text, 5))  # 输出："Hello, world!"
