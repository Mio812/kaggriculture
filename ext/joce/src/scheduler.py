"""
scheduler.py

Priority-based task scheduler for the Kaggriculture AI Agent.

Lower priority number = higher urgency.

Author: Jocelyn C. Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator


@dataclass
class Task:
    """
    Represents one planned farm action.
    """

    priority: int
    action: str
    target: tuple | None = None
    crop: str | None = None
    product: str | None = None
    amount: int | None = None
    position: tuple | None = None


class Scheduler:
    """
    Priority-based task scheduler.

    The scheduler receives candidate tasks from the planner,
    orders them by priority, and returns the next task to execute.
    """

    def __init__(self):
        self.tasks: list[Task] = []

    # =========================================================
    # ADD TASK
    # =========================================================

    def add(
        self,
        priority: int,
        action: str,
        target=None,
        crop=None,
        product=None,
        amount=None,
        position=None,
    ) -> Task:
        """
        Add a task to the scheduler.
        """

        task = Task(
            priority=int(priority),
            action=str(action),
            target=target,
            crop=crop,
            product=product,
            amount=amount,
            position=position,
        )

        self.tasks.append(task)

        return task

    # =========================================================
    # SORT
    # =========================================================

    def sort(self) -> None:
        """
        Sort tasks by priority.

        Lower priority number means higher urgency.
        Python's sort is stable, so tasks with the same
        priority retain their original insertion order.
        """

        self.tasks.sort(
            key=lambda task: task.priority
        )

    # =========================================================
    # NEXT TASK
    # =========================================================

    def next_task(self) -> Task | None:
        """
        Return and remove the highest-priority task.

        Returns
        -------
        Task | None
            The next task or None when no tasks exist.
        """

        if self.empty():
            return None

        self.sort()

        return self.tasks.pop(0)

    # ---------------------------------------------------------

    def next(self) -> Task | None:
        """
        Backward-compatible alias for next_task().
        """

        return self.next_task()

    # =========================================================
    # CLEAR
    # =========================================================

    def clear(self) -> None:
        """
        Remove all scheduled tasks.
        """

        self.tasks.clear()

    # =========================================================
    # EMPTY
    # =========================================================

    def empty(self) -> bool:
        """
        Return True when there are no scheduled tasks.
        """

        return not self.tasks

    # =========================================================
    # LENGTH
    # =========================================================

    def __len__(self) -> int:
        return len(self.tasks)

    # =========================================================
    # ITERATION
    # =========================================================

    def __iter__(self) -> Iterator[Task]:
        """
        Iterate through tasks in priority order.
        """

        self.sort()

        return iter(self.tasks)

    # =========================================================
    # SUMMARY
    # =========================================================

    def summary(self) -> list[dict]:
        """
        Return a serializable representation of all tasks.
        """

        return [
            {
                "priority": task.priority,
                "action": task.action,
                "target": task.target,
                "crop": task.crop,
                "product": task.product,
                "amount": task.amount,
                "position": task.position,
            }
            for task in sorted(
                self.tasks,
                key=lambda task: task.priority,
            )
        ]
