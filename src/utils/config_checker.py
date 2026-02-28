import os

from dotenv import load_dotenv

from src.llm.client import get_llm_client
from src.utils.log import logger

ENV_FILE_PATH = "config/.env"
load_dotenv(ENV_FILE_PATH)


REQUIRED_ENV_VARS = [
    "LLM_PROVIDER",
]

LLM_PROVIDERS = {"ollama", "vllm", "openai"}

LLM_REQUIRED_KEYS = {
    "ollama": ["LLM_MODEL"],
    "vllm": ["LLM_MODEL"],
    "openai": ["LLM_MODEL", "LLM_API_KEY"],
}


def check_env_vars():
    """检查环境变量"""
    missing_vars = [var for var in REQUIRED_ENV_VARS if var not in os.environ]
    if missing_vars:
        logger.warning(f"缺少环境变量: {', '.join(missing_vars)}")
    else:
        logger.debug("所有必要的环境变量均已设置。")


def check_llm_provider():
    """检查 LLM 供应商的配置"""
    llm_provider = os.getenv("LLM_PROVIDER")

    if not llm_provider:
        logger.error("LLM_PROVIDER 未设置！")
        return

    if llm_provider not in LLM_PROVIDERS:
        logger.error(f"LLM_PROVIDER 值错误，应为 {LLM_PROVIDERS} 之一。")
        return

    required_keys = LLM_REQUIRED_KEYS.get(llm_provider, [])
    missing_keys = [key for key in required_keys if not os.getenv(key)]

    if missing_keys:
        logger.error(f"当前 LLM 供应商为 {llm_provider}，但缺少必要的环境变量: {', '.join(missing_keys)}")
    else:
        logger.debug(f"LLM 供应商 {llm_provider} 的配置项已设置。")


def check_llm_connectivity():
    client = get_llm_client()
    logger.debug("正在检查 LLM 供应商的连接...")
    if client.ping():
        logger.debug("LLM 可以连接成功。")
    else:
        logger.error("LLM连接可能有问题，请检查配置项。")


def check_database_config():
    """检查数据库配置"""
    db_type = os.getenv("DATABASE_TYPE", "mysql")

    if db_type not in ["mysql"]:
        logger.error(f"不支持的数据库类型: {db_type}，仅支持: mysql")
        return False

    required_vars = ["MYSQL_HOST", "MYSQL_PORT", "MYSQL_USERNAME", "MYSQL_PASSWORD", "MYSQL_DATABASE"]
    missing = [var for var in required_vars if not os.getenv(var)]

    if missing:
        logger.error(f"MySQL 配置缺少必需的环境变量: {', '.join(missing)}")
        return False

    logger.debug(f"MySQL 配置: {os.getenv('MYSQL_HOST')}:{os.getenv('MYSQL_PORT')}/{os.getenv('MYSQL_DATABASE')}")
    return True


def check_config():
    """主检查入口"""
    logger.debug("开始检查配置项...")
    check_env_vars()
    check_llm_provider()
    check_llm_connectivity()
    check_database_config()
    logger.debug("配置项检查完成。")
