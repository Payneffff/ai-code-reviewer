"""
策略管理服务
Strategy Management Service

提供智能审查策略的 CRUD 操作
"""

import json
from typing import Any

from src.database.factory import DatabaseFactory
from src.utils.log import logger


class StrategyService:
    """策略管理服务"""

    def __init__(self):
        self.db = DatabaseFactory.get_instance()

    async def create_strategy(self, strategy_data: dict) -> int:
        """创建策略"""
        strategy_id = await self.db.save_review_strategy(strategy_data)
        logger.debug(f"策略创建成功: {strategy_data.get('name')} (ID: {strategy_id})")
        return strategy_id

    async def get_strategies(
        self,
        strategy_id: int | None = None,
        project_id: int | None = None,
        enabled: bool | None = None,
    ) -> list[dict]:
        """获取策略列表"""
        strategies = await self.db.get_review_strategies(
            project_id=project_id,
            enabled=enabled,
        )

        # 按 strategy_id 过滤
        if strategy_id:
            strategies = [s for s in strategies if s["id"] == strategy_id]

        return strategies

    async def update_strategy(self, strategy_id: int, strategy_data: dict) -> bool:
        """更新策略"""
        success = await self.db.update_review_strategy(strategy_id, strategy_data)
        if success:
            logger.debug(f"策略更新成功: ID {strategy_id}")
        return success

    async def delete_strategy(self, strategy_id: int) -> bool:
        """删除策略"""
        success = await self.db.delete_review_strategy(strategy_id)
        if success:
            logger.debug(f"策略删除成功: ID {strategy_id}")
        return success

    @staticmethod
    def convert_trigger_conditions_to_json(conditions: list[dict]) -> str:
        """转换触发条件为 JSON 字符串"""
        return json.dumps(conditions)

    @staticmethod
    def convert_focus_areas_to_json(focus_areas: list[str]) -> str:
        """转换关注领域为 JSON 字符串"""
        return json.dumps(focus_areas)

    @staticmethod
    def convert_strategy_to_response(strategy: dict) -> dict:
        """转换策略为响应格式"""
        from routes.strategies import _convert_strategy_to_response
        return _convert_strategy_to_response(strategy)
