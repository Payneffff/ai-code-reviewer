"""
安全工具模块 - 提供安全相关的实用函数
"""

import hashlib
import hmac
import os
import re
import secrets
from typing import Any


# ===== 密码哈希和验证 =====

def hash_password(password: str) -> str:
    """
    哈希密码（使用 bcrypt）

    Args:
        password: 原始密码

    Returns:
        str: 哈希后的密码

    Examples:
        >>> hashed = hash_password("mypassword")
        >>> verify_password("mypassword", hashed)
        True
    """
    try:
        import bcrypt
        # 生成 salt 并哈希
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    except ImportError:
        # 如果没有 bcrypt，使用 PBKDF2 作为后备
        import base64
        salt = os.urandom(32)
        key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return base64.b64encode(salt + key).decode('utf-8')


def verify_password(password: str, hashed_password: str) -> bool:
    """
    验证密码

    Args:
        password: 待验证的密码
        hashed_password: 哈希后的密码

    Returns:
        bool: 密码是否匹配

    Examples:
        >>> hashed = hash_password("mypassword")
        >>> verify_password("mypassword", hashed)
        True
        >>> verify_password("wrongpassword", hashed)
        False
    """
    if not password or not hashed_password:
        return False

    try:
        import bcrypt
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    except ImportError:
        # PBKDF2 后备方案
        import base64
        try:
            decoded = base64.b64decode(hashed_password)
            salt = decoded[:32]
            stored_key = decoded[32:]
            key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
            return hmac.compare_digest(key, stored_key)
        except Exception:
            return False


# ===== Token 生成 =====

def generate_token(length: int = 32) -> str:
    """
    生成安全的随机 token

    Args:
        length: token 长度

    Returns:
        str: URL 安全的随机 token

    Examples:
        >>> token = generate_token()
        >>> len(token)
        32
        >>> tokens = [generate_token() for _ in range(1000)]
        >>> len(set(tokens))  # 所有 token 都是唯一的
        1000
    """
    return secrets.token_urlsafe(length)[:length]


# ===== 输入清理 =====

def sanitize_input(text: str, max_length: int = 1000) -> str:
    """
    清理输入，防止 XSS 和 SQL 注入

    Args:
        text: 待清理的文本
        max_length: 最大长度限制

    Returns:
        str: 清理后的文本

    Examples:
        >>> sanitize_input("Hello world")
        'Hello world'
        >>> sanitize_input("<script>alert('xss')</script>")
        '&lt;script&gt;alert(\\'xss\\')&lt;/script&gt;'
    """
    if text is None:
        return ""

    if not isinstance(text, str):
        text = str(text)

    # 截断到最大长度
    if len(text) > max_length:
        text = text[:max_length]

    # HTML 转义
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('"', '&quot;')
    text = text.replace("'", '&#x27;')

    # 转义单引号和分号（防止 SQL 注入）
    text = text.replace("'", "\\'")
    text = text.replace(";", "\\;")

    return text


# ===== Webhook 签名验证 =====

def validate_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """
    验证 Webhook 签名

    Args:
        payload: 请求体（字节）
        signature: 请求头中的签名
        secret: Webhook 密钥

    Returns:
        bool: 签名是否有效

    Examples:
        >>> secret = "my_secret"
        >>> payload = b'{"test": "data"}'
        >>> import hmac, hashlib
        >>> sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        >>> validate_webhook_signature(payload, sig, secret)
        True
    """
    if not signature or not secret:
        return False

    # 解析签名（可能带前缀，如 "sha256=..."）
    if '=' in signature:
        _, signature = signature.split('=', 1)

    # 计算期望的签名
    expected = hmac.new(secret.encode('utf-8'), payload, hashlib.sha256).hexdigest()

    # 恒定时间比较
    return hmac.compare_digest(signature, expected)


def mask_sensitive_data(text: str, patterns: list | None = None) -> str:
    """
    脱敏处理 - 隐藏敏感信息

    Args:
        text: 待脱敏的文本
        patterns: 自定义脱敏模式列表（正则表达式）

    Returns:
        脱敏后的文本

    Examples:
        >>> mask_sensitive_data("API_KEY=sk-1234567890")
        "API_KEY=sk-********"
    """
    if not text:
        return text

    # 默认敏感信息模式
    default_patterns = [
        r"API_KEY\s*=\s*[^\s]+",  # API Key
        r"ACCESS_TOKEN\s*=\s*[^\s]+",  # Access Token
        r"PASSWORD\s*=\s*[^\s]+",  # Password
        r"WEBHOOK_SECRET\s*=\s*[^\s]+",  # Webhook Secret
        r"SECRET\s*=\s*[^\s]+",  # Secret
        r"TOKEN\s*=\s*[^\s]+",  # Token
        r"Bearer\s+[^\s]+",  # Bearer Token
        r"sk-[a-zA-Z0-9]+",  # OpenAI API Key
        r"glpat-[a-zA-Z0-9]+",  # GitLab Token
    ]

    all_patterns = default_patterns + (patterns or [])

    result = text
    for pattern in all_patterns:
        result = re.sub(
            pattern,
            lambda m: (
                m.group(0)[:10] + "*" * (len(m.group(0)) - 10)
                if len(m.group(0)) > 10
                else m.group(0)[:3] + "*" * 7
            ),
            result,
        )

    return result


