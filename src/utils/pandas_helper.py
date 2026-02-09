"""
Pandas DataFrame 辅助函数
用于统一处理 DataFrame 转换和清洗
"""

import math
from typing import Any

import numpy as np
import pandas as pd


def safe_convert_for_json(value: Any) -> Any:
    """
    安全地转换值为 JSON 可序列化的格式

    Args:
        value: 要转换的值

    Returns:
        转换后的值，确保可以 JSON 序列化

    Examples:
        >>> safe_convert_for_json(float('nan'))
        None
        >>> safe_convert_for_json(123)
        123
        >>> safe_convert_for_json('test')
        'test'
    """
    # 处理 None
    if value is None:
        return None

    # 处理 NaN (包括 float('nan') 和 np.nan)
    if isinstance(value, float):
        try:
            if math.isnan(value):
                return None
        except (TypeError, ValueError):
            pass
        return float(value) if not pd.isna(value) else None

    # 处理 inf 和 -inf
    if isinstance(value, (int, float)):
        try:
            if math.isinf(value):
                return None
        except (TypeError, ValueError):
            pass

    # 其他类型直接返回
    return value


def clean_dataframe_for_json(
    df: pd.DataFrame, nullable_columns: list[str] | None = None
) -> list[dict[str, Any]]:
    """
    清洗 DataFrame 并转换为字典列表，处理所有 NaN 和日期类型

    Args:
        df: 要清洗的 DataFrame
        nullable_columns: 需要将 NaN 转换为 None 的列名列表
                         如果为 None，则自动检测所有可能为空的列

    Returns:
        字典列表，可以直接转换为 JSON

    Examples:
        >>> df = pd.DataFrame({'a': [1, np.nan], 'b': ['x', None]})
        >>> clean_dataframe_for_json(df)
        [{'a': 1.0, 'b': 'x'}, {'a': None, 'b': None}]
    """
    if df.empty:
        return []

    # 如果没有指定 nullable_columns，自动处理所有可能包含 NaN 的列
    if nullable_columns is None:
        # 默认处理常见可为空的列
        nullable_columns = [
            "processed_by",
            "processed_at",
            "process_note",
            "error_message",
            "stack_trace",
            "url",
            "title",
            "description",
            "commit_id",
            "branch",
            "tag",
            "milestone",
        ]

    # 创建副本避免修改原 DataFrame
    df_clean = df.copy()

    # 将所有 NaN 替换为 None（使用 where 和 isna）
    # 对指定的 nullable_columns 进行处理
    for col in nullable_columns:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].where(df_clean[col].notna(), None)

    # 处理 DataFrame 中剩余的 NaN（其他列）
    # 使用 replace 将 np.nan 替换为 None
    df_clean = df_clean.replace({np.nan: None})

    # 处理 pd.NaT（Not a Time）类型
    df_clean = df_clean.replace({pd.NaT: None})

    # 转换为字典列表
    return df_clean.to_dict(orient="records")


def safe_json_loads(value, default=None):
    """
    安全的 JSON 解析函数

    Args:
        value: 要解析的值（可以是字符串、列表、字典等）
        default: 解析失败时的默认返回值

    Returns:
        解析后的对象或默认值

    Examples:
        >>> safe_json_loads('["a", "b"]')
        ['a', 'b']
        >>> safe_json_loads(['a', 'b'])
        ['a', 'b']
        >>> safe_json_loads(None)
        []
    """
    import json

    if default is None:
        default = []

    if value is None:
        return default

    if isinstance(value, (list, dict)):
        return value

    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return default

    return default
