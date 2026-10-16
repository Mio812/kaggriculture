"""
rl_environment.py

Reinforcement Learning Environment for the Kaggriculture AI Agent.

Provides a lightweight, dependency-free environment interface that
can later be connected to the real Kaggriculture game state.

The environment intentionally keeps a simple API so existing tests
and future RL algorithms can use it without requiring Gymnasium.

Author: Jocelyn C. Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from typing import Any


class RLEnvironment:
    """
    Lightweight reinforcement learning environment.

    The environment tracks:
    - current step
    - cumulative reward
    - actions taken
    - episode completion

    The default reward remains +1.0 for backward compatibility.
    """

    def __init__(self, max_steps: int = 30):
        if max_steps <= 0:
            raise ValueError("max_steps must be greater than zero")

        self.max_steps = int(max_steps)
        self.current_step = 0
        self.total_reward = 0.0
        self.actions: list[Any] = []
        self.done = False

    # =========================================================
    # RESET
    # =========================================================

    def reset(self) -> dict:
        """
        Reset the environment and start a new episode.

        Returns
        -------
        dict
            Initial environment state.
        """

        self.current_step = 0
        self.total_reward = 0.0
        self.actions.clear()
        self.done = False

        return self.state()

    # =========================================================
    # STEP
    # =========================================================

    def step(self, action):
        """
        Execute one action.

        Returns
        -------
        tuple
            next_state, reward, done
        """

        # Once an episode is finished, keep the environment stable.
        if self.done:
            return self.state(), 0.0, True

        self.current_step += 1
        self.actions.append(action)

        reward = self.reward(action)

        self.total_reward += reward

        self.done = self.current_step >= self.max_steps

        return self.state(), reward, self.done

    # =========================================================
    # REWARD
    # =========================================================

    def reward(self, action) -> float:
        """
        Calculate the reward for an action.

        The initial environment intentionally uses a neutral
        +1.0 reward so existing behavior remains unchanged.

        This method is separated from step() so it can later
        incorporate real Kaggriculture rewards such as:
        - money earned
        - crops harvested
        - resources saved
        - successful farming actions
        - efficient movement
        """

        return 1.0

    # =========================================================
    # STATE
    # =========================================================

    def state(self) -> dict:
        """
        Return the current environment state.
        """

        return {
            "step": self.current_step,
            "reward": self.total_reward,
        }

    # =========================================================
    # INFO
    # =========================================================

    def info(self) -> dict:
        """
        Return additional episode information.
        """

        return {
            "step": self.current_step,
            "total_reward": self.total_reward,
            "actions": list(self.actions),
            "done": self.done,
        }

    # =========================================================
    # DONE
    # =========================================================

    def is_done(self) -> bool:
        """
        Return True when the episode has finished.
        """

        return self.done

    # =========================================================
    # LENGTH
    # =========================================================

    def __len__(self) -> int:
        """
        Return the number of executed actions.
        """

        return len(self.actions)
