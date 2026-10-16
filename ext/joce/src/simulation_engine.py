"""
simulation_engine.py

Simulation Engine for the Kaggriculture AI Agent.

Provides lightweight strategy simulation and comparison utilities.
The engine is intentionally independent from the live game environment
so it can be used for look-ahead experiments and future search methods.

Author: Jocelyn C. Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SimulationResult:
    """Result produced by one strategy simulation."""

    strategy: str
    reward: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict:
        """Return a serializable representation."""
        return {
            "strategy": self.strategy,
            "reward": self.reward,
            **self.metadata,
        }


class SimulationEngine:
    """
    Lightweight strategy simulation and evaluation engine.

    The engine stores candidate strategy outcomes and provides
    ranking and summary utilities for decision-making components.
    """

    def __init__(self):
        self.results: list[dict] = []

    # =========================================================
    # SIMULATION
    # =========================================================

    def simulate(
        self,
        strategy: str,
        reward: float,
        metadata: dict[str, Any] | None = None,
    ) -> dict:
        """
        Record the outcome of a simulated strategy.

        Parameters
        ----------
        strategy:
            Strategy name.

        reward:
            Numeric reward obtained by the strategy.

        metadata:
            Optional additional simulation information.

        Returns
        -------
        dict
            Stored simulation result.
        """

        result = SimulationResult(
            strategy=str(strategy),
            reward=float(reward),
            metadata=metadata or {},
        ).as_dict()

        self.results.append(result)

        return result

    # =========================================================
    # BEST
    # =========================================================

    def best(self) -> dict | None:
        """
        Return the highest-reward simulation result.
        """

        if not self.results:
            return None

        return max(
            self.results,
            key=lambda result: result["reward"],
        )

    # =========================================================
    # RANKING
    # =========================================================

    def ranking(self) -> list[dict]:
        """
        Return simulations ordered from highest to lowest reward.
        """

        return sorted(
            self.results,
            key=lambda result: result["reward"],
            reverse=True,
        )

    # =========================================================
    # TOTAL REWARD
    # =========================================================

    def total_reward(self) -> float:
        """
        Return the sum of all recorded rewards.
        """

        return sum(
            result["reward"]
            for result in self.results
        )

    # =========================================================
    # AVERAGE REWARD
    # =========================================================

    def average_reward(self) -> float:
        """
        Return the average recorded reward.

        Returns 0.0 when no simulations exist.
        """

        if not self.results:
            return 0.0

        return self.total_reward() / len(self.results)

    # =========================================================
    # STRATEGY LOOKUP
    # =========================================================

    def strategy_results(self, strategy: str) -> list[dict]:
        """
        Return all results belonging to a strategy.
        """

        return [
            result
            for result in self.results
            if result["strategy"] == strategy
        ]

    # =========================================================
    # SUMMARY
    # =========================================================

    def summary(self) -> dict:
        """
        Return aggregate simulation statistics.
        """

        best = self.best()

        return {
            "simulations": len(self.results),
            "total_reward": self.total_reward(),
            "average_reward": self.average_reward(),
            "best_strategy": (
                best["strategy"]
                if best is not None
                else None
            ),
            "best_reward": (
                best["reward"]
                if best is not None
                else None
            ),
        }

    # =========================================================
    # CLEAR
    # =========================================================

    def clear(self) -> None:
        """Remove all simulation results."""

        self.results.clear()

    # =========================================================
    # LENGTH
    # =========================================================

    def __len__(self) -> int:
        return len(self.results)