def validate_input(
    value: Any, max_length: int = 1000, allow_empty: bool = False
) -> bool:
    """
    输入验证 - 检测潜在的 XSS 和 SQL 注入

    Args:
        value: 待验证的值
        max_length: 最大长度限制
        allow_empty: 是否允许空值

    Returns:
        True 如果验证通过，False 否则
    """
    if value is None:
        return allow_empty

    if isinstance(value, str):
        # 检查长度
        if len(value) > max_length:
            return False

        if not allow_empty and not value.strip():
            return False

        # 危险模式检测
        dangerous_patterns = [
            r"<script[^>]*>.*?</script>",  # XSS
            r"javascript:",  # XSS
            r"on\w+\s*=",  # 事件处理器
            r"SELECT\s+.*\s+FROM",  # SQL 注入
            r"UNION\s+SELECT",  # SQL 注入
            r"DROP\s+TABLE",  # SQL 注入
            r";\s*DROP",  # SQL 注入
            r"\.\./",  # 路径遍历
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                return False

    return True


def sanitize_filename(filename: str) -> str:
    """
    文件名清理 - 防止路径遍历攻击

    Args:
        filename: 原始文件名

    Returns:
        清理后的安全文件名

    Raises:
        ValueError: 如果文件名包含危险字符

    Examples:
        >>> sanitize_filename("test.py")
        "test.py"
        >>> sanitize_filename("../../etc/passwd")
        ValueError: Filename contains path traversal characters
    """
    if not filename:
        raise ValueError("Filename cannot be empty")

    # 规范化路径（解析 .. 和 .）
    normalized = os.path.normpath(filename)

    # 检测路径遍历（更严格的检查）
    # 使用 normpath 后，如果包含 .. 会被解析到上一级目录
    if ".." in normalized:
        raise ValueError("Filename contains path traversal characters (..)")

    # 检测路径分隔符
    if "/" in filename or "\\" in filename:
        raise ValueError("Filename cannot contain path separators")

    # Windows 下检测盘符（如 C:）
    if len(filename) >= 2 and filename[1] == ":":
        raise ValueError("Filename cannot contain drive letters")

    # 检测隐藏文件
    if filename.startswith("."):
        raise ValueError("Hidden files are not allowed")

    # 检查长度
    if len(filename) > 255:
        raise ValueError("Filename too long (max 255 characters)")

    # 只允许安全字符
    # 允许: 字母、数字、中文、下划线、连字符、点
    if not re.match(r"^[\w\-.\u4e00-\u9fff]+$", filename):
        raise ValueError("Filename contains invalid characters")

    # 额外检查：防止连续的点（如 ....// 或 ..././ 编码绕过）
    if "..." in filename:
        raise ValueError("Filename contains suspicious character sequences")

    return filename


def verify_webhook_signature(
    payload: bytes, signature: str, secret: str, algorithm: str = "sha256"
) -> bool:
    """
    验证 Webhook 签名

    Args:
        payload: 请求体（字节）
        signature: 请求头中的签名
        secret: Webhook 密钥
        algorithm: 哈希算法（默认 sha256）

    Returns:
        True 如果签名有效，False 否则

    Examples:
        >>> verify_webhook_signature(
        ...     b'{"test": "data"}',
        ...     "sha256=abc123...",
        ...     "my_secret"
        ... )
        True
    """
    if not signature or not secret:
        return False

    # 解析签名
    # 格式: "sha256=<hex_signature>"
    parts = signature.split("=")
    if len(parts) != 2:
        return False

    sig_algorithm, signature_hash = parts

    # 验证算法
    if sig_algorithm != algorithm:
        return False

    # 计算期望的签名
    digest = hmac.new(
        secret.encode("utf-8"), payload, getattr(hashlib, algorithm)
    ).hexdigest()

    # 使用恒定时间比较，防止时序攻击
    return hmac.compare_digest(signature_hash, digest)


def verify_webhook_token(token: str, expected_token: str) -> bool:
    """
    验证 Webhook Token (GitLab 风格)

    Args:
        token: 请求头中的 Token
        expected_token: 期望的 Token

    Returns:
        True 如果 Token 匹配，False 否则
    """
    if not token or not expected_token:
        return False

    # 使用恒定时间比较
    return hmac.compare_digest(token, expected_token)


def validate_review_params(params: dict) -> bool:
    """
    验证审查请求参数

    Args:
        params: 请求参数字典

    Returns:
        True 如果参数有效，False 否则
    """
    required_fields = []

    # 检查必需字段
    for field in required_fields:
        if field not in params:
            return False

    # 验证每个参数
    for _key, value in params.items():
        if not validate_input(value, max_length=1000):
            return False

    # 特殊验证
    if "project_name" in params and not validate_input(params["project_name"], max_length=200):
        return False

    if "branch" in params and not validate_input(params["branch"], max_length=100):
        return False

    return not ("author" in params and not validate_input(params["author"], max_length=100))


def is_safe_path(path: str, base_dir: str = None) -> bool:
    """
    检查路径是否安全（防止路径遍历）

    Args:
        path: 待检查的路径
        base_dir: 基础目录（可选）

    Returns:
        True 如果路径安全，False 否则
    """
    if not path:
        return False

    # 规范化路径
    path = os.path.normpath(path)

    # 检测路径遍历
    if ".." in path:
        return False

    # 如果指定了基础目录，检查路径是否在基础目录内
    if base_dir:
        base_dir = os.path.normpath(base_dir)
        try:
            resolved_path = os.path.abspath(path)
            resolved_base = os.path.abspath(base_dir)
            return resolved_path.startswith(resolved_base)
        except (OSError, ValueError):
            return False

    return True


def generate_secure_random(length: int = 32) -> str:
    """
    生成安全的随机字符串

    Args:
        length: 字符串长度

    Returns:
        随机字符串
    """
    import secrets
    import string

    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def check_ip_whitelist(client_ip: str, whitelist_config: str = None) -> bool:
    """
    检查客户端 IP 是否在白名单中

    Args:
        client_ip: 客户端 IP 地址
        whitelist_config: 白名单配置（逗号分隔的 IP/CIDR 列表），如果为 None 则从环境变量读取

    Returns:
        True 如果 IP 在白名单中或白名单未配置，False 否则

    Examples:
        >>> check_ip_whitelist("192.168.1.100", "192.168.1.100,10.0.0.0/24")
        True
        >>> check_ip_whitelist("192.168.1.200", "192.168.1.100")
        False
    """
    import os

    # 如果未传入配置，从环境变量读取
    if whitelist_config is None:
        whitelist_config = os.getenv("WEBHOOK_IP_WHITELIST", "")

    # 如果白名单为空，允许所有 IP
    if not whitelist_config or not whitelist_config.strip():
        return True

    # 解析白名单
    whitelist = [ip.strip() for ip in whitelist_config.split(",") if ip.strip()]

    # 检查精确匹配
    if client_ip in whitelist:
        return True

    # 检查 CIDR 范围
    try:
        from ipaddress import ip_address, ip_network

        client_addr = ip_address(client_ip)

        for whitelist_entry in whitelist:
            try:
                # 检查是否为 CIDR 表示法（包含 /）
                if "/" in whitelist_entry:
                    network = ip_network(whitelist_entry, strict=False)
                    if client_addr in network:
                        return True
                else:
                    # 精确匹配
                    if client_addr == ip_address(whitelist_entry):
                        return True
            except ValueError:
                # 如果 IP 地址格式无效，跳过该条目
                continue

        return False
    except ImportError:
        # 如果没有 ipaddress 模块，仅做精确匹配
        return client_ip in whitelist


def is_request_size_allowed(request, max_size_mb: int = None) -> bool:
    """
    检查请求大小是否在允许的范围内

    Args:
        request: FastAPI Request 对象
        max_size_mb: 最大允许的请求大小（MB），如果为 None 则从环境变量读取

    Returns:
        True 如果请求大小在允许范围内，False 否则
    """
    import os

    # 如果未传入配置，从环境变量读取
    if max_size_mb is None:
        max_size_mb = int(os.getenv("MAX_REQUEST_SIZE", "10"))

    # 获取内容长度
    content_length = request.content_length

    # 如果无法确定内容长度，允许通过（后续会由 FastAPI 处理）
    if content_length is None:
        return True

    # 转换为字节
    max_size_bytes = max_size_mb * 1024 * 1024

    return content_length <= max_size_bytes
