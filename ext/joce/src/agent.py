"""
agent.py

Main Kaggriculture AI Agent.

Connects observation, world, market, planning,
decision making and action execution.

Author: Jocelyn C. Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from src.parser import ObservationParser
from src.world import World
from src.market import Market
from src.decision_engine import DecisionEngine
from src.actions import ActionBuilder


class Agent:
    """
    Main AI Agent.

    Converts one Kaggriculture observation
    into one valid Kaggriculture action.
    """

    def __init__(self):
        self.builder = ActionBuilder()

    @staticmethod
    def _get_position(parser):
        """
        Find the farmer position using several possible
        parser attribute names for compatibility.
        """

        candidates = (
            "farmer_position",
            "position",
            "farmer_pos",
            "player_position",
            "player_pos",
        )

        for name in candidates:
            value = getattr(parser, name, None)

            if value is not None:
                try:
                    x, y = value
                    return (x, y)
                except (TypeError, ValueError):
                    pass

        return None

    @staticmethod
    def _attach_position(task, position):
        """
        Add current farmer position to dictionary tasks.

        ActionBuilder uses this information to perform
        one movement step toward the task target.
        """

        if isinstance(task, dict):
            task = dict(task)
            task["position"] = position

        return task

    def act(self, observation):
        """
        Produce exactly one Kaggriculture action.
        """

        parser = ObservationParser(observation)

        world = World(parser)

        market = Market(parser)

        engine = DecisionEngine(
            parser,
            world,
            market,
        )

        task = engine.next_task()

        position = self._get_position(parser)

        task = self._attach_position(
            task,
            position,
        )

        # IMPORTANT:
        # No trailing comma here.
        # The old version returned a tuple.
        return self.builder.build(task)
